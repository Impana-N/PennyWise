"""Pytest configuration.

The test database is a throwaway SQLite file created before the application is
imported, so the real ``data/pennywise.db`` is never touched.
"""

from __future__ import annotations

import os
import tempfile

_TMP_DIR = tempfile.mkdtemp(prefix="pennywise-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR}/pennywise-test.db"
os.environ["PENNYWISE_DATA_DIR"] = _TMP_DIR
os.environ["PENNYWISE_AI_TIMEOUT"] = "3"
# Force the deterministic rules engine: tests never call a paid provider.
os.environ.pop("OPENAI_API_KEY", None)
os.environ.pop("AI_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.app.db import SessionLocal, init_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.seed import ensure_seed  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def db_session():
    init_db()
    with SessionLocal() as session:
        ensure_seed(session)
        yield session
