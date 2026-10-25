import time

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class ChatDirect(Base):
    __tablename__ = "ChatDirects"

    user_id_one: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    user_id_two: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))
    create_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))

    __table_args__ = (UniqueConstraint("user_id_one", "user_id_two", name="unique_user_ids"),)
