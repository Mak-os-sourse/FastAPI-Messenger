import base64

from taskiq import TaskiqDepends

from app.aws import S3Storage, get_storage
from app.exc.file import UnsupportedMediaFormat
from app.tasks.broker import broker
from app.tasks.services.ffmpeg_tools import FormatFile, ffmpeg_tools


@broker.task("save-convert", retry_on_error=True)
async def save_convert(
    file: str,
    key: str,
    new_key: str,
    bucket: str,
    storage: S3Storage = TaskiqDepends(get_storage),
) -> None:
    format_file = key.rsplit(".", maxsplit=1)[-1]
    format = getattr(FormatFile, format_file, None)
    if format is None:
        raise UnsupportedMediaFormat()

    file_data = base64.b64decode(file.encode())

    data = await ffmpeg_tools.convert(file=file_data, output_format=format)

    await storage.upload(bucket=bucket, key=new_key, file=data)
