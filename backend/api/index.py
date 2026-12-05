"""Vercel serverless entry point for the Pennywise FastAPI backend.

The Vercel project uses ``backend`` as its **Root Directory**, so this file is
deployed as the function ``api/index.py`` and every request is rewritten to it
(see ``backend/vercel.json``).

Vercel does not set ``PYTHONPATH`` and only the function's own directory is
importable by default, while the application package lives in ``backend/app``.
Adding the project root to ``sys.path`` before importing makes ``app.main``
resolve exactly as it does inside the container image, where the Dockerfile sets
``PYTHONPATH=/app/backend`` and runs ``uvicorn app.main:app``.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app  # noqa: E402  (imported after the sys.path bootstrap)

__all__ = ["app"]
