import os

import dotenv
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

test = bool(os.getenv("TEST", ""))
if test:
    dotenv.load_dotenv("settings.test.env")


class DBSettings(BaseModel):
    url: str


class RedisSettings(BaseModel):
    url: str
    namespace: str


class JWTSettings(BaseModel):
    key: str
    algorithm: str
    refresh_exp: int
    access_exp: int


class PasswordSettings(BaseModel):
    salt: str


class VerifyCodeSettings(BaseModel):
    interval: int


class MessageSettings(BaseModel):
    max_files: int


class FileSettings(BaseModel):
    image_formats: list[str]
    base_image_format: str


class S3Settings(BaseModel):
    url: str
    user: str
    password: str
    user_bucket: str
    chat_bucket: str
    message_media: str


class EmailSettings(BaseModel):
    hostname: str
    username: str
    password: str


class Settings(BaseSettings):
    test: bool = test

    db: DBSettings
    redis: RedisSettings
    jwt: JWTSettings
    password: PasswordSettings
    verify_code: VerifyCodeSettings
    message: MessageSettings
    file: FileSettings
    s3: S3Settings
    email: EmailSettings

    model_config = SettingsConfigDict(env_file="settings.env", env_nested_delimiter="__")


settings = Settings()  # type: ignore[call-arg]
