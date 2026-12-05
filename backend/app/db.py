"""SQLite persistence layer.

The database file lives outside the source tree (``data/pennywise.db`` by
default) so records survive restarts and redeploys that keep the workspace.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import settings

logger = logging.getLogger("pennywise.db")

_connect_args: dict[str, object] = {}
if settings.database_url.startswith("sqlite"):
    _connect_args["check_same_thread"] = False
    # Resolve the sqlite file path and make sure its directory exists. This runs
    # at import time, so a read-only filesystem (Vercel's bundle) must not raise
    # here: a warning keeps the app importable and the real error surfaces on the
    # first connection instead of turning every route into a 500.
    raw_path = settings.database_url.split("sqlite:///")[-1]
    if raw_path and raw_path != ":memory:":
        try:
            Path(raw_path).parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:  # pragma: no cover - depends on the host filesystem
            logger.warning(
                "Cannot create the SQLite directory %s (%s); set "
                "PENNYWISE_DATA_DIR to a writable path such as /tmp/pennywise.",
                Path(raw_path).parent,
                exc,
            )

engine: Engine = create_engine(
    settings.database_url,
    connect_args=_connect_args,
    future=True,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    """Enable foreign keys and WAL journaling for durability."""
    if not settings.database_url.startswith("sqlite"):
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
    except Exception:  # pragma: no cover - in-memory databases reject WAL
        pass
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create all tables. Safe to call on every startup."""
    from . import models  # noqa: F401  (registers mappers)

    models.Base.metadata.create_all(bind=engine)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
