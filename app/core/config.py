"""Application settings loaded from environment variables / .env file."""

from decimal import Decimal
from functools import lru_cache
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

SUPPORTED_LANGUAGES = ("ru", "en")


class Settings(BaseSettings):
    """Typed configuration. Secrets live only in the environment, never in code."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: SecretStr
    database_url: str = "sqlite+aiosqlite:///./data/expenses.db"
    # NoDecode: pydantic-settings would otherwise expect JSON for list fields.
    allowed_user_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)

    default_currency: str = Field(default="KZT", min_length=3, max_length=3)
    default_timezone: str = "Asia/Almaty"
    default_language: str = "ru"
    max_amount: Decimal = Decimal("1000000000")

    log_level: str = "INFO"
    log_json: bool = False

    @field_validator("allowed_user_ids", mode="before")
    @classmethod
    def _split_user_ids(cls, value: object) -> object:
        """Accept "1,2,3" (or an empty string) from the environment."""
        if isinstance(value, str):
            return [int(part) for part in value.split(",") if part.strip()]
        return value

    @field_validator("default_timezone")
    @classmethod
    def _validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown timezone: {value}") from exc
        return value

    @field_validator("default_language")
    @classmethod
    def _validate_language(cls, value: str) -> str:
        if value not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Language must be one of {SUPPORTED_LANGUAGES}")
        return value

    @field_validator("default_currency")
    @classmethod
    def _upper_currency(cls, value: str) -> str:
        return value.upper()


@lru_cache
def get_settings() -> Settings:
    """Build settings once; call ``get_settings.cache_clear()`` in tests if needed."""
    return Settings()  # type: ignore[call-arg]  # values come from the environment
