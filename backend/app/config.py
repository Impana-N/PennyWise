"""Application configuration for Pennywise.

All configuration is environment driven so that secrets (notably the AI API key)
never leave the backend. Nothing in this module is exposed to the browser.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("PENNYWISE_DATA_DIR", BASE_DIR / "data"))
# The compiled React dashboard served by FastAPI in production.
FRONTEND_DIST = Path(os.getenv("PENNYWISE_FRONTEND_DIST", BASE_DIR / "frontend" / "dist"))


class Settings:
    """Runtime settings resolved once at import time."""

    app_name: str = "Pennywise"
    tagline: str = "Small spends. Smarter savings."
    version: str = "1.0.0"

    database_url: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{DATA_DIR / 'pennywise.db'}"
    )

    # AI provider credentials stay server side only.
    ai_api_key: str | None = os.getenv("OPENAI_API_KEY") or os.getenv("AI_API_KEY")
    ai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    ai_model: str = os.getenv("PENNYWISE_AI_MODEL", "gpt-4o-mini")
    ai_timeout_seconds: float = float(os.getenv("PENNYWISE_AI_TIMEOUT", "25"))

    # Round-up engine: round each spend up to the next whole currency unit.
    round_up_nearest_cents: int = int(os.getenv("PENNYWISE_ROUND_UP_NEAREST", "100"))
    round_up_enabled: bool = os.getenv("PENNYWISE_ROUND_UPS", "true").lower() != "false"
    max_round_up_cents: int = int(os.getenv("PENNYWISE_MAX_ROUND_UP_CENTS", "99"))

    demo_user_email: str = os.getenv("PENNYWISE_DEMO_EMAIL", "ava@pennywise.app")

    # CORS: the dev server runs on a different origin; production is same-origin.
    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "PENNYWISE_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        ).split(",")
        if origin.strip()
    ]

    @property
    def ai_enabled(self) -> bool:
        """True when a backend AI key is configured."""
        return bool(self.ai_api_key)

    @property
    def ai_engine(self) -> str:
        return "llm" if self.ai_enabled else "rules"


settings = Settings()
