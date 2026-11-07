from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class ChatDirect(Base):
    __tablename__ = "ChatDirects"

    id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"), primary_key=True)
    user_id_one: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    user_id_two: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))

    __table_args__ = (
        UniqueConstraint("user_id_one", "user_id_two", name="unique_chat_direct"),
        CheckConstraint("user_id_one < user_id_two", name="check_user_ids"),
    )
