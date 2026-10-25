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
    model_config = ConfigDict(extra="allow")

    fields: dict[str, str] | None = Field(default=None, exclude=True)
