"""Backend-only AI narrative layer.

The API key never reaches the browser: the frontend calls Pennywise endpoints and
the server decides whether an LLM is available. When no key is configured (or the
provider fails) a deterministic, rule-based brief is returned and clearly
labelled with ``engine: "rules"`` — never presented as model output.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Mapping

import httpx

from .config import settings

logger = logging.getLogger("pennywise.ai")

SYSTEM_PROMPT = (
    "You are Pennywise, a calm and precise micro-savings coach. You are given a "
    "JSON snapshot of one user's virtual savings ledger, goals, spending and agent "
    "outputs. Write practical, specific guidance using only the numbers provided. "
    "Never invent bank connections, transfers or transactions. Money values are in "
    "cents; convert them to a currency amount with two decimals in your prose. "
    "Reply with strict JSON: {\"headline\": string (max 70 chars), "
    "\"brief\": string (2-3 short sentences), "
    "\"actions\": [{\"title\": string, \"detail\": string}] (2-3 items)}."
)


def rules_brief(snapshot: Mapping[str, Any]) -> dict:
    """Deterministic fallback brief derived from the agents' own findings."""
    insights = snapshot.get("insights") or []
    recommendation = (snapshot.get("savings_goal") or {}).get("recommendation") or {}
    behaviour = snapshot.get("behaviour") or {}
    budget = snapshot.get("budget") or {}

    headline = (
        insights[0]["title"]
        if insights
        else "Your savings plan is ready for the next round-up"
    )
    parts = []
    if behaviour.get("score") is not None:
        parts.append(
            f"Your habit score is {behaviour.get('score')}/100 ({behaviour.get('label', 'building')}) "
            f"with {behaviour.get('streak_weeks', 0)} week(s) of consistent saving."
        )
    if budget.get("total_budget_cents"):
        parts.append(
            f"Budget pace is {budget.get('pace', 'on plan')} — "
            f"{(budget.get('total_spent_cents') or 0) / 100:.2f} of "
            f"{(budget.get('total_budget_cents') or 0) / 100:.2f} used."
        )
    if recommendation.get("goal_name"):
        parts.append(
            f"Next best move: put {recommendation.get('suggested_cents', 0) / 100:.2f} "
            f"toward {recommendation['goal_name']}."
        )

    actions = [
        {"title": insight["title"], "detail": insight["body"]}
        for insight in insights[:3]
    ]
    if not actions and recommendation:
        actions = [
            {
                "title": f"Fund {recommendation.get('goal_name', 'your goal')}",
                "detail": recommendation.get("reason", ""),
            }
        ]

    return {
        "engine": "rules",
        "headline": headline,
        "brief": " ".join(parts) or "Add a transaction to generate personalised coaching.",
        "actions": actions,
        "model": None,
        "error": None,
    }


def _extract_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


async def generate_brief(snapshot: Mapping[str, Any]) -> dict:
    """Ask the configured LLM for a coaching brief, falling back to rules."""
    if not settings.ai_enabled:
        return rules_brief(snapshot)

    payload = {
        "model": settings.ai_model,
        "temperature": 0.4,
        "max_tokens": 600,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(_prompt_payload(snapshot), default=str)[:12000],
            },
        ],
    }
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ai_base_url.rstrip('/')}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
        text = data["choices"][0]["message"]["content"]
        parsed = _extract_json(text)
        if not parsed:
            raise ValueError("model returned no parsable JSON")
        actions = parsed.get("actions") or []
        return {
            "engine": "llm",
            "headline": str(parsed.get("headline", ""))[:140] or "Your weekly coaching brief",
            "brief": str(parsed.get("brief", ""))[:1200],
            "actions": [
                {
                    "title": str(item.get("title", ""))[:120],
                    "detail": str(item.get("detail", ""))[:600],
                }
                for item in actions
                if isinstance(item, dict)
            ][:3],
            "model": settings.ai_model,
            "error": None,
        }
    except Exception as exc:  # pragma: no cover - depends on external provider
        logger.warning("AI brief failed, using rules fallback: %s", exc)
        fallback = rules_brief(snapshot)
        fallback["error"] = "AI provider unavailable; showing rule-based coaching."
        return fallback


def _prompt_payload(snapshot: Mapping[str, Any]) -> dict:
    """Trim the dashboard snapshot to what the model actually needs."""
    return {
        "summary": snapshot.get("summary"),
        "round_up": snapshot.get("round_up"),
        "spending": {
            "categories": (snapshot.get("spending") or {}).get("categories"),
            "forecast": (snapshot.get("spending") or {}).get("forecast"),
            "insights": [
                {"title": i.get("title"), "body": i.get("body")}
                for i in (snapshot.get("insights") or [])[:5]
            ],
        },
        "goals": [
            {
                "name": g.get("name"),
                "target_cents": g.get("target_cents"),
                "saved_cents": g.get("saved_cents"),
                "progress_pct": g.get("progress_pct"),
                "required_monthly_cents": g.get("required_monthly_cents"),
                "status": g.get("status"),
            }
            for g in (snapshot.get("goals") or [])
        ],
        "behaviour": {
            "score": (snapshot.get("behaviour") or {}).get("score"),
            "savings_rate": (snapshot.get("behaviour") or {}).get("savings_rate"),
            "habits": (snapshot.get("behaviour") or {}).get("habits"),
        },
        "budget": {
            "pace": (snapshot.get("budget") or {}).get("pace"),
            "total_budget_cents": (snapshot.get("budget") or {}).get("total_budget_cents"),
            "total_spent_cents": (snapshot.get("budget") or {}).get("total_spent_cents"),
            "alerts": (snapshot.get("budget") or {}).get("alerts"),
        },
    }
