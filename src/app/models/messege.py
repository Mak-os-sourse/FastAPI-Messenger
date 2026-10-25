import time

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


class Messege(Base):
    __tablename__ = "Messeges"

    chat_id: Mapped[int] = mapped_column()
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    content: Mapped[str] = mapped_column()
    create_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))

    user: Mapped["User"] = relationship(lazy="selectin")  # type: ignore[name-defined]
