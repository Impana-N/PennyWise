"""Spending insights, agent console and AI brief endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import User
from ..orchestrator import orchestrator
from .deps import current_user

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/insights")
def insights(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    snapshot = orchestrator.snapshot(db, user)
    return {
        "insights": snapshot["insights"],
        "spending": snapshot["spending"],
        "behaviour": snapshot["behaviour"],
        "budget": snapshot["budget"],
        "savings_goal": snapshot["savings_goal"],
        "ai": snapshot["ai"],
        "generated_at": snapshot["generated_at"],
    }


@router.post("/insights/refresh")
async def refresh_insights(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    """Ask the backend AI layer for a fresh written brief.

    The API key lives only on the server. Without a key the deterministic rules
    engine responds and the payload is labelled ``engine: "rules"``.
    """
    result = await orchestrator.refresh_ai_brief(db, user)
    return {
        "ai": result["ai"],
        "dashboard": result["dashboard"],
        "configured": settings.ai_enabled,
    }


@router.get("/agents")
def list_agents(user: User = Depends(current_user)) -> dict:
    return {"agents": orchestrator.agent_registry()}


@router.get("/agents/runs")
def agent_runs(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=12, ge=1, le=50),
) -> dict:
    return {"items": orchestrator.agent_runs(db, user, limit)}


@router.post("/agents/{key}/run")
def run_agent(
    key: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = orchestrator.run_single_agent(db, user, key)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown agent '{key}'") from exc
    return {"result": result, "runs": orchestrator.agent_runs(db, user, 6)}
