import os
from dataclasses import dataclass


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


@dataclass(frozen=True)
class Settings:
    app_env: str = _env("APP_ENV", "development")
    app_host: str = _env("APP_HOST", "0.0.0.0")
    app_port: int = int(_env("APP_PORT", "8000"))
    postgres_host: str = _env("POSTGRES_HOST", "127.0.0.1")
    postgres_port: int = int(_env("POSTGRES_PORT", "5432"))
    postgres_db: str = _env("POSTGRES_DB", "fbcommentai")
    postgres_user: str = _env("POSTGRES_USER", "fbcommentai")
    postgres_password: str = _env("POSTGRES_PASSWORD", "")
    meta_app_id: str = _env("META_APP_ID")
    meta_app_secret: str = _env("META_APP_SECRET")
    meta_page_access_token: str = _env("META_PAGE_ACCESS_TOKEN")
    meta_page_id: str = _env("META_PAGE_ID")
    ai_provider: str = _env("AI_PROVIDER")
    ai_model: str = _env("AI_MODEL")
    ai_api_key: str = _env("AI_API_KEY")
    sync_interval_seconds: int = int(_env("SYNC_INTERVAL_SECONDS", "300"))


settings = Settings()
