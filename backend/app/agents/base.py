"""Shared helpers and the agent contract for Pennywise's specialist agents.

Agents are pure Python: they receive a plain context dictionary and return a
JSON-serialisable dictionary. That keeps them testable without a database and
lets the orchestrator compose them freely.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping, Protocol, Sequence


def money(cents: int | float | None) -> str:
    """Format integer cents as a display string, e.g. ``1234`` -> ``$12.34``."""
    value = (cents or 0) / 100
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def as_datetime(value: Any) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        return value
    if isinstance(value, dt.date):
        return dt.datetime(value.year, value.month, value.day)
    if isinstance(value, str):
        try:
            return dt.datetime.fromisoformat(value.replace("Z", ""))
        except ValueError:
            return None
    return None


def as_date(value: Any) -> dt.date | None:
    parsed = as_datetime(value)
    return parsed.date() if parsed else None


class Agent(Protocol):
    """Structural contract implemented by every specialist agent."""

    key: str
    name: str
    description: str

    def run(self, context: Mapping[str, Any]) -> dict:
        ...


def base_result(agent: "Agent", headline: str, **payload: Any) -> dict:
    return {
        "agent": agent.key,
        "name": agent.name,
        "description": agent.description,
        "headline": headline,
        "engine": "rules",
        **payload,
    }


def transactions_in_range(
    transactions: Sequence[Mapping], start: dt.date, end: dt.date
) -> list[Mapping]:
    """Filter transactions to ``start <= day < end``."""
    selected = []
    for txn in transactions:
        occurred = as_datetime(txn.get("occurred_at"))
        if occurred and start <= occurred.date() < end:
            selected.append(txn)
    return selected
