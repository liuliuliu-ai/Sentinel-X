from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from SX_* environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SX_",
        extra="ignore",
    )

    device_id: str = "sentinel-x-dev-01"
    environment: str = "development"
    log_level: str = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)
    can_interface: str = "virtual"
    can_channel: str = "sentinel-x"
    event_dir: Path = Path("events")


settings = Settings()
