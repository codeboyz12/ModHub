"""Settings from environment variables. Code reads settings only through this module."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Each field reads the environment variable of the same name in upper case."""

    # Local development default only; every other environment sets DATABASE_URL.
    database_url: str = "postgresql+psycopg://modhub:modhub@localhost:5432/modhub"
    app_env: Literal["local", "test", "staging", "production"] = "local"
    # Git commit of the running image, returned by GET /api/health. On staging, Render sets
    # RENDER_GIT_COMMIT (ADR 0004). APP_VERSION wins when both are set.
    app_version: str = Field(
        default="dev", validation_alias=AliasChoices("APP_VERSION", "RENDER_GIT_COMMIT")
    )
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
