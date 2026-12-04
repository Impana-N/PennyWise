"""Unit tests for the deterministic finance engine."""

from __future__ import annotations

import datetime as dt

import pytest

from backend.app import finance


def test_to_cents_rounds_half_up_on_typical_amounts():
    assert finance.to_cents(4.35) == 435
    assert finance.to_cents("19.99") == 1999
    assert finance.to_cents(10) == 1000
    assert finance.to_cents(0.1) == 10


def test_round_up_to_next_whole_unit():
    assert finance.round_up(340) == 60
    assert finance.round_up(435) == 65
    assert finance.round_up(1999) == 1
    assert finance.round_up(1200) == 0  # already a whole unit
    assert finance.round_up(0) == 0
    assert finance.round_up(-250) == 0


def test_round_up_supports_other_increments_and_caps():
    assert finance.round_up(340, nearest=500) == 160
    assert finance.round_up(340, nearest=1) == 0
    assert finance.total_round_up([435, 1999, 500]) == 66


def test_categorisation_is_keyword_driven():
    assert finance.categorize("Blue Bottle Coffee") == "Dining"
    assert finance.categorize("Uber Trip") == "Transport"
    assert finance.categorize("Whole Foods Market") == "Groceries"
    assert finance.categorize("Netflix.com") == "Entertainment"
    assert finance.categorize("Boots Pharmacy") == "Health"
    assert finance.categorize("Zzz Unknown Merchant 42") == "Other"


def test_allocate_savings_splits_exactly_and_prioritises():
    today = dt.date(2025, 1, 1)
    goals = [
        {"id": 1, "name": "Emergency", "priority": 1, "target_cents": 100_000,
         "saved_cents": 0, "deadline": today + dt.timedelta(days=10), "status": "active"},
        {"id": 2, "name": "Trip", "priority": 2, "target_cents": 50_000,
         "saved_cents": 0, "deadline": None, "status": "active"},
        {"id": 3, "name": "Laptop", "priority": 3, "target_cents": 10_000,
         "saved_cents": 0, "deadline": None, "status": "active"},
    ]
    allocations = finance.allocate_savings(780, goals, today=today)
    assert sum(a["amount_cents"] for a in allocations) == 780
    by_goal = {a["goal_id"]: a["amount_cents"] for a in allocations}
    assert by_goal[1] > by_goal[2] > by_goal[3]


def test_allocate_savings_skips_completed_goals_and_respects_caps():
    today = dt.date(2025, 1, 1)
    goals = [
        {"id": 1, "name": "Done", "priority": 1, "target_cents": 1000,
         "saved_cents": 1000, "deadline": None, "status": "completed"},
        {"id": 2, "name": "Almost", "priority": 2, "target_cents": 1000,
         "saved_cents": 950, "deadline": None, "status": "active"},
    ]
    allocations = finance.allocate_savings(100, goals, today=today)
    assert allocations == [{"goal_id": 2, "goal_name": "Almost", "amount_cents": 50}]
    assert finance.allocate_savings(0, goals) == []


def test_allocate_savings_with_no_eligible_goals_is_empty():
    goals = [
        {"id": 1, "name": "Paused", "priority": 1, "target_cents": 1000,
         "saved_cents": 0, "deadline": None, "status": "paused"},
    ]
    assert finance.allocate_savings(500, goals) == []


def test_affordability_allows_small_contributions_and_blocks_large_ones():
    safe = finance.assess_affordability(
        monthly_income_cents=500_000,
        spent_this_month_cents=100_000,
        committed_savings_cents=50_000,
        requested_cents=10_000,
    )
    assert safe["safe"] is True
    assert safe["disposable_cents"] == 350_000
    assert safe["headroom_cents"] > 10_000

    blocked = finance.assess_affordability(
        monthly_income_cents=500_000,
        spent_this_month_cents=100_000,
        committed_savings_cents=50_000,
        requested_cents=400_000,
    )
    assert blocked["safe"] is False
    assert "buffer" in blocked["message"].lower() or "income" in blocked["message"].lower()


def test_savings_rate_and_goal_progress():
    assert finance.savings_rate(640_000, 64_000) == pytest.approx(0.1)
    assert finance.savings_rate(0, 500) == 0.0

    progress = finance.goal_progress(
        {"target_cents": 100_000, "saved_cents": 25_000, "deadline": None}
    )
    assert progress["progress_pct"] == 25.0
    assert progress["remaining_cents"] == 75_000


def test_month_helpers_and_analytics():
    start, end = finance.parse_month("2024-02")
    assert start == dt.date(2024, 2, 1)
    assert end == dt.date(2024, 3, 1)
    with pytest.raises(ValueError):
        finance.parse_month("2024-13")

    assert finance.month_key(dt.date(2024, 7, 9)) == "2024-07"

    breakdown = finance.category_breakdown(
        [
            {"category": "Dining", "amount_cents": 1000},
            {"category": "Dining", "amount_cents": 500},
            {"category": "Transport", "amount_cents": 1500},
        ]
    )
    assert breakdown[0]["category"] in {"Dining", "Transport"}
    assert sum(item["total_cents"] for item in breakdown) == 3000

    forecast = finance.forecast_month_end(100_000, today=dt.date(2025, 1, 10))
    assert forecast["projected_spend_cents"] >= 100_000

    assert finance.required_monthly_contribution(
        120_000, dt.date.today() + dt.timedelta(days=60)
    ) > 0
