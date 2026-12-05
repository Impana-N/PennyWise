"""Application configuration for Pennywise.

All configuration is environment driven so that secrets (notably the AI API key)
never leave the backend. Nothing in this module is exposed to the browser.

Every value is parsed defensively: a variable that is unset, blank or malformed
falls back to a safe default instead of raising while this module is imported.
That matters on serverless platforms such as Vercel, where one import-time
exception turns every route (including ``/api/health``) into a 500.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger("pennywise.config")

BASE_DIR = Path(__file__).resolve().parents[2]


def _env_str(name: str, default: str) -> str:
    """Return a stripped environment value, falling back when unset or blank."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env_str(name, str(default)))
    except ValueError:
        logger.warning("Ignoring non-numeric %s=%r; using %s", name, os.getenv(name), default)
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(_env_str(name, str(default)))
    except ValueError:
        logger.warning("Ignoring non-numeric %s=%r; using %s", name, os.getenv(name), default)
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def _env_list(name: str, default: str) -> list[str]:
    return [item.strip() for item in _env_str(name, default).split(",") if item.strip()]


# Serverless platforms ship a read-only bundle: only /tmp is writable there.
_ON_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
_DEFAULT_DATA_DIR = Path("/tmp/pennywise") if _ON_VERCEL else BASE_DIR / "data"

# Overridable everywhere; on Vercel set PENNYWISE_DATA_DIR=/tmp/pennywise.
DATA_DIR = Path(_env_str("PENNYWISE_DATA_DIR", str(_DEFAULT_DATA_DIR))).expanduser()
# The compiled React dashboard served by FastAPI in production.
FRONTEND_DIST = Path(
    _env_str("PENNYWISE_FRONTEND_DIST", str(BASE_DIR / "frontend" / "dist"))
).expanduser()

# Any *.vercel.app frontend (production or preview) may call the API. Set
# PENNYWISE_CORS_ORIGINS to restrict it to your exact domain(s).
_DEFAULT_CORS_ORIGIN_REGEX = r"https://[a-zA-Z0-9-]+(\.[a-zA-Z0-9-]+)*\.vercel\.app"


class Settings:
    """Runtime settings resolved once at import time."""

    app_name: str = "Pennywise"
    tagline: str = "Small spends. Smarter savings."
    version: str = "1.0.0"

    database_url: str = _env_str("DATABASE_URL", f"sqlite:///{DATA_DIR / 'pennywise.db'}")

    # AI provider credentials stay server side only.
    ai_api_key: str | None = (
        _env_str("OPENAI_API_KEY", "") or _env_str("AI_API_KEY", "")
    ) or None
    ai_base_url: str = _env_str("OPENAI_BASE_URL", "https://api.openai.com/v1")
    ai_model: str = _env_str("PENNYWISE_AI_MODEL", "gpt-4o-mini")
    ai_timeout_seconds: float = _env_float("PENNYWISE_AI_TIMEOUT", 25.0)

    # Round-up engine: round each spend up to the next whole currency unit.
    round_up_nearest_cents: int = _env_int("PENNYWISE_ROUND_UP_NEAREST", 100)
    round_up_enabled: bool = _env_bool("PENNYWISE_ROUND_UPS", True)
    max_round_up_cents: int = _env_int("PENNYWISE_MAX_ROUND_UP_CENTS", 99)

    demo_user_email: str = _env_str("PENNYWISE_DEMO_EMAIL", "ava@pennywise.app")

    # CORS: the dev server and a separately deployed frontend use other origins.
    cors_origins: list[str] = _env_list(
        "PENNYWISE_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    )
    cors_origin_regex: str | None = (
        _env_str("PENNYWISE_CORS_ORIGIN_REGEX", _DEFAULT_CORS_ORIGIN_REGEX) or None
    )

    @property
    def ai_enabled(self) -> bool:
        """True when a backend AI key is configured."""
        return bool(self.ai_api_key)

    @property
    def ai_engine(self) -> str:
        return "llm" if self.ai_enabled else "rules"


settings = Settings()
