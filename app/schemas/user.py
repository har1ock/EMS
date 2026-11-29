from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional, Literal


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

class RoleUpdate(BaseModel):
    role: Literal["user", "admin"]


class UserOut(BaseModel):
    """Схема структури відповіді сервера, яка приховує приватні дані (наприклад, хеш пароля)."""
    # Автоматичне перетворення об'єктів моделі бази даних SQLAlchemy у формат JSON
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: str
