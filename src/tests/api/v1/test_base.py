from httpx import AsyncClient

from app.main import app
from tests.factories import UserFactory
from tests.fake import fake


async def test_get_by_id(client: AsyncClient) -> None:
    user = await UserFactory.create()

    res = await client.get("/user/get", params={"id": user.id})

    data = res.json()

    assert res.status_code == 200
    assert data["id"] == user.id
    assert data["username"] == user.username


async def test_get_by_string_filter(client: AsyncClient) -> None:
    username = fake.user_name()
    user = await UserFactory.create(username=username)

    res = await client.get("/user/get", params={"username": username})

    data = res.json()

    assert res.status_code == 200
    assert data["id"] == user.id


async def test_get_not_found(client: AsyncClient) -> None:
    res = await client.get("/user/get", params={"id": 999999})

    assert res.status_code == 200
    assert res.json() is None


async def test_search_by_string_filter(client: AsyncClient) -> None:
    user = await UserFactory.create(username="search_target")

    res = await client.get("/user/search", params={"username": "search_target"})

    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["id"] == user.id


async def test_search_special_regex_characters(client: AsyncClient) -> None:
    user = await UserFactory.create(username="search[target")

    res = await client.get("/user/search", params={"username": "["})
    data = res.json()

    assert res.status_code == 200
    assert data["count"] == 1
    assert data["results"][0]["id"] == user.id


async def test_search_pagination_and_order(client: AsyncClient) -> None:
    users = [await UserFactory.create() for _ in range(3)]

    res = await client.get(
        "/user/search",
        params={"order_by": "-id", "limit": 2, "offset": 1},
    )

    data = res.json()
    expected_ids = sorted((user.id for user in users), reverse=True)[1:3]

    assert res.status_code == 200
    assert data["offset"] == 1
    assert data["limit"] == 2
    assert data["count"] == 2
    assert data["count"] == len(data["results"])
    assert [item["id"] for item in data["results"]] == expected_ids


async def test_search_invalid_limit(client: AsyncClient) -> None:
    res = await client.get("/user/search", params={"limit": "not-an-int"})

    assert res.status_code == 422


async def test_search_out_of_range_pagination(client: AsyncClient) -> None:
    limited = await client.get("/user/search", params={"limit": 101})
    negative = await client.get("/user/search", params={"offset": -1})

    assert limited.status_code == 422
    assert negative.status_code == 422


def test_openapi_get_query_params() -> None:
    schema = app.openapi()
    parameters = schema["paths"]["/user/get"]["get"]["parameters"]

    assert {parameter["name"] for parameter in parameters} == {
        "id",
        "username",
        "name",
        "description",
        "create_at",
        "image",
        "type_status",
    }


def test_openapi_search_query_params() -> None:
    schema = app.openapi()
    parameters = schema["paths"]["/user/search"]["get"]["parameters"]
    names = {parameter["name"] for parameter in parameters}

    assert names == {
        "order_by",
        "offset",
        "limit",
        "username",
        "name",
        "description",
        "image",
    }
    assert {"id", "create_at", "type_status"}.isdisjoint(names)


def test_openapi_get_response_uses_user_response() -> None:
    schema = app.openapi()
    response = schema["paths"]["/user/get"]["get"]["responses"]["200"]
    response_schema = response["content"]["application/json"]["schema"]

    assert response_schema["anyOf"][0] == {"$ref": "#/components/schemas/UserResponse"}
    assert response_schema["anyOf"][1] == {"type": "null"}


def test_openapi_search_response_uses_user_response() -> None:
    schema = app.openapi()
    response = schema["paths"]["/user/search"]["get"]["responses"]["200"]
    response_schema = response["content"]["application/json"]["schema"]

    assert response_schema == {"$ref": "#/components/schemas/SearchResponse_UserResponse_"}
