"""Smart Budget Agent.

Builds a 50/30/20 envelope blended with the user's own spending history and
reports pace, remaining budget and alerts per category.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping

from .. import finance
from .base import base_result, money, transactions_in_range


class SmartBudgetAgent:
    key = "budget"
    name = "Smart Budget Agent"
    description = "Sets adaptive category budgets and watches spending pace."

    def run(self, context: Mapping[str, Any]) -> dict:
        transactions = list(context.get("transactions", []))
        income = int(context.get("monthly_income_cents", 0))
        today: dt.date = context.get("today") or dt.date.today()

        month_start = today.replace(day=1)
        next_month = dt.date(today.year + (today.month == 12), (today.month % 12) + 1, 1)
        history_start = month_start - dt.timedelta(days=60)

        this_month = transactions_in_range(transactions, month_start, next_month)
        history = transactions_in_range(transactions, history_start, next_month)

        month_totals: dict[str, int] = {}
        for txn in this_month:
            category = str(txn.get("category") or "Other")
            month_totals[category] = month_totals.get(category, 0) + int(txn.get("amount_cents", 0))

        history_totals: dict[str, int] = {}
        for txn in history:
            category = str(txn.get("category") or "Other")
            history_totals[category] = history_totals.get(category, 0) + int(txn.get("amount_cents", 0))

        rows = finance.budget_plan(
            income,
            history_totals,
            months_observed=max(2, 1),
        )
        for row in rows:
            row["spent_cents"] = month_totals.get(row["category"], 0)
            row["remaining_cents"] = row["budget_cents"] - row["spent_cents"]
            row["used_ratio"] = (
                round(row["spent_cents"] / row["budget_cents"], 3) if row["budget_cents"] else 0.0
            )
            row["status"] = (
                "over" if row["remaining_cents"] < 0
                else ("watch" if row["used_ratio"] >= 0.85 else "on_track")
            )

        total_budget = sum(row["budget_cents"] for row in rows)
        total_spent = sum(row["spent_cents"] for row in rows)
        progress = finance.month_progress(today)
        pace_ratio = (
            (total_spent / total_budget) / progress["elapsed_ratio"]
            if total_budget and progress["elapsed_ratio"]
            else 0.0
        )
        daily_safe = max(
            int(round((total_budget - total_spent) / max(progress["days_remaining"], 1))), 0
        )
        alerts = [
            {
                "category": row["category"],
                "status": row["status"],
                "message": (
                    f"{row['category']} is over budget by {money(abs(row['remaining_cents']))}."
                    if row["status"] == "over"
                    else f"{row['category']} has {money(row['remaining_cents'])} left this month."
                ),
            }
            for row in rows
            if row["status"] in {"over", "watch"}
        ]

        if pace_ratio > 1.1:
            pace = "ahead of plan"
        elif pace_ratio < 0.9:
            pace = "under plan"
        else:
            pace = "on plan"

        return base_result(
            self,
            f"{money(total_spent)} of {money(total_budget)} budget used · spending is {pace}",
            categories=rows,
            total_budget_cents=total_budget,
            total_spent_cents=total_spent,
            remaining_cents=total_budget - total_spent,
            pace_ratio=round(pace_ratio, 3),
            pace=pace,
            daily_safe_to_spend_cents=daily_safe,
            alerts=alerts,
            savings_target_cents=int(round(income * 0.20)),
            needs_target_cents=int(round(income * 0.50)),
            wants_target_cents=int(round(income * 0.30)),
            month_progress=progress,
        )
