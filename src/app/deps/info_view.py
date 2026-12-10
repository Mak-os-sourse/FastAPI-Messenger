from collections.abc import Callable, Coroutine, Sequence
from typing import Any

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, create_model
from sqlalchemy import ColumnElement, or_

from app.crud import ObjectCrud, ObjectSession
from app.deps.auth import auth_user
from app.deps.chat import get_chat_members_access
from app.deps.session import get_object_session
from app.models import ChatDirect, User
from app.schemas.base import SearchQuery, SearchResponse


class InfoView:
    def __init__(
        self,
        prefix: str,
        object_crud: ObjectCrud[Any],
        get_query_model: type[BaseModel],
        search_query_model: type[BaseModel],
        response_model: type[BaseModel],
        dependencies: Sequence[Any] | None = None,
    ) -> None:
        self.search_query_model = create_model(
            f"{search_query_model.__name__}WithPagination",
            __base__=(search_query_model, SearchQuery),
        )
        self.object_crud = object_crud
        self.response_model = response_model
        self.get_query_model = get_query_model
        self.prefix = prefix
        self.dependencies = dependencies

    def create(self) -> APIRouter:
        router = APIRouter(prefix=self.prefix, dependencies=self.dependencies)

        router.get("/get", response_model=self.response_model | None)(self.get())
        router.get(
            "/search",
            response_model=SearchResponse[self.response_model],  # type: ignore[name-defined]
        )(self.search())

        return router

    def get(self) -> Callable[..., Coroutine[Any, Any, BaseModel | None]]:
        async def get(
            data: self.get_query_model = Query(),  # type: ignore[name-defined]
            session: ObjectSession = Depends(get_object_session),
        ) -> BaseModel | None:
            return await self._get(session, **data.model_dump(exclude_none=True))

        return get

    def search(self) -> Callable[..., Coroutine[Any, Any, SearchResponse[BaseModel]]]:
        async def search(
            search: self.search_query_model = Query(),  # type: ignore[name-defined]
            session: ObjectSession = Depends(get_object_session),
        ) -> SearchResponse[BaseModel]:
            return await self._search(session, search)

        return search

    async def _get(self, session: ObjectSession, **kwargs: Any) -> BaseModel | None:
        if not kwargs:
            return None
        result = await self.object_crud.get_one(session, **kwargs)
        return self.response_model(**result.model_dump()) if result else None

    async def _search(
        self,
        session: ObjectSession,
        search: SearchQuery,
        whereclause: Sequence[ColumnElement[bool]] | None = None,
        **filters: Any,
    ) -> SearchResponse[BaseModel]:
        fields = search.model_dump(
            exclude={"order_by", "offset", "limit"},
            exclude_none=True,
        )
        fields.update(filters)
        results = await self.object_crud.db_crud.search(
            session.db,
            fields,
            limit=search.limit,
            offset=search.offset,
            order_by=search.orders,
            whereclause=whereclause,
        )
        models = [self.response_model(**item.model_dump()) for item in results]
        return SearchResponse(
            count=len(models),
            offset=search.offset,
            limit=search.limit,
            results=models,
        )


class ChatInfoView(InfoView):
    def get(self) -> Callable[..., Coroutine[Any, Any, BaseModel | None]]:
        async def get(
            data: self.get_query_model = Query(),  # type: ignore[name-defined]
            chat_id: int = Path(),
            session: ObjectSession = Depends(get_object_session),
        ) -> BaseModel | None:
            fields = data.model_dump(exclude_none=True)
            if not fields:
                return None
            return await self._get(session, chat_id=chat_id, **fields)

        return get

    def search(self) -> Callable[..., Coroutine[Any, Any, SearchResponse[BaseModel]]]:
        async def search(
            search: self.search_query_model = Query(),  # type: ignore[name-defined]
            chat_id: int = Path(),
            session: ObjectSession = Depends(get_object_session),
        ) -> SearchResponse[BaseModel]:
            return await self._search(session, search, chat_id=chat_id)

        return search


class DirectChatInfoView(InfoView):
    def get(self) -> Callable[..., Coroutine[Any, Any, BaseModel | None]]:
        async def get(
            data: self.get_query_model = Query(),  # type: ignore[name-defined]
            user: User = Depends(auth_user),
            session: ObjectSession = Depends(get_object_session),
        ) -> BaseModel | None:
            fields = data.model_dump(exclude_none=True)
            if not fields:
                return None
            result = await self.object_crud.db_crud.get_one(
                session.db,
                whereclause=[self._direct_chat_participant_filter(user.id)],
                **fields,
            )
            return self.response_model(**result.model_dump()) if result else None

        return get

    def search(self) -> Callable[..., Coroutine[Any, Any, SearchResponse[BaseModel]]]:
        async def search(
            search: self.search_query_model = Query(),  # type: ignore[name-defined]
            user: User = Depends(auth_user),
            session: ObjectSession = Depends(get_object_session),
        ) -> SearchResponse[BaseModel]:
            return await self._search(
                session,
                search,
                whereclause=[self._direct_chat_participant_filter(user.id)],
            )

        return search

    def _direct_chat_participant_filter(self, user_id: int) -> ColumnElement[bool]:
        return or_(
            ChatDirect.user_id_one == user_id,
            ChatDirect.user_id_two == user_id,
        )


class ChatMembersInfoView(ChatInfoView):
    def __init__(
        self,
        prefix: str,
        object_crud: ObjectCrud[Any],
        get_query_model: type[BaseModel],
        search_query_model: type[BaseModel],
        response_model: type[BaseModel],
    ) -> None:
        super().__init__(
            prefix=prefix,
            object_crud=object_crud,
            get_query_model=get_query_model,
            search_query_model=search_query_model,
            response_model=response_model,
            dependencies=[Depends(get_chat_members_access)],
        )
