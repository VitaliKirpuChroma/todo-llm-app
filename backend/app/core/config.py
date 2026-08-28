"""Application settings, loaded from the process environment and the repo-root .env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .../backend/app/core/config.py -> .../backend -> repository root
BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR.parent / ".env"


class Settings(BaseSettings):
    """Runtime configuration. Secrets come from the environment, never from code."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Optional: without a key the app parses natural language offline instead.
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5"

    database_url: str = "sqlite:///./tasks.db"

    # The Vite dev server; CORS stays closed to everything else.
    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )

    @property
    def llm_configured(self) -> bool:
        """True when an Anthropic key is available. Never exposes the key itself."""
        return bool(self.anthropic_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Settings are read once per process."""
    return Settings()
