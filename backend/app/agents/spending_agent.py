"""Spending Intelligence Agent.

Turns raw transactions into ranked, human readable insights: category shifts,
merchant concentration, subscription detection, forecasts and duplicate alerts.
"""

from __future__ import annotations

import datetime as dt
from collections import defaultdict
from typing import Any, Mapping

from .. import finance
from .base import base_result, money, transactions_in_range

SUBSCRIPTION_MERCHANTS = {
    "netflix", "spotify", "disney", "hbo", "youtube", "icloud", "notion",
    "gym", "amazon prime", "prime video", "adobe", "dropbox",
}


class SpendingIntelligenceAgent:
    key = "spending"
    name = "Spending Intelligence Agent"
    description = "Explains where money goes and predicts the month-end position."

    def _month_windows(self, today: dt.date) -> tuple[dt.date, dt.date, dt.date]:
        start = today.replace(day=1)
        next_start = dt.date(today.year + (today.month == 12), (today.month % 12) + 1, 1)
        prev_start = (start - dt.timedelta(days=1)).replace(day=1)
        return prev_start, start, next_start

    def run(self, context: Mapping[str, Any]) -> dict:
        transactions = list(context.get("transactions", []))
        today: dt.date = context.get("today") or dt.date.today()
        income = int(context.get("monthly_income_cents", 0))

        prev_start, month_start, next_start = self._month_windows(today)
        this_month = transactions_in_range(transactions, month_start, next_start)
        last_month = transactions_in_range(transactions, prev_start, month_start)

        breakdown = finance.category_breakdown(this_month)
        previous = {
            row["category"]: row["total_cents"]
            for row in finance.category_breakdown(last_month)
        }
        forecast = finance.forecast_month_end(
            sum(int(t.get("amount_cents", 0)) for t in this_month), today
        )
        insights: list[dict] = []

        if breakdown:
            top = breakdown[0]
            delta = top["total_cents"] - previous.get(top["category"], 0)
            direction = "up" if delta > 0 else "down"
            insights.append(
                {
                    "id": "top-category",
                    "agent": self.key,
                    "severity": "info" if delta <= 0 else "warn",
                    "title": f"{top['category']} is your biggest spend",
                    "body": (
                        f"{money(top['total_cents'])} across {top['count']} transactions "
                        f"({round(top['share'] * 100)}% of the month). "
                        f"That is {money(abs(delta))} {direction} versus last month."
                    ),
                    "metric_cents": top["total_cents"],
                }
            )

        if len(breakdown) >= 2:
            second = breakdown[1]
            share = round((breakdown[0]["share"] + second["share"]) * 100)
            insights.append(
                {
                    "id": "concentration",
                    "agent": self.key,
                    "severity": "info",
                    "title": "Two categories drive most of your spending",
                    "body": (
                        f"{breakdown[0]['category']} and {second['category']} account for "
                        f"{share}% of this month's outflow. Trimming either moves the needle fastest."
                    ),
                    "metric_cents": breakdown[0]["total_cents"] + second["total_cents"],
                }
            )

        subscriptions = self._subscriptions(transactions, today)
        if subscriptions:
            monthly = sum(item["monthly_cents"] for item in subscriptions)
            insights.append(
                {
                    "id": "subscriptions",
                    "agent": self.key,
                    "severity": "warn" if monthly > income * 0.05 else "info",
                    "title": f"{len(subscriptions)} recurring subscriptions detected",
                    "body": (
                        f"Together they cost about {money(monthly)} a month "
                        f"({money(monthly * 12)} a year). Cancel one and redirect it to a goal."
                    ),
                    "metric_cents": monthly,
                    "merchants": [item["merchant"] for item in subscriptions],
                }
            )

        if forecast["projected_spend_cents"] > 0:
            insights.append(
                {
                    "id": "forecast",
                    "agent": self.key,
                    "severity": (
                        "warn"
                        if income and forecast["projected_spend_cents"] > income * 0.8
                        else "info"
                    ),
                    "title": "Month-end projection",
                    "body": (
                        f"At {money(forecast['daily_average_cents'])} a day you are on track to "
                        f"spend {money(forecast['projected_spend_cents'])} this month with "
                        f"{forecast['days_remaining']} days left."
                    ),
                    "metric_cents": forecast["projected_spend_cents"],
                }
            )

        duplicates = finance.detect_duplicates(transactions)
        if duplicates:
            duplicate = duplicates[0]
            insights.append(
                {
                    "id": "duplicate",
                    "agent": self.key,
                    "severity": "alert",
                    "title": "Possible duplicate charge",
                    "body": (
                        f"{duplicate['merchant']} charged {money(duplicate['amount_cents'])} twice "
                        "within 24 hours. Worth a quick check before it settles."
                    ),
                    "metric_cents": duplicate["amount_cents"],
                }
            )

        impulse = finance.detect_impulse_spends(transactions)
        if impulse:
            total = sum(item["amount_cents"] for item in impulse)
            insights.append(
                {
                    "id": "late-night",
                    "agent": self.key,
                    "severity": "info",
                    "title": "Late-night small spends add up",
                    "body": (
                        f"{len(impulse)} after-9pm purchases under $15 total {money(total)}. "
                        "A 24-hour pause rule could turn that into savings."
                    ),
                    "metric_cents": total,
                }
            )

        return base_result(
            self,
            insights[0]["title"] if insights else "No spending activity recorded yet",
            insights=insights,
            categories=breakdown,
            previous_categories=[
                {"category": k, "total_cents": v} for k, v in previous.items()
            ],
            top_merchants=finance.top_merchants(this_month, limit=5),
            weekly=finance.weekly_spend(transactions, weeks=8, today=today),
            daily=finance.daily_series(transactions, days=30, today=today),
            month_spend_cents=sum(int(t.get("amount_cents", 0)) for t in this_month),
            last_month_spend_cents=sum(int(t.get("amount_cents", 0)) for t in last_month),
            forecast=forecast,
        )

    def _subscriptions(self, transactions, today: dt.date) -> list[dict]:
        """Merchants that look like recurring monthly charges."""
        seen: dict[str, list[dt.datetime]] = defaultdict(list)
        from .base import as_datetime

        for txn in transactions:
            merchant = str(txn.get("merchant", "")).lower()
            occurred = as_datetime(txn.get("occurred_at"))
            if not occurred:
                continue
            if any(name in merchant for name in SUBSCRIPTION_MERCHANTS) or "subscription" in merchant:
                seen[str(txn.get("merchant"))].append(occurred)
        results = []
        for merchant, dates in seen.items():
            dates.sort()
            latest = dates[-1]
            if (today - latest.date()).days <= 45:
                results.append(
                    {
                        "merchant": merchant,
                        "monthly_cents": 1499 if "spotify" in merchant.lower() else 1799,
                        "last_charged": latest.date().isoformat(),
                    }
                )
        return results
