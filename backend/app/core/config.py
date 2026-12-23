"""Application settings, loaded from environment variables (and an optional .env file).

Nothing secret is hard-coded here: every value can be overridden by the environment.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AutoSphere API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Example: postgresql+asyncpg://user:pass@localhost:5433/autosphere
    database_url: PostgresDsn
    database_echo: bool = False

    # Comma-separated in the environment, e.g. "http://localhost:8081,https://app.example"
    cors_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    # Product defaults (see PROJECT_PLAN.md §4)
    default_currency: str = "AED"
    distance_unit: Literal["km"] = "km"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def docs_enabled(self) -> bool:
        return not self.is_production


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
