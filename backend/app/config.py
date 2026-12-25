"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for Dellivery NDR Rescue."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Gemini LLM
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Hosted Mock TMS Sandbox
    tms_base_url: str = "https://d1koyi9gmfyw6w.cloudfront.net"
    tms_api_key: str = ""
    tms_rate_limit_per_min: int = 25  # Strictly under the 30 req/min limit
    tms_max_retries: int = 4
    tms_timeout_seconds: float = 12.0

    # SQLite database path (relative to repo root or absolute)
    db_path: str = "backend/data/dellivery.db"

    # Critical Automated Evaluation Hooks flag
    enable_eval_hooks: bool = True

    # Demo Ops Console auth
    ops_demo_email: str = "ops@dellivery.in"
    ops_demo_password: str = "dellivery-demo-2026"
    ops_token_secret: str = "dellivery-dev-secret-change-in-prod"

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_db_path(self) -> Path:
        p = Path(self.db_path)
        if not p.is_absolute():
            # Resolve relative to repository root (two levels above backend/app/config.py)
            repo_root = Path(__file__).resolve().parents[2]
            p = repo_root / p
        return p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
