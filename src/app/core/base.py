from copy import deepcopy
from typing import Any

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    def model_dump(self) -> Any:
        dict_model = self.__dict__
        result: dict[Any, Any] = {}
        for key, value in dict_model.items():
            if "__" in key or key.find("_") == 0:
                continue
            if isinstance(value, Base):
                result[key] = value.model_dump()
            elif isinstance(value, list):
                result[key] = [
                    item.model_dump() if isinstance(item, Base) else deepcopy(item)
                    for item in value
                ]
            else:
                result[key] = deepcopy(value)
        return result
