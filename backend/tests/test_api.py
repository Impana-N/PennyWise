"""End-to-end API workflow tests: transactions, savings, goals, reports."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from backend.app.db import SessionLocal
from backend.app.models import Transaction


def test_health_and_public_config(client):
    health = client.get("/api/health").json()
    assert health["status"] == "ok"
    assert health["database"] == "sqlite"

    config = client.get("/api/config").json()
    assert config["tagline"] == "Small spends. Smarter savings."
    assert config["virtual_ledger"] is True


def test_seeded_dashboard_has_demo_data(client):
    snapshot = client.get("/api/dashboard").json()
    assert snapshot["user"]["name"]
    assert snapshot["summary"]["transactions_count"] > 50
    assert len(snapshot["goals"]) >= 3
    assert len(snapshot["pockets"]) >= 3
    assert snapshot["summary"]["saved_total_cents"] > 0
    assert snapshot["ledger"]
    assert snapshot["transactions"][0]["merchant"]


def test_new_transaction_applies_round_up_and_updates_dashboard_immediately(client):
    before = client.get("/api/dashboard").json()["summary"]

    response = client.post(
        "/api/transactions",
        json={"merchant": "Blue Bottle Coffee", "amount": 4.35},
    )
    assert response.status_code == 201
    body = response.json()

    txn = body["transaction"]
    assert txn["amount_cents"] == 435
    assert txn["round_up_cents"] == 65
    assert txn["category"] == "Dining"
    assert txn["round_up_applied"] is True
    assert sum(a["amount_cents"] for a in body["round_up"]["allocations"]) == 65

    after = body["dashboard"]["summary"]
    assert after["saved_total_cents"] == before["saved_total_cents"] + 65
    assert after["transactions_count"] == before["transactions_count"] + 1

    # The same state is visible on a fresh request (no client-side state).
    fresh = client.get("/api/dashboard").json()["summary"]
    assert fresh["saved_total_cents"] == after["saved_total_cents"]


def test_transaction_is_persisted_in_sqlite(client):
    created = client.post(
        "/api/transactions", json={"merchant": "Persist Check Ltd", "amount": 12.4}
    ).json()["transaction"]

    with SessionLocal() as session:
        row = session.scalars(
            select(Transaction).where(Transaction.id == created["id"])
        ).first()
        assert row is not None
        assert row.merchant == "Persist Check Ltd"
        assert row.amount_cents == 1240


def test_round_ups_can_be_switched_off(client):
    client.patch("/api/session", json={"round_ups_enabled": False})
    try:
        body = client.post(
            "/api/transactions", json={"merchant": "Corner Store", "amount": 3.5}
        ).json()
        assert body["round_up"]["amount_cents"] == 0
        assert body["transaction"]["round_up_applied"] is False
    finally:
        client.patch("/api/session", json={"round_ups_enabled": True})


def test_invalid_transactions_are_rejected(client):
    assert client.post("/api/transactions", json={"merchant": "X", "amount": 0}).status_code == 422
    # A blank merchant fails server-side validation with a clear 400.
    assert client.post("/api/transactions", json={"merchant": "   ", "amount": 5}).status_code == 400


def test_goal_contribution_updates_goal_and_pocket(client):
    goal = client.get("/api/goals").json()["items"][0]
    before_saved = goal["saved_cents"]

    response = client.post(
        f"/api/goals/{goal['id']}/contribute",
        json={"amount": 25, "description": "Test top-up"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["accepted"] is True
    assert body["goal"]["saved_cents"] == before_saved + 2500
    assert body["record"]["kind"] == "goal_contribution"
    assert body["dashboard"]["summary"]["saved_total_cents"] > 0


def test_affordability_blocks_an_oversized_contribution(client):
    goal = client.get("/api/goals").json()["items"][0]
    response = client.post(
        f"/api/goals/{goal['id']}/contribute", json={"amount": 9000}
    )
    assert response.status_code == 409
    assert "detail" in response.json()


def test_create_goal_with_pocket(client):
    response = client.post(
        "/api/goals",
        json={
            "name": "Bike Fund",
            "target": 1200,
            "emoji": "🚲",
            "priority": 2,
            "create_pocket": True,
        },
    )
    assert response.status_code == 201
    body = response.json()
    goal = body["goal"]
    assert goal["target_cents"] == 120_000
    assert goal["progress_pct"] == 0.0
    assert goal["pocket_id"] is not None
    assert any(p["id"] == goal["pocket_id"] for p in body["dashboard"]["pockets"])
    assert any(g["name"] == "Bike Fund" for g in client.get("/api/goals").json()["items"])


def test_pocket_deposit_and_withdrawal_keep_the_ledger_balanced(client):
    pocket = client.post(
        "/api/pockets", json={"name": "Test Pocket", "emoji": "🧪", "color": "#22d3ee"}
    ).json()["pocket"]

    deposited = client.post(
        f"/api/pockets/{pocket['id']}/deposit", json={"amount": 40}
    )
    assert deposited.status_code == 200
    assert deposited.json()["pocket"]["balance_cents"] == 4000

    too_much = client.post(
        f"/api/pockets/{pocket['id']}/withdraw",
        json={"amount": 1000, "pocket_id": pocket["id"]},
    )
    assert too_much.status_code == 409

    withdrawn = client.post(
        f"/api/pockets/{pocket['id']}/withdraw",
        json={"amount": 15, "pocket_id": pocket["id"]},
    )
    assert withdrawn.status_code == 200
    assert withdrawn.json()["dashboard"]["pockets"]
    pockets = {p["id"]: p for p in client.get("/api/pockets").json()["items"]}
    assert pockets[pocket["id"]]["balance_cents"] == 2500


def test_ledger_lists_savings_records(client):
    ledger = client.get("/api/ledger?limit=20").json()
    assert ledger["items"]
    assert ledger["credited_cents"] > 0
    kinds = {item["kind"] for item in ledger["items"]}
    assert kinds & {"roundup", "manual", "goal_contribution"}


def test_monthly_report_matches_transactions(client):
    report = client.get("/api/reports").json()
    assert report["month"]
    assert report["totals"]["spent_cents"] > 0
    assert report["totals"]["transactions"] > 0
    assert report["categories"]
    assert sum(c["total_cents"] for c in report["categories"]) == report["totals"]["spent_cents"]
    assert report["budget"]["categories"]
    assert report["behaviour"]["score"] >= 0

    months = client.get("/api/reports/months").json()["months"]
    assert report["month"] in months

    assert client.get("/api/reports?month=not-a-month").status_code == 400


def test_transaction_filters_and_search(client):
    all_items = client.get("/api/transactions?limit=200").json()
    assert all_items["count"] > 0
    dining = client.get("/api/transactions?category=Dining").json()
    assert all(item["category"] == "Dining" for item in dining["items"])
    searched = client.get("/api/transactions?search=coffee").json()
    assert all("coffee" in item["merchant"].lower() for item in searched["items"])


def test_simulated_demo_transactions_create_round_ups(client):
    response = client.post("/api/transactions/simulate", json={"count": 3})
    assert response.status_code == 201
    body = response.json()
    assert len(body["created"]) == 3
    assert body["dashboard"]["summary"]["transactions_count"] >= 3


def test_insights_endpoint_aggregates_agents(client):
    insights = client.get("/api/insights").json()
    assert insights["insights"]
    assert insights["behaviour"]["recommendations"]
    assert insights["budget"]["categories"]
    assert insights["ai"]["headline"]


def test_unknown_goal_returns_404(client):
    assert client.post("/api/goals/999999/contribute", json={"amount": 5}).status_code == 404
