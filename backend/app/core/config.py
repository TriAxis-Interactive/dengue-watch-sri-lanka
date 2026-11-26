from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_DEFAULT_SECRETS = frozenset(
    {
        "dev-only-change-me-32-bytes-minimum-secret-key-01",
        "dev-only-change-me-fernet-or-aes256-key-placeholder",
        "dev-only-change-me-hmac-pepper-secret",
    }
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core Application
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "Dengue Watch Sri Lanka"
    app_version: str = "0.1.0"
    app_timezone: str = "Asia/Colombo"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    api_v1_prefix: str = "/api/v1"
    data_backend: Literal["memory", "postgres"] = "memory"
    cors_origins_raw: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000", alias="CORS_ORIGINS"
    )

    # Security & Cryptography
    jwt_secret_key: str = "dev-only-change-me-32-bytes-minimum-secret-key-01"  # noqa: S105
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 14
    pii_encryption_key: str = "dev-only-change-me-fernet-or-aes256-key-placeholder"
    phone_blind_index_pepper: str = "dev-only-change-me-hmac-pepper-secret"

    # PostgreSQL + PostGIS
    database_url: str = (
        "postgresql+asyncpg://dengue_user:dengue_dev_password@localhost:5432/dengue_watch"
    )
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # S3-Compatible Private Object Storage
    s3_endpoint_url: str | None = "http://localhost:9000"
    s3_region: str = "ap-south-1"
    s3_access_key_id: str = "minioadmin"
    s3_secret_access_key: str = "minioadmin_dev_password"  # noqa: S105
    s3_bucket_media: str = "dengue-watch-media-private"
    s3_bucket_audit: str = "dengue-watch-audit-private"
    s3_presigned_expire_seconds: int = 600

    # External Channel Adapters
    sms_provider: Literal["sandbox", "notify_lk", "dialog_esms"] = "sandbox"
    whatsapp_provider: Literal["sandbox", "meta_cloud"] = "sandbox"
    push_provider: Literal["sandbox", "fcm"] = "sandbox"
    email_provider: Literal["sandbox", "smtp", "ses"] = "sandbox"

    # Deferred Feature Flags (Phases 9 & 10)
    feature_ai_breeding_finder: bool = False
    feature_forecasting: bool = False

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins_raw.split(",") if origin.strip()]

    @property
    def is_production_like(self) -> bool:
        return self.app_env in {"staging", "production"}

    @model_validator(mode="after")
    def validate_production_secrets(self) -> Settings:
        if self.is_production_like:
            for field_name in (
                "jwt_secret_key",
                "pii_encryption_key",
                "phone_blind_index_pepper",
            ):
                value = getattr(self, field_name)
                if len(value) < 32 or value in DEV_DEFAULT_SECRETS:
                    raise ValueError(
                        f"{field_name} must be a strong non-default secret (>=32 chars) "
                        f"in {self.app_env}"
                    )
            if self.s3_presigned_expire_seconds > 900:
                raise ValueError("s3_presigned_expire_seconds must not exceed 900 seconds")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
