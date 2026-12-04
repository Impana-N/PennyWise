"""Dashboard, session and profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import finance
from ..config import settings
from ..db import get_db
from ..models import User
from ..orchestrator import orchestrator
from ..schemas import SessionUpdate
from ..serializers import user_payload
from .deps import current_user

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/session")
def get_session(user: User = Depends(current_user)) -> dict:
    return {
        "user": user_payload(user),
        "ai": {
            "enabled": settings.ai_enabled,
            "engine": settings.ai_engine,
            "model": settings.ai_model if settings.ai_enabled else None,
            "key_location": "server",
        },
        "agents": orchestrator.agent_registry(),
    }


@router.patch("/session")
def update_session(
    payload: SessionUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    if payload.round_ups_enabled is not None:
        user.round_ups_enabled = payload.round_ups_enabled
    if payload.monthly_income is not None:
        user.monthly_income_cents = finance.to_cents(payload.monthly_income)
    if payload.name is not None:
        user.name = payload.name.strip()
    db.commit()
    return {
        "user": user_payload(user),
        "dashboard": orchestrator.snapshot(db, user),
    }


@router.get("/dashboard")
def get_dashboard(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    """Complete dashboard snapshot: summary, all five agents, ledger and goals."""
    return orchestrator.snapshot(db, user)


@router.post("/demo/reset")
def reset_demo(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    """Rebuild the demonstration ledger from scratch (virtual data only)."""
    from ..seed import ensure_seed

    ensure_seed(db, force=True)
    fresh = db.query(User).order_by(User.id).first()
    if not fresh:
        raise HTTPException(status_code=500, detail="Could not rebuild demo profile")
    return orchestrator.snapshot(db, fresh)
