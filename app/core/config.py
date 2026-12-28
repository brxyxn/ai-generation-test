"""Application settings, loaded from environment variables and an optional .env file."""

from functools import lru_cache
from typing import Annotated, Literal

from fastapi import Depends, Request
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FastAPI Backend"
    environment: Literal["local", "staging", "production"] = "local"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    # Comma-free JSON list in env, e.g. CORS_ORIGINS='["http://localhost:3000"]'
    cors_origins: list[str] = []

    database_url: str = "sqlite:///./app.db"

    ai_provider: Literal["mock"] = "mock"

    @property
    def docs_enabled(self) -> bool:
        return self.environment != "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_app_settings(request: Request) -> Settings:
    """Return the settings this app was created with, not the process-wide defaults."""
    return request.app.state.settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
