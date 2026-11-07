from typing import Literal

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class ChatGroup(Base):
    __tablename__ = "ChatGroups"

    id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"), primary_key=True)
    type: Mapped[Literal["public", "private"]]
    name: Mapped[str] = mapped_column(String(length=30))
    description: Mapped[str] = mapped_column(String(length=50), nullable=True)
    admin_only: Mapped[bool] = mapped_column()
    image: Mapped[str] = mapped_column(nullable=True)
