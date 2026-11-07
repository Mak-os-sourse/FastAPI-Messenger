from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class Role(Base):
    __tablename__ = "Roles"

    name: Mapped[str] = mapped_column(String(length=30))
    chat_id: Mapped[int] = mapped_column(ForeignKey("Chats.id", ondelete="CASCADE"))

    is_default: Mapped[bool] = mapped_column(default=False)
    can_accept_join: Mapped[bool] = mapped_column(default=False)
    can_kick_members: Mapped[bool] = mapped_column(default=False)
    can_ban_members: Mapped[bool] = mapped_column(default=False)
    can_change_group: Mapped[bool] = mapped_column(default=False)
    can_manage_message: Mapped[bool] = mapped_column(default=False)
    can_manage_role: Mapped[bool] = mapped_column(default=False)
    can_send_message: Mapped[bool] = mapped_column(default=False)
    can_send_media: Mapped[bool] = mapped_column(default=False)
    can_send_react: Mapped[bool] = mapped_column(default=False)

    __table_args__ = (UniqueConstraint("chat_id", "name", name="unique_role"),)
