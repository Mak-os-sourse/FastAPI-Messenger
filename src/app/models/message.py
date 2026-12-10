import time

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


class Message(Base):
    __tablename__ = "Messages"

    chat_id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    content: Mapped[str] = mapped_column()
    create_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))

    user: Mapped["User"] = relationship(lazy="selectin")  # type: ignore[name-defined]
    reactions: Mapped[list["Reaction"]] = relationship(lazy="selectin")  # type: ignore[name-defined]
    media_relation: Mapped[list["MediaRelation"]] = relationship(lazy="selectin")  # type: ignore[name-defined]
