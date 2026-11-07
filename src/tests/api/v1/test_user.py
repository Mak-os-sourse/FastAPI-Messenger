from io import BytesIO

from httpx import AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.aws import S3Storage
from app.core.settings import settings
from app.models import User
from tests.factories import UserFactory
from tests.fake import fake


async def test_get_user_me(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.get("user/me")

    result = res.json()

    assert res.status_code == 200
    assert result["id"] == user.id


async def test_update_user(client: AsyncClient, auth_user):
    new_name = fake.name()
    user = await UserFactory.create()
    auth_user(user)

    res = await client.patch(
        "user/update",
        json={
            "name": new_name,
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["name"] == new_name


async def test_settings_set_user(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.patch(
        "user/settings/set",
        json={
            "type_auth": "totp",
        },
    )

    result = res.json()

    assert res.status_code == 200
    assert result["success"]
    assert user.type_auth == "totp"


async def test_user_update_avatar(client: AsyncClient, storage: S3Storage, auth_user):
    format = settings.file.base_image_format
    user = await UserFactory.create()
    auth_user(user)
    buff = BytesIO()
    image = Image.new("RGB", (1, 1))
    image.save(buff, "JPEG")

    files = {"image": ("test.jpeg", buff, "image/jpeg")}
    res = await client.put("user/avatar/update", files=files)
    result = res.json()

    content = await storage.get(bucket=settings.s3.user_bucket, key=f"avatar-{user.id}.{format}")

    assert res.status_code == 200
    assert user.image is not None
    assert result["success"]
    assert content


async def test_get_user_me_unauthorized(client: AsyncClient):
    res = await client.get("user/me")

    assert res.status_code == 401


async def test_update_user_unauthorized(client: AsyncClient):
    res = await client.patch("user/update", json={"name": fake.name()})

    assert res.status_code == 401


async def test_settings_set_disable_2fa(session: AsyncSession, client: AsyncClient, auth_user):
    user = await UserFactory.create(type_auth="email")
    auth_user(user)

    res = await client.patch("user/settings/set", json={"type_auth": None})

    await session.refresh(user)

    assert res.status_code == 200
    assert res.json()["success"]
    assert user.type_auth is None


async def test_delete_user_removes_user(session: AsyncSession, client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    res = await client.delete("user/delete")

    session.expunge_all()

    assert res.status_code == 200
    assert await session.get(User, user.id) is None


async def test_delete_user_unauthorized(client: AsyncClient):
    res = await client.delete("user/delete")

    assert res.status_code == 401


async def test_user_avatar_unsupported_type(client: AsyncClient, auth_user):
    user = await UserFactory.create()
    auth_user(user)

    files = {"image": ("test.txt", b"not an image", "text/plain")}
    res = await client.put("user/avatar/update", files=files)

    assert res.status_code == 415


async def test_user_avatar_unauthorized(client: AsyncClient):
    buff = BytesIO()
    image = Image.new("RGB", (1, 1))
    image.save(buff, "JPEG")
    files = {"image": ("test.jpeg", buff, "image/jpeg")}

    res = await client.put("user/avatar/update", files=files)

    assert res.status_code == 401
