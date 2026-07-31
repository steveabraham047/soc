from functools import lru_cache

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "Autonomous SOC"
    app_version: str = "1.0.0-sentinel"
    environment: str = "development"
    debug: bool = True

    database_url: str = "postgresql://asoc_user:asoc_password@localhost:5432/asoc_sentinel"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    max_log_upload_bytes: int = 5_242_880  # 5 MiB
    max_log_line_length: int = 32_768

    detection_ssh_bruteforce_window_seconds: int = 300
    detection_ssh_bruteforce_threshold: int = 3
    detection_failed_logins_window_seconds: int = 600
    detection_failed_logins_threshold: int = 3
    detection_port_scan_window_seconds: int = 60
    detection_port_scan_threshold: int = 5

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
