"""Savings pockets and ledger endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import finance
from ..db import get_db
from ..models import Pocket, SavingsRecord, User
from ..orchestrator import orchestrator
from ..schemas import ContributionCreate, PocketCreate, WithdrawalCreate
from ..serializers import pocket_payload, savings_payload
from .deps import current_user

router = APIRouter(prefix="/api", tags=["pockets"])


@router.get("/pockets")
def list_pockets(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    pockets = db.scalars(
        select(Pocket).where(Pocket.user_id == user.id).order_by(Pocket.is_primary.desc(), Pocket.id)
    ).all()
    items = [pocket_payload(p) for p in pockets]
    return {"items": items, "total_cents": sum(p["balance_cents"] for p in items)}


@router.post("/pockets", status_code=201)
def create_pocket(
    payload: PocketCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    exists = db.scalars(
        select(Pocket).where(Pocket.user_id == user.id, Pocket.name == payload.name.strip())
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="A pocket with that name already exists")
    pocket = Pocket(
        user_id=user.id,
        name=payload.name.strip(),
        emoji=payload.emoji,
        color=payload.color,
    )
    db.add(pocket)
    db.commit()
    return {"pocket": pocket_payload(pocket), "dashboard": orchestrator.snapshot(db, user)}


@router.post("/pockets/{pocket_id}/deposit")
def deposit(
    pocket_id: int,
    payload: ContributionCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = orchestrator.record_saving(
            db,
            user,
            amount_cents=finance.to_cents(payload.amount),
            pocket_id=pocket_id,
            goal_id=payload.goal_id,
            kind="manual",
            description=payload.description,
            force=payload.force,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not result["accepted"]:
        raise HTTPException(status_code=409, detail=result["reason"])
    return result


@router.post("/pockets/{pocket_id}/withdraw")
def withdraw(
    pocket_id: int,
    payload: WithdrawalCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = orchestrator.withdraw(
            db,
            user,
            amount_cents=finance.to_cents(payload.amount),
            pocket_id=pocket_id,
            goal_id=payload.goal_id,
            description=payload.description,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not result["accepted"]:
        raise HTTPException(status_code=409, detail=result["reason"])
    return result


@router.get("/ledger")
def ledger(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=300),
    kind: str | None = None,
) -> dict:
    query = select(SavingsRecord).where(SavingsRecord.user_id == user.id)
    if kind:
        query = query.where(SavingsRecord.kind == kind)
    rows = db.scalars(query.order_by(SavingsRecord.created_at.desc()).limit(limit)).all()
    items = [savings_payload(r) for r in rows]
    return {
        "items": items,
        "credited_cents": sum(i["amount_cents"] for i in items if i["amount_cents"] > 0),
        "debited_cents": sum(-i["amount_cents"] for i in items if i["amount_cents"] < 0),
    }
