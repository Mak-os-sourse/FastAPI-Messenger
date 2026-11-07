import time
from typing import Literal

from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class Chat(Base):
    __tablename__ = "Chats"

    type: Mapped[Literal["group", "direct"]] = mapped_column()
    create_at: Mapped[int] = mapped_column(default=lambda: int(time.time()))
