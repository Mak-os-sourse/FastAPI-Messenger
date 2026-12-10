from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class Reaction(Base):
    __tablename__ = "Reactions"

    message_id: Mapped[int] = mapped_column(ForeignKey("Messages.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    reaction: Mapped[str] = mapped_column(String(length=32))

    __table_args__ = (UniqueConstraint("message_id", "user_id", name="unique_message_reaction"),)
