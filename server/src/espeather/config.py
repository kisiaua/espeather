from __future__ import annotations

import json
from typing import Annotated, Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _parse_str_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return []
        if raw.startswith("["):
            parsed = json.loads(raw)
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [item.strip() for item in raw.split(",") if item.strip()]
    raise ValueError(f"Cannot parse string list from {type(value).__name__}")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://espeather:espeather@127.0.0.1:5432/espeather"

    mqtt_enabled: bool = True
    mqtt_host: str = "127.0.0.1"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_client_id: str = "espeather-backend"
    mqtt_topics: Annotated[list[str], NoDecode] = ["espeather/#"]
    mqtt_topic_prefix: str = "espeather"
    mqtt_reconnect_base_seconds: float = 2.0
    mqtt_reconnect_max_seconds: float = 30.0

    cors_origins: Annotated[list[str], NoDecode] = ["*"]
    metrics_stale_after_seconds: float = 180.0
    log_level: str = "INFO"

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    @field_validator("mqtt_username", "mqtt_password", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("mqtt_topics", "cors_origins", mode="before")
    @classmethod
    def parse_lists(cls, value: Any) -> list[str]:
        return _parse_str_list(value)
