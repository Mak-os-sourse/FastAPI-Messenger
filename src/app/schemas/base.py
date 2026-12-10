from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_serializer, model_validator


class NullType:
    __slots__ = ()


class UpdateData(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    @model_serializer(mode="wrap")
    def serializer(self, handler: Any) -> dict[str, Any]:
        data = handler(self)
        result = {}
        for key, value in data.items():
            if type(value) is not NullType:
                result[key] = value
        return result

    @model_validator(mode="after")
    def validator(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("No fields")
        return self


class SearchQuery(BaseModel):
    order_by: list[str] = Field(default_factory=list)
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=100)

    @property
    def orders(self) -> dict[str, bool]:
        orders = {}
        for item in self.order_by:
            if item.startswith("-"):
                orders[item[1:]] = False
            else:
                orders[item] = True
        return orders


class SearchResponse[T: BaseModel](BaseModel):
    count: int
    offset: int
    limit: int
    results: list[T]
