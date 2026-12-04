"""Tests for the five specialist agents and the orchestrator coordination."""

from __future__ import annotations

import pytest

AGENT_KEYS = ["transaction", "spending", "savings_goal", "behaviour", "budget"]


def test_registry_lists_all_five_agents(client):
    payload = client.get("/api/agents").json()
    keys = [agent["key"] for agent in payload["agents"]]
    assert keys == AGENT_KEYS
    assert all(agent["description"] for agent in payload["agents"])


@pytest.mark.parametrize("key", AGENT_KEYS)
def test_each_agent_produces_a_headline(client, key):
    response = client.post(f"/api/agents/{key}/run")
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["agent"] == key
    assert result["headline"]
    assert result["engine"] in {"rules", "llm"}


def test_orchestrator_runs_every_agent_in_one_snapshot(client):
    snapshot = client.get("/api/dashboard").json()
    assert [agent["key"] for agent in snapshot["agents"]] == AGENT_KEYS
    assert all(agent["status"] == "ok" for agent in snapshot["agents"])
    # Each agent contributes a distinct section of the snapshot.
    assert snapshot["transaction_agent"]["transactions_count"] >= 1
    assert snapshot["spending"]["insights"]
    assert snapshot["savings_goal"]["goals"]
    assert 0 <= snapshot["behaviour"]["score"] <= 100
    assert snapshot["budget"]["categories"]


def test_unknown_agent_returns_404(client):
    assert client.post("/api/agents/does-not-exist/run").status_code == 404


def test_agent_runs_are_persisted(client):
    client.post("/api/agents/budget/run")
    runs = client.get("/api/agents/runs").json()["items"]
    assert any(run["agent"] == "budget" for run in runs)


def test_ai_brief_uses_rules_engine_without_a_key(client):
    response = client.post("/api/insights/refresh")
    assert response.status_code == 200
    body = response.json()
    assert body["ai"]["engine"] == "rules"
    assert body["ai"]["brief"]
    assert body["configured"] is False
