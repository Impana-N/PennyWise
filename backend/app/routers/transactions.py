"""Transaction history and transaction entry endpoints."""

from __future__ import annotations

import datetime as dt
import random

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import finance
from ..db import get_db
from ..models import Transaction, User
from ..orchestrator import orchestrator
from ..schemas import SimulateRequest, TransactionCreate
from ..seed import MERCHANTS
from ..serializers import transaction_payload
from .deps import current_user

router = APIRouter(prefix="/api/transactions", tags=["transactions"])


@router.get("")
def list_transactions(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    category: str | None = None,
    search: str | None = None,
    month: str | None = Query(default=None, description="YYYY-MM"),
) -> dict:
    rows = db.scalars(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.occurred_at.desc())
    ).all()

    if month:
        try:
            start, end = finance.parse_month(month)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        rows = [t for t in rows if start <= t.occurred_at.date() < end]
    if category and category != "All":
        rows = [t for t in rows if t.category == category]
    if search:
        needle = search.lower()
        rows = [
            t for t in rows
            if needle in t.merchant.lower() or needle in t.description.lower()
        ]

    items = [transaction_payload(t) for t in rows[:limit]]
    categories = sorted({t.category for t in rows})
    return {
        "items": items,
        "count": len(rows),
        "total_cents": sum(t.amount_cents for t in rows),
        "round_up_cents": sum(t.round_up_cents for t in rows),
        "categories": categories,
    }


@router.post("", status_code=201)
def create_transaction(
    payload: TransactionCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = orchestrator.process_transaction(
            db,
            user,
            merchant=payload.merchant,
            amount_cents=finance.to_cents(payload.amount),
            description=payload.description,
            category=payload.category,
            occurred_at=payload.occurred_at,
            source="manual",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.post("/simulate", status_code=201)
def simulate_transactions(
    payload: SimulateRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Add realistic demo transactions and their round-ups (no real bank data)."""
    rng = random.Random()
    created = []
    candidates = [m for m in MERCHANTS if m[0] != "Maple Court Rent"]
    for _ in range(payload.count):
        merchant, category, low, high, _weight = rng.choices(
            candidates, weights=[m[4] for m in candidates]
        )[0]
        amount = rng.randint(low, high)
        result = orchestrator.process_transaction(
            db,
            user,
            merchant=merchant,
            amount_cents=amount,
            category=category,
            description="Demo transaction",
            source="simulated",
        )
        created.append(result["transaction"])

    return {
        "created": created,
        "round_up_cents": sum(t["round_up_cents"] for t in created),
        "dashboard": orchestrator.snapshot(db, user),
    }


@router.get("/categories")
def list_categories(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    rows = db.scalars(
        select(Transaction.category)
        .where(Transaction.user_id == user.id)
        .distinct()
    ).all()
    return {
        "categories": [
            {"name": name, "color": finance.CATEGORY_COLORS.get(name, "#94a3b8")}
            for name in sorted(rows)
        ]
    }
