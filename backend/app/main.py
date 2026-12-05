"""Pennywise FastAPI application.

Serves the JSON API under ``/api`` and the compiled React dashboard for every
other path, so a single process runs the whole product.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from .config import FRONTEND_DIST, settings
from .db import SessionLocal, init_db
from .routers import dashboard, goals, insights, pockets, reports, transactions
from .seed import ensure_seed

logger = logging.getLogger("pennywise")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        user = ensure_seed(db)
        logger.info("Pennywise ready for %s", user.email)
    yield


app = FastAPI(
    title="Pennywise API",
    description="Small spends. Smarter savings. AI-powered micro-savings platform.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (dashboard, transactions, goals, pockets, insights, reports):
    app.include_router(module.router)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    return {
        "status": "ok",
        "service": "pennywise",
        "ai_engine": settings.ai_engine,
        "ai_enabled": settings.ai_enabled,
        "database": "sqlite",
    }


@app.get("/api/config", tags=["system"])
def public_config() -> dict:
    """Non-secret configuration the dashboard needs to render its labels."""
    return {
        "tagline": "Small spends. Smarter savings.",
        "currency": "USD",
        "round_up_nearest_cents": settings.round_up_nearest_cents,
        "max_round_up_cents": settings.max_round_up_cents,
        "ai_engine": settings.ai_engine,
        "ai_enabled": settings.ai_enabled,
        "virtual_ledger": True,
    }


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str):
    """Serve the built SPA, falling back to index.html for client routes."""
    if full_path.startswith("api/"):
        return JSONResponse(status_code=404, content={"detail": "Not found"})

    candidate = (FRONTEND_DIST / full_path).resolve()
    if full_path and candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
        return FileResponse(candidate)

    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)

    return JSONResponse(
        status_code=200,
        content={
            "detail": "Frontend build not found. Run `npm run build` to generate frontend/dist.",
            "api": "/docs",
        },
    )
