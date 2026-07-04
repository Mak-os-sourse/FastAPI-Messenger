import time
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from typing import Literal

from src.app.core.base import Base

class User(Base):
    __tablename__ = "Users"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str] = mapped_column()
    password: Mapped[str] = mapped_column()
    email: Mapped[str] = mapped_column()
    description: Mapped[str] = mapped_column(String(length=50))
    type_2fa: Mapped[Literal["email", "otp"]] = mapped_column(nullable=True)
    secret_key: Mapped[str] = mapped_column(nullable=True)
    create_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))