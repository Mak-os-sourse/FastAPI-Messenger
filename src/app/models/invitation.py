from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.base import Base


class Invitation(Base):
    __tablename__ = "Invitations"

    chat_id: Mapped[int] = mapped_column(ForeignKey("ChatGroups.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("Users.id", ondelete="CASCADE"))

    user: Mapped["User"] = relationship(lazy="selectin")  # type: ignore[name-defined]
