"""Transaction Agent.

Responsibilities:
* categorise merchants using the deterministic keyword engine,
* compute the round-up for every spend,
* summarise volume, anomalies and duplicate charges.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping

from .. import finance
from .base import base_result, money, transactions_in_range


class TransactionAgent:
    key = "transaction"
    name = "Transaction Agent"
    description = "Categorises spending, calculates round-ups and flags anomalies."

    def categorise(self, merchant: str, description: str = "") -> str:
        return finance.categorize(merchant, description)

    def round_up_for(self, amount_cents: int, nearest: int = 100) -> int:
        return finance.round_up(amount_cents, nearest)

    def run(self, context: Mapping[str, Any]) -> dict:
        transactions = list(context.get("transactions", []))
        today: dt.date = context.get("today") or dt.date.today()
        nearest = int(context.get("round_up_nearest_cents", 100))
        month_start = today.replace(day=1)
        next_month = dt.date(today.year + (today.month == 12), (today.month % 12) + 1, 1)

        this_month = transactions_in_range(transactions, month_start, next_month)
        total_cents = sum(int(t.get("amount_cents", 0)) for t in transactions)
        month_cents = sum(int(t.get("amount_cents", 0)) for t in this_month)
        roundups = sum(finance.round_up(int(t.get("amount_cents", 0)), nearest) for t in this_month)

        duplicates = finance.detect_duplicates(transactions)
        impulse = finance.detect_impulse_spends(transactions)
        largest = max(transactions, key=lambda t: int(t.get("amount_cents", 0)), default=None)

        headline = (
            f"{len(transactions)} transactions tracked · {money(month_cents)} spent this month · "
            f"{money(roundups)} in round-ups"
        )

        return base_result(
            self,
            headline,
            totals={
                "count": len(transactions),
                "amount_cents": total_cents,
                "month_count": len(this_month),
                "month_amount_cents": month_cents,
                "round_up_cents": roundups,
                "average_cents": int(round(total_cents / len(transactions))) if transactions else 0,
            },
            largest=(
                {
                    "merchant": largest.get("merchant"),
                    "amount_cents": int(largest.get("amount_cents", 0)),
                    "category": largest.get("category"),
                }
                if largest
                else None
            ),
            duplicates=duplicates,
            impulse=impulse[:5],
            categories=finance.category_breakdown(this_month),
            top_merchants=finance.top_merchants(this_month, limit=5),
        )
