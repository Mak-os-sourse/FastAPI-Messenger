from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


class ChatRelationships(Base):
    __tablename__ = "ChatRelationships"

    chat_id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    role_id: Mapped[int] = mapped_column(ForeignKey("Roles.id"), nullable=True)

    is_owner: Mapped[bool] = mapped_column(default=False)
    is_banned: Mapped[bool] = mapped_column(default=False)

    user: Mapped["User"] = relationship(lazy="joined")  # type: ignore[name-defined]
    chat: Mapped["Chat"] = relationship(lazy="joined")  # type: ignore[name-defined]
    __table_args__ = (UniqueConstraint("chat_id", "user_id", name="unique_chat_relation"),)
