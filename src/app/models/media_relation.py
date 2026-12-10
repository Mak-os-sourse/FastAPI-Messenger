from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base import Base


class MediaRelation(Base):
    __tablename__ = "MediaRelations"

    message_id: Mapped[int] = mapped_column(ForeignKey("Messages.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column()
