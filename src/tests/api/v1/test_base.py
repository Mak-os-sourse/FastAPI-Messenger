from httpx import AsyncClient

from tests.factories.user import UserFactory


async def test_get(client: AsyncClient):
    user = await UserFactory.create()

    res = await client.get(f"/user/get/{user.id}")

    assert res.status_code == 200
    assert res.json()["id"] == user.id


async def test_get_none(client: AsyncClient):
    res = await client.get("/user/get/1")

    assert res.status_code == 200
    assert res.json() is None


async def test_search(client: AsyncClient):
    user = await UserFactory.create()

    res = await client.get("/user/search", params={"name": user.name[:-3]})

    data = res.json()

    assert res.status_code == 200
    assert data
    assert data[0]["id"] == user.id


async def test_search_no_results(client: AsyncClient):
    res = await client.get("/user/search", params={"name": None})

    data = res.json()

    assert res.status_code == 200
    assert data == []


async def test_search_no_field(client: AsyncClient):
    res = await client.get("/user/search", params={"test": None})

    assert res.status_code == 400


async def test_search_no_fields(client: AsyncClient):
    await UserFactory.create()
    res = await client.get("/user/search")

    data = res.json()

    assert res.status_code == 200
    assert data == []
