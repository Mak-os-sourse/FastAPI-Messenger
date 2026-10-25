from dataclasses import dataclass
from typing import Any, TypeVar, cast

from pydantic import BaseModel

from app.crud import ObjectCrud

T = TypeVar("T")


@dataclass
class Relation:
    model: type[BaseModel]
    object_crud: ObjectCrud[Any]


class ViewRelation:
    def __init__(self) -> None:
        self.data: dict[str, Relation] = {}

    def add(self, model: type[BaseModel], object_crud: ObjectCrud[Any], alias: str) -> None:
        self.data[alias] = Relation(model=model, object_crud=object_crud)

    def get(self, alias: str, default: T | None = None) -> Relation | T:
        return cast(Relation | T, self.data.get(alias, default))


view_relation = ViewRelation()
