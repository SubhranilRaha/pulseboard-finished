"""Settings, read from environment variables such as DATABASE_URL."""

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # SQLite is the default so that the app also runs without Docker or PostgreSQL.
    database_url: str = "sqlite:///pulseboard.db"

    app_env: str = "local"
    app_version: str = "dev"
    git_sha: str = "unknown"

    check_interval_seconds: int = Field(default=60, ge=1)
    checker_enabled: bool = True


settings = Settings()
