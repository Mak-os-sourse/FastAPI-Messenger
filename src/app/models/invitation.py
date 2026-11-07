from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


class Invitation(Base):
    __tablename__ = "Invitations"

    chat_id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))

    user: Mapped["User"] = relationship(lazy="selectin")  # type: ignore[name-defined]

    __table_args__ = (UniqueConstraint("chat_id", "user_id", name="unique_invitation"),)
