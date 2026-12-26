"""Settings from environment variables. Code reads settings only through this module."""

from functools import lru_cache
from typing import Literal, Self

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Each field reads the environment variable of the same name in upper case."""

    # An invalid setting stops the app, and the error goes to the log. Without this, Pydantic
    # adds part of the configured values to it (`input_value=...`, shortened), which may hold
    # part of DATABASE_URL.
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    # Local development default only; every other environment sets DATABASE_URL.
    # 127.0.0.1, not localhost: on Windows resolving localhost adds about 2 s per connection.
    database_url: str = "postgresql+psycopg://modhub:modhub@127.0.0.1:5432/modhub"
    app_env: Literal["local", "test", "staging", "production"] = "local"
    # Git commit of the running image, returned by GET /api/health. On staging, Render sets
    # RENDER_GIT_COMMIT (ADR 0004). APP_VERSION wins when both are set.
    app_version: str = Field(
        default="dev", validation_alias=AliasChoices("APP_VERSION", "RENDER_GIT_COMMIT")
    )
    log_level: str = "INFO"
    # The login provider (SCRUM-16 R9). create_app refuses `mock` in production.
    auth_provider: Literal["mock", "sso"] = "mock"
    # Where GET /api/auth/login sends the browser. Required when the provider is `sso`.
    sso_login_url: str = ""

    @model_validator(mode="after")
    def _sso_needs_a_login_url(self) -> Self:
        if self.auth_provider == "sso" and not self.sso_login_url.startswith(
            ("https://", "http://")
        ):
            raise ValueError("SSO_LOGIN_URL must be an http(s) URL when AUTH_PROVIDER is sso")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
