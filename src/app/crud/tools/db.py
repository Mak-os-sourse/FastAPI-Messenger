import re
from collections.abc import Sequence
from typing import Any

from sqlalchemy import (
    BinaryExpression,
    ColumnElement,
    String,
    UnaryExpression,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert as pinsert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base import Base


class BaseCRUD[T: Base]:
    def __init__(self, model: type[T]) -> None:
        self.model = model
        self.model_keys = model.__dict__.keys()

    async def add(self, session: AsyncSession, **values: Any) -> T:
        stmt = insert(self.model).values(**values).returning(self.model)
        result = await session.scalars(stmt)
        await session.flush()
        return result.one()

    async def add_on_conflict_do_nothing(
        self,
        session: AsyncSession,
        constraint: str,
        **values: Any,
    ) -> T | None:
        stmt = (
            pinsert(self.model)
            .values(**values)
            .on_conflict_do_nothing(constraint=constraint)
            .returning(self.model)
        )
        data = await session.scalars(stmt)
        await session.flush()
        return data.one_or_none()

    async def get_all(
        self,
        session: AsyncSession,
        equality_where: dict[str, Any],
        limit: int | None = 10,
        offset: int = 0,
        whereclause: Sequence[BinaryExpression[bool] | ColumnElement[bool]] | None = None,
    ) -> Sequence[T]:
        data = self.get_where(equality_where)
        stmt = select(self.model).where(*data, *whereclause or []).offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        result = await session.scalars(stmt)
        return result.all()

    async def get_one(
        self,
        session: AsyncSession,
        whereclause: Sequence[BinaryExpression[bool] | ColumnElement[bool]] | None = None,
        **equality_where: Any,
    ) -> T | None:
        result = await self.get_all(session, equality_where, whereclause=whereclause)
        if result:
            return result[0]
        return None

    async def search(
        self,
        session: AsyncSession,
        equality_where: dict[str, Any],
        limit: int = 10,
        offset: int = 0,
        order_by: dict[str, bool] | None = None,
        whereclause: Sequence[BinaryExpression[bool] | ColumnElement[bool]] | None = None,
    ) -> Sequence[T]:
        data = []
        for key, value in equality_where.items():
            column = getattr(self.model, key)
            if isinstance(column.type, String):
                data.append(column.regexp_match(re.escape(value)))
            else:
                data.append(column == value)
        orders = order_by or {}
        stmt = (
            select(self.model)
            .where(*data, *whereclause or [])
            .offset(offset)
            .limit(limit)
            .order_by(*self.get_orders(orders))
        )
        result = await session.scalars(stmt)
        return result.all()

    async def update(self, session: AsyncSession, id: int, **values: Any) -> T:
        stmt = update(self.model).where(self.model.id == id).values(**values).returning(self.model)
        result = await session.scalars(stmt)
        await session.flush()
        return result.one()

    async def delete(
        self,
        session: AsyncSession,
        id: int,
        whereclause: Sequence[BinaryExpression[bool] | ColumnElement[bool]] | None = None,
        **equality_where: Any,
    ) -> None:
        data = self.get_where(equality_where)
        stmt = delete(self.model).where(*data, self.model.id == id, *whereclause or [])
        await session.execute(stmt)
        await session.flush()

    def get_orders(self, order_by: dict[str, bool]) -> list[UnaryExpression[bool]]:
        orders = []
        for key, value in order_by.items():
            if key not in self.model_keys:
                raise ValueError("Key required element in Model")
            exp = getattr(self.model, key)
            if value:
                orders.append(exp.asc())
            else:
                orders.append(exp.desc())
        return orders

    def get_where(
        self, data: dict[str, Any]
    ) -> Sequence[BinaryExpression[bool] | ColumnElement[bool]]:
        where = []
        for key, value in data.items():
            if key in self.model_keys:
                exp = getattr(self.model, key)
                where.append(exp == value)
            else:
                raise ValueError("Key required element in Model")
        return where
