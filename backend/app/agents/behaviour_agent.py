"""Financial Behaviour Agent.

Scores saving and spending habits, then turns the score into concrete,
non-judgemental recommendations.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Mapping

from .. import finance
from .base import as_date, base_result, money, transactions_in_range


class FinancialBehaviourAgent:
    key = "behaviour"
    name = "Financial Behaviour Agent"
    description = "Scores habits, streaks and impulse behaviour to coach better choices."

    def run(self, context: Mapping[str, Any]) -> dict:
        transactions = list(context.get("transactions", []))
        savings = list(context.get("savings_records", []))
        income = int(context.get("monthly_income_cents", 0))
        today: dt.date = context.get("today") or dt.date.today()

        month_start = today.replace(day=1)
        next_month = dt.date(today.year + (today.month == 12), (today.month % 12) + 1, 1)
        this_month = transactions_in_range(transactions, month_start, next_month)
        spent_month = sum(int(t.get("amount_cents", 0)) for t in this_month)

        saved_dates = [
            as_date(record.get("created_at"))
            for record in savings
            if int(record.get("amount_cents", 0)) > 0
        ]
        saved_dates = [d for d in saved_dates if d]
        saved_month = sum(
            int(r.get("amount_cents", 0))
            for r in savings
            if int(r.get("amount_cents", 0)) > 0
            and (as_date(r.get("created_at")) or today) >= month_start
        )

        rate = finance.savings_rate(income, saved_month)
        streak = finance.savings_streak(saved_dates, today)
        impulse = finance.detect_impulse_spends(transactions)
        duplicates = finance.detect_duplicates(transactions)
        impulse_total = sum(item["amount_cents"] for item in impulse)
        spend_ratio = (spent_month / income) if income else 0.0
        impulse_ratio = (len(impulse) / len(this_month)) if this_month else 0.0

        score = 50.0
        score += min(rate / 0.20, 1.0) * 22  # savings rate vs 20% target
        score += min(streak * 3, 15)  # consistency
        score += max(0.0, 1.0 - min(spend_ratio, 1.0)) * 15
        score -= min(impulse_ratio * 45, 18)
        score -= min(len(duplicates) * 4, 8)
        score = int(max(0, min(100, round(score))))

        if score >= 85:
            label, grade = "Excellent", "A"
        elif score >= 75:
            label, grade = "Strong", "B+"
        elif score >= 65:
            label, grade = "Good", "B"
        elif score >= 55:
            label, grade = "Building", "C"
        elif score >= 40:
            label, grade = "Needs attention", "D"
        else:
            label, grade = "At risk", "E"

        recommendations: list[dict] = []
        if rate < 0.20:
            gap = int(round(income * 0.20 - saved_month))
            recommendations.append(
                {
                    "id": "raise-rate",
                    "title": "Lift your savings rate",
                    "body": (
                        f"You are saving {round(rate * 100, 1)}% of income this month. "
                        f"Another {money(max(gap, 0))} would hit the 20% benchmark."
                    ),
                    "impact_cents": max(gap, 0),
                }
            )
        if streak == 0 and saved_dates:
            recommendations.append(
                {
                    "id": "restart-streak",
                    "title": "Restart your saving streak",
                    "body": "No savings this week yet. A single round-up keeps the habit alive.",
                    "impact_cents": 0,
                }
            )
        if impulse:
            recommendations.append(
                {
                    "id": "impulse-rule",
                    "title": "Add a 24-hour rule for late-night buys",
                    "body": (
                        f"{len(impulse)} small evening purchases totalling {money(impulse_total)}. "
                        "Redirecting half of that would fund your top goal faster."
                    ),
                    "impact_cents": impulse_total // 2,
                }
            )
        if spend_ratio > 0.8 and income:
            recommendations.append(
                {
                    "id": "spend-ratio",
                    "title": "Spending is close to income",
                    "body": (
                        f"You have used {round(spend_ratio * 100)}% of this month's income. "
                        "Review the two largest categories before adding new commitments."
                    ),
                    "impact_cents": 0,
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "id": "keep-going",
                    "title": "Habits are healthy",
                    "body": "Savings are consistent and spending is well inside income. Keep the routine.",
                    "impact_cents": 0,
                }
            )

        habits = [
            {
                "label": "Savings rate",
                "value": f"{round(rate * 100, 1)}%",
                "status": "good" if rate >= 0.2 else ("fair" if rate > 0.05 else "poor"),
            },
            {
                "label": "Saving streak",
                "value": f"{streak} week{'s' if streak != 1 else ''}",
                "status": "good" if streak >= 3 else ("fair" if streak >= 1 else "poor"),
            },
            {
                "label": "Income used",
                "value": f"{round(spend_ratio * 100)}%",
                "status": "good" if spend_ratio <= 0.7 else ("fair" if spend_ratio <= 0.9 else "poor"),
            },
            {
                "label": "Late-night spends",
                "value": str(len(impulse)),
                "status": "good" if len(impulse) <= 2 else ("fair" if len(impulse) <= 5 else "poor"),
            },
            {
                "label": "Duplicate alerts",
                "value": str(len(duplicates)),
                "status": "good" if not duplicates else "fair",
            },
        ]

        return base_result(
            self,
            f"Habit score {score}/100 ({label}) · saving {round(rate * 100, 1)}% of income",
            score=score,
            grade=grade,
            label=label,
            savings_rate=rate,
            streak_weeks=streak,
            spent_this_month_cents=spent_month,
            saved_this_month_cents=saved_month,
            income_used_ratio=round(spend_ratio, 4),
            impulse_count=len(impulse),
            impulse_total_cents=impulse_total,
            duplicate_count=len(duplicates),
            habits=habits,
            recommendations=recommendations,
        )
