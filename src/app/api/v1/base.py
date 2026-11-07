from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel

from app.crud import ObjectSession
from app.deps.session import get_object_session
from app.schemas.base import SearchQuery
from app.services.generic import view_relation

router = APIRouter()


@router.get("/{path}/get/{id}", response_model=None)
async def get(
    path: str = Path(),
    id: int = Path(),
    session: ObjectSession = Depends(get_object_session),
) -> BaseModel | None:
    data = view_relation.get(path)

    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")

    object_crud = data.object_crud
    result = await object_crud.get_one(session, id=id)
    return data.model(**result.model_dump()) if result else result


@router.get("/{path}/search", response_model=None)
async def search(
    path: str = Path(),
    search: SearchQuery = Query(),
    session: ObjectSession = Depends(get_object_session),
) -> Sequence[BaseModel]:
    data = view_relation.get(path)

    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")

    object_crud = data.object_crud
    fields = search.model_dump()
    if not fields:
        return []

    try:
        result = await object_crud.search(session, **fields)
        return [data.model(**item.model_dump()) for item in result]
    except AttributeError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e
