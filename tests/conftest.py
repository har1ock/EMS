import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi_cache import FastAPICache
from fastapi_cache.backends.inmemory import InMemoryBackend

from app.database import Base
from app.deps import get_db
from app.main import app
from app.models import user, event  # noqa: F401
from app.models.user import User


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    FastAPICache.init(InMemoryBackend(), prefix="fastapi-cache")
    yield TestClient(app)          # без `with`, щоб lifespan не підключався до Redis
    app.dependency_overrides.clear()


def register_and_login(client, email, password="password123"):
    client.post("/users/register", json={"email": email, "password": password})
    r = client.post("/users/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_admin(db_session, email):
    u = db_session.query(User).filter_by(email=email).one()
    u.role = "admin"
    db_session.commit()