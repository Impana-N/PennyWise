"""Savings Goal Agent.

Tracks goal progress, decides how round-ups and manual contributions are
allocated, and recommends the smartest next contribution.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping

from .. import finance
from .base import base_result, money


class SavingsGoalAgent:
    key = "savings_goal"
    name = "Savings Goal Agent"
    description = "Tracks goal progress and allocates every spare cent optimally."

    def progress(self, goals, today: dt.date | None = None) -> list[dict]:
        rows = []
        for goal in goals:
            row = dict(goal)
            row.update(finance.goal_progress(goal, today))
            row["target_cents"] = int(goal.get("target_cents", 0))
            row["saved_cents"] = int(goal.get("saved_cents", 0))
            rows.append(row)
        rows.sort(key=lambda row: (row.get("status") != "active", row.get("priority", 2), -row["progress_pct"]))
        return rows

    def allocate(
        self, amount_cents: int, goals, today: dt.date | None = None
    ) -> list[dict]:
        return finance.allocate_savings(amount_cents, goals, today=today)

    def run(self, context: Mapping[str, Any]) -> dict:
        goals = [dict(goal) for goal in context.get("goals", [])]
        today: dt.date = context.get("today") or dt.date.today()
        roundups_month = int(context.get("round_ups_this_month_cents", 0))
        available = int(context.get("available_to_save_cents", 0))

        progress = self.progress(goals, today)
        active = [row for row in progress if row["status"] == "active"]
        completed = [row for row in progress if row["status"] == "completed"]
        total_target = sum(row["target_cents"] for row in progress)
        total_saved = sum(row["saved_cents"] for row in progress)

        recommendation = None
        if active:
            # Prefer high priority, then nearest deadline, then furthest behind.
            def rank(row: dict) -> tuple:
                days_left = row.get("days_left")
                return (
                    row.get("priority", 2),
                    days_left if isinstance(days_left, int) else 10**6,
                    -row["progress_pct"],
                )

            target_goal = sorted(active, key=rank)[0]
            contribution = max(int(target_goal.get("required_monthly_cents", 0)), 1000)
            recommendation = {
                "goal_id": target_goal.get("id"),
                "goal_name": target_goal.get("name"),
                "suggested_cents": min(contribution, available) if available else contribution,
                "reason": (
                    f"Priority {target_goal.get('priority')} goal needing "
                    f"{money(target_goal.get('required_monthly_cents', 0))} a month to land on time."
                ),
            }

        headline = (
            f"{money(total_saved)} saved across {len(active)} active goals "
            f"({round(total_saved / total_target * 100) if total_target else 0}% of targets)"
        )

        return base_result(
            self,
            headline,
            goals=progress,
            active_count=len(active),
            completed_count=len(completed),
            total_target_cents=total_target,
            total_saved_cents=total_saved,
            round_ups_this_month_cents=roundups_month,
            next_round_up_allocation=self.allocate(max(roundups_month, 0), active, today),
            recommendation=recommendation,
        )
