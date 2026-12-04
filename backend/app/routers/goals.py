"""Savings goal endpoints."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import finance
from ..db import get_db
from ..models import Goal, Pocket, User
from ..orchestrator import orchestrator
from ..schemas import ContributionCreate, GoalCreate, GoalUpdate
from ..serializers import goal_payload
from .deps import current_user

router = APIRouter(prefix="/api/goals", tags=["goals"])


def _goal_or_404(db: Session, user: User, goal_id: int) -> Goal:
    goal = db.get(Goal, goal_id)
    if not goal or goal.user_id != user.id:
        raise HTTPException(status_code=404, detail="Goal not found")
    return goal


@router.get("")
def list_goals(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    goals = db.scalars(
        select(Goal).where(Goal.user_id == user.id).order_by(Goal.priority, Goal.id)
    ).all()
    items = [goal_payload(g) for g in goals]
    return {
        "items": items,
        "total_target_cents": sum(g["target_cents"] for g in items),
        "total_saved_cents": sum(g["saved_cents"] for g in items),
    }


@router.post("", status_code=201)
def create_goal(
    payload: GoalCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    pocket: Pocket | None = None
    if payload.create_pocket:
        pocket = Pocket(
            user_id=user.id,
            name=payload.name,
            emoji=payload.emoji,
            color="#a78bfa",
            is_primary=False,
        )
        db.add(pocket)
        db.flush()

    goal = Goal(
        user_id=user.id,
        pocket_id=pocket.id if pocket else None,
        name=payload.name.strip(),
        emoji=payload.emoji,
        target_cents=finance.to_cents(payload.target),
        deadline=payload.deadline,
        priority=payload.priority,
        status="active",
    )
    db.add(goal)
    db.commit()
    return {
        "goal": goal_payload(goal),
        "dashboard": orchestrator.snapshot(db, user),
    }


@router.patch("/{goal_id}")
def update_goal(
    goal_id: int,
    payload: GoalUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    goal = _goal_or_404(db, user, goal_id)
    if payload.name is not None:
        goal.name = payload.name.strip()
    if payload.target is not None:
        goal.target_cents = finance.to_cents(payload.target)
        if goal.saved_cents >= goal.target_cents:
            goal.status = "completed"
    if payload.emoji is not None:
        goal.emoji = payload.emoji
    if payload.deadline is not None:
        goal.deadline = payload.deadline
    if payload.priority is not None:
        goal.priority = payload.priority
    if payload.status is not None:
        if payload.status not in {"active", "completed", "paused"}:
            raise HTTPException(status_code=400, detail="Invalid goal status")
        goal.status = payload.status
    db.commit()
    return {"goal": goal_payload(goal), "dashboard": orchestrator.snapshot(db, user)}


@router.post("/{goal_id}/contribute")
def contribute_to_goal(
    goal_id: int,
    payload: ContributionCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    goal = _goal_or_404(db, user, goal_id)
    try:
        result = orchestrator.record_saving(
            db,
            user,
            amount_cents=finance.to_cents(payload.amount),
            pocket_id=goal.pocket_id,
            goal_id=goal.id,
            kind="goal_contribution",
            description=payload.description or f"Top-up to {goal.name}",
            force=payload.force,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not result["accepted"]:
        raise HTTPException(status_code=409, detail=result["reason"])
    return result


@router.delete("/{goal_id}")
def delete_goal(
    goal_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    goal = _goal_or_404(db, user, goal_id)
    if goal.saved_cents > 0:
        raise HTTPException(
            status_code=409,
            detail="Move the saved balance out of this goal before deleting it.",
        )
    pocket = goal.pocket
    db.delete(goal)
    if pocket and not pocket.is_primary:
        db.delete(pocket)
    db.commit()
    return {"deleted": goal_id, "dashboard": orchestrator.snapshot(db, user)}


@router.get("/{goal_id}/plan")
def goal_plan(
    goal_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    goal = _goal_or_404(db, user, goal_id)
    progress = goal_payload(goal)
    saved_today = dt.date.today()
    weeks_left = (
        max(((goal.deadline - saved_today).days // 7), 1) if goal.deadline else None
    )
    return {
        "goal": progress,
        "weekly_target_cents": (
            int(round(progress["remaining_cents"] / weeks_left)) if weeks_left else 0
        ),
        "months_left": (
            (goal.deadline.year - saved_today.year) * 12
            + (goal.deadline.month - saved_today.month)
            if goal.deadline
            else None
        ),
        "allocation_note": (
            "Round-ups are weighted toward high-priority goals with nearer deadlines."
        ),
    }
