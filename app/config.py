"""Application configuration loaded from environment variables.

12-factor style config: everything is overridable via env vars so the same
image runs in every environment (local, docker-compose, Kubernetes).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_name: str = "DevOps Practice API"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # Database — SQLite by default so it runs with zero setup.
    # Override with e.g. postgresql+psycopg2://user:pass@db:5432/app
    database_url: str = "sqlite:///./app.db"

    # When True the app runs `alembic upgrade head` on startup, so new
    # migrations are applied automatically. In production with several
    # replicas set AUTO_MIGRATE=false and run migrations as a separate
    # deploy step (CI job / Kubernetes Job) to avoid concurrent upgrades.
    auto_migrate: bool = True

    # Security — key required (header X-API-Key) for the management API.
    # Empty = auth disabled, which is only allowed when ENVIRONMENT=development.
    # Generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))"
    api_key: str = ""

    # Rate limiting (per client IP), in "N/second|minute|hour|day" format.
    # Counters live in process memory: with several replicas use Redis instead
    # (RATE_LIMIT_STORAGE_URI=redis://redis:6379).
    rate_limit_enabled: bool = True
    rate_limit_create: str = "10/minute"  # creating short links
    rate_limit_redirect: str = "120/minute"  # following /r/{code}
    rate_limit_storage_uri: str = "memory://"

    # Logging
    log_level: str = "INFO"
    log_json: bool = False


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
