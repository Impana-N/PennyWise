"""JSON serialisers shared by the orchestrator and API routers."""

from __future__ import annotations

import datetime as dt
from typing import Any

from . import finance
from .models import AgentRun, Goal, Pocket, SavingsRecord, Transaction, User


def iso(value: dt.datetime | dt.date | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            value = value.astimezone(dt.timezone.utc).replace(tzinfo=None)
        return value.isoformat(timespec="seconds") + "Z"
    return value.isoformat()


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "initials": "".join(part[0] for part in user.name.split()[:2]).upper() or "PW",
        "monthly_income_cents": user.monthly_income_cents,
        "balance_cents": user.balance_cents,
        "round_ups_enabled": user.round_ups_enabled,
        "avatar_color": user.avatar_color,
        "created_at": iso(user.created_at),
    }


def transaction_payload(txn: Transaction) -> dict:
    return {
        "id": txn.id,
        "merchant": txn.merchant,
        "description": txn.description,
        "category": txn.category,
        "amount_cents": txn.amount_cents,
        "round_up_cents": txn.round_up_cents,
        "round_up_applied": txn.round_up_applied,
        "source": txn.source,
        "occurred_at": iso(txn.occurred_at),
        "color": finance.CATEGORY_COLORS.get(txn.category, finance.CATEGORY_COLORS["Other"]),
    }


def pocket_payload(pocket: Pocket) -> dict:
    return {
        "id": pocket.id,
        "name": pocket.name,
        "emoji": pocket.emoji,
        "color": pocket.color,
        "balance_cents": pocket.balance_cents,
        "is_primary": pocket.is_primary,
        "created_at": iso(pocket.created_at),
        "goal_id": pocket.goals[0].id if pocket.goals else None,
    }


def goal_payload(goal: Goal, today: dt.date | None = None) -> dict:
    raw = {
        "id": goal.id,
        "name": goal.name,
        "emoji": goal.emoji,
        "target_cents": goal.target_cents,
        "saved_cents": goal.saved_cents,
        "deadline": iso(goal.deadline),
        "priority": goal.priority,
        "status": goal.status,
        "pocket_id": goal.pocket_id,
        "pocket_name": goal.pocket.name if goal.pocket else None,
    }
    raw.update(finance.goal_progress(raw, today))
    return raw


def savings_payload(record: SavingsRecord) -> dict:
    return {
        "id": record.id,
        "pocket_id": record.pocket_id,
        "goal_id": record.goal_id,
        "transaction_id": record.transaction_id,
        "amount_cents": record.amount_cents,
        "kind": record.kind,
        "description": record.description,
        "created_at": iso(record.created_at),
    }


def agent_run_payload(run: AgentRun) -> dict:
    return {
        "id": run.id,
        "agent": run.agent,
        "headline": run.headline,
        "engine": run.engine,
        "payload": run.payload(),
        "created_at": iso(run.created_at),
    }
