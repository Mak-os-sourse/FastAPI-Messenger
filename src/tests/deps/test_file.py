from io import BytesIO

import pytest
from fastapi import UploadFile
from PIL import Image

from app.deps.file import get_image
from app.exc.file import UnsupportedMediaType


async def test_get_image_returns_image_and_rewinds_stream():
    stream = BytesIO()
    with Image.new("RGB", (1, 1)) as source:
        source.save(stream, format="PNG")
    content = stream.getvalue()
    stream.seek(0)
    image = UploadFile(file=stream, filename="image.png")

    result = await get_image(image=image)

    assert result is image
    assert stream.tell() == 0
    assert await result.read() == content


async def test_get_image_rejects_unsupported_content():
    stream = BytesIO(b"hello world!")
    image = UploadFile(file=stream, filename="image.png")

    with pytest.raises(UnsupportedMediaType):
        await get_image(image=image)
