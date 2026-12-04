"""Monthly report endpoints."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import finance
from ..db import get_db
from ..models import SavingsRecord, Transaction, User
from ..orchestrator import orchestrator
from ..serializers import iso
from .deps import current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])


def _month_transactions(db: Session, user: User, start: dt.date, end: dt.date) -> list[dict]:
    rows = db.scalars(
        select(Transaction)
        .where(
            Transaction.user_id == user.id,
            Transaction.occurred_at >= dt.datetime.combine(start, dt.time.min),
            Transaction.occurred_at < dt.datetime.combine(end, dt.time.min),
        )
        .order_by(Transaction.occurred_at)
    ).all()
    return [
        {
            "id": t.id,
            "merchant": t.merchant,
            "category": t.category,
            "amount_cents": t.amount_cents,
            "round_up_cents": t.round_up_cents,
            "occurred_at": t.occurred_at,
        }
        for t in rows
    ]


@router.get("/months")
def available_months(
    user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    rows = db.scalars(select(Transaction.occurred_at).where(Transaction.user_id == user.id)).all()
    months = sorted({finance.month_key(value) for value in rows}, reverse=True)
    return {"months": months, "current": finance.month_key(dt.date.today())}


@router.get("")
def monthly_report(
    month: str | None = Query(default=None, description="YYYY-MM, defaults to this month"),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    key = month or finance.month_key(dt.date.today())
    try:
        start, end = finance.parse_month(key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    transactions = _month_transactions(db, user, start, end)
    prev_start, prev_end = finance.parse_month(finance.month_key(start - dt.timedelta(days=1)))
    previous = _month_transactions(db, user, prev_start, prev_end)

    records = db.scalars(
        select(SavingsRecord)
        .where(
            SavingsRecord.user_id == user.id,
            SavingsRecord.created_at >= dt.datetime.combine(start, dt.time.min),
            SavingsRecord.created_at < dt.datetime.combine(end, dt.time.min),
        )
        .order_by(SavingsRecord.created_at)
    ).all()

    spent = sum(t["amount_cents"] for t in transactions)
    prev_spent = sum(t["amount_cents"] for t in previous)
    saved = sum(r.amount_cents for r in records if r.amount_cents > 0)
    roundups = sum(r.amount_cents for r in records if r.kind == "roundup" and r.amount_cents > 0)
    withdrawn = sum(-r.amount_cents for r in records if r.amount_cents < 0)

    snapshot = orchestrator.snapshot(db, user)
    categories = finance.category_breakdown(transactions)
    budget = snapshot["budget"]

    return {
        "month": key,
        "label": start.strftime("%B %Y"),
        "period": {"start": iso(start), "end": iso(end - dt.timedelta(days=1))},
        "totals": {
            "spent_cents": spent,
            "income_cents": user.monthly_income_cents,
            "saved_cents": saved,
            "roundups_cents": roundups,
            "withdrawn_cents": withdrawn,
            "net_cents": user.monthly_income_cents - spent,
            "savings_rate": finance.savings_rate(user.monthly_income_cents, saved),
            "transactions": len(transactions),
        },
        "comparison": {
            "previous_month": finance.month_key(prev_start),
            "previous_spent_cents": prev_spent,
            "change_cents": spent - prev_spent,
            "change_pct": round(((spent - prev_spent) / prev_spent) * 100, 1) if prev_spent else 0.0,
        },
        "categories": categories,
        "top_merchants": finance.top_merchants(transactions, 6),
        "daily": finance.daily_series(transactions, days=0, today=start),
        "budget": budget,
        "behaviour": snapshot["behaviour"],
        "spending": {
            "headline": snapshot["spending"].get("headline"),
            "insights": snapshot["spending"].get("insights", []),
        },
        "savings_goal": snapshot["savings_goal"],
        "goals": snapshot["goals"],
        "ai": snapshot["ai"],
        "generated_at": snapshot["generated_at"],
    }
