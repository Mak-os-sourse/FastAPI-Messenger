from base64 import b64encode
from io import BytesIO

from PIL import Image

from app.aws import S3Storage
from app.tasks.file import save_convert


async def test_save_convert(storage: S3Storage):
    buff = BytesIO()
    image = Image.new("RGB", (1, 1))
    image.save(buff, "JPEG")

    await save_convert(
        file=b64encode(buff.getvalue()).decode(),
        key="test.jpeg",
        new_key="image.png",
        bucket="user-content",
        storage=storage,
    )

    data = await storage.get("user-content", "image.png")
    assert data
