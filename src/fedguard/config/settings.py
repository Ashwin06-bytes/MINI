"""Application settings and YAML configuration loader."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="FEDGUARD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = Field(default="development")
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    database_url: str = Field(default="sqlite:///./fedguard.db")
    jwt_secret: str = Field(default="dev-only-insecure-secret-change-me")
    jwt_algorithm: str = Field(default="HS256")
    jwt_expire_minutes: int = Field(default=60)
    config_path: Path = Field(default=Path("configs/base.yaml"))
    log_level: str = Field(default="INFO")


def load_yaml_config(path: Path | str | None = None) -> dict[str, Any]:
    """Load a YAML configuration file into a dictionary."""
    target = Path(path) if path is not None else get_settings().config_path
    if not target.exists():
        raise FileNotFoundError(f"Configuration file not found: {target}")
    with target.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping in YAML config: {target}")
    return data


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
