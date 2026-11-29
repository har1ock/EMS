from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi_cache import FastAPICache
from fastapi_cache.decorator import cache
from sqlalchemy.orm import Session

from app.core.cache import events_key_builder
from app.deps import get_db, get_current_user, require_admin
from app.models.user import User
from app.schemas.event import EventCreate, EventOut, EventUpdate
from app.services import event_service

router = APIRouter(prefix="/events", tags=["Events"])

NAMESPACE = "events"


@router.post("/", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Створення події доступне лише авторизованим користувачам."""
    event = await run_in_threadpool(
        event_service.create_new_event, db, event_data=event_data, owner_id=current_user.id
    )
    await FastAPICache.clear(namespace=NAMESPACE)
    return event


@router.get("/", response_model=List[EventOut])
@cache(expire=60, namespace=NAMESPACE, key_builder=events_key_builder)
def read_events(
    skip: int = 0,
    limit: int = 10,
    location: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список подій з пагінацією та пошуком за локацією."""
    events = event_service.get_event_list(db, skip=skip, limit=limit, location=location)
    return [EventOut.model_validate(e) for e in events]


@router.get("/{id}", response_model=EventOut)
def read_event(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Деталі події за ID. Доступно будь-якому авторизованому користувачу."""
    db_event = event_service.get_event_by_id(db, event_id=id)
    if db_event is None:
        raise HTTPException(status_code=404, detail=f"Подію за ID {id} не знайдено")
    return db_event


@router.put("/{id}", response_model=EventOut)
async def update_existing_event(
    id: int,
    event_data: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Редагування події. Доступно лише власнику."""
    db_event = await run_in_threadpool(event_service.get_event_by_id, db, event_id=id)
    if db_event is None:
        raise HTTPException(status_code=404, detail=f"Подію з ID {id} не знайдено.")
    if db_event.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Ви не є власником цієї події. Редагування заборонено.",
        )
    updated = await run_in_threadpool(
        event_service.update_event, db, db_event=db_event, update_data=event_data
    )
    await FastAPICache.clear(namespace=NAMESPACE)
    return updated


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_event(
    id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    """Видалення події. Доступно лише адміністратору."""
    db_event = await run_in_threadpool(event_service.get_event_by_id, db, event_id=id)
    if db_event is None:
        raise HTTPException(status_code=404, detail=f"Подію з ID {id} не знайдено.")
    await run_in_threadpool(event_service.delete_event, db, db_event=db_event)
    await FastAPICache.clear(namespace=NAMESPACE)
    return None