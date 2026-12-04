"""Central orchestrator.

The orchestrator is the only place that mutates savings state. It:

1. builds a shared context from the database,
2. runs the five specialist agents over that context,
3. applies round-ups and manual contributions to the virtual ledger,
4. enforces affordability rules,
5. returns a complete dashboard snapshot so the UI can update instantly.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from typing import Any, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import finance, llm
from .agents import AGENT_CLASSES
from .config import settings
from .models import AgentRun, Goal, Pocket, SavingsRecord, Transaction, User
from .serializers import (
    agent_run_payload,
    goal_payload,
    iso,
    pocket_payload,
    savings_payload,
    transaction_payload,
    user_payload,
)

logger = logging.getLogger("pennywise.orchestrator")

SEVERITY_ORDER = {"alert": 0, "warn": 1, "info": 2}


def _naive_utc(value: dt.datetime | None) -> dt.datetime:
    if value is None:
        return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    if value.tzinfo is not None:
        return value.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return value


class Orchestrator:
    """Coordinates agents and owns every savings-ledger mutation."""

    def __init__(self) -> None:
        self.agents = {cls.key: cls() for cls in AGENT_CLASSES}

    # ------------------------------------------------------------------
    # Context
    # ------------------------------------------------------------------
    def build_context(self, db: Session, user: User, today: dt.date | None = None) -> dict:
        today = today or dt.date.today()
        transactions = db.scalars(
            select(Transaction)
            .where(Transaction.user_id == user.id)
            .order_by(Transaction.occurred_at.desc())
        ).all()
        records = db.scalars(
            select(SavingsRecord)
            .where(SavingsRecord.user_id == user.id)
            .order_by(SavingsRecord.created_at.desc())
        ).all()
        goals = db.scalars(
            select(Goal).where(Goal.user_id == user.id).order_by(Goal.priority, Goal.id)
        ).all()
        pockets = db.scalars(
            select(Pocket).where(Pocket.user_id == user.id).order_by(Pocket.id)
        ).all()

        txn_dicts = [transaction_payload(t) for t in transactions]
        record_dicts = [savings_payload(r) for r in records]
        goal_dicts = [goal_payload(g, today) for g in goals]

        month_start = today.replace(day=1)
        next_month = dt.date(today.year + (today.month == 12), (today.month % 12) + 1, 1)
        spent_month = sum(
            t["amount_cents"]
            for t in txn_dicts
            if t["occurred_at"] and month_start <= _parse_day(t["occurred_at"]) < next_month
        )
        saved_month = sum(
            r["amount_cents"]
            for r in record_dicts
            if r["amount_cents"] > 0
            and r["created_at"]
            and _parse_day(r["created_at"]) >= month_start
        )
        roundups_month = sum(
            r["amount_cents"]
            for r in record_dicts
            if r["kind"] == "roundup"
            and r["created_at"]
            and month_start <= _parse_day(r["created_at"]) < next_month
        )

        affordability = finance.assess_affordability(
            monthly_income_cents=user.monthly_income_cents,
            spent_this_month_cents=spent_month,
            committed_savings_cents=saved_month,
            requested_cents=0,
        )

        return {
            "user": user,
            "user_id": user.id,
            "today": today,
            "monthly_income_cents": user.monthly_income_cents,
            "round_up_nearest_cents": settings.round_up_nearest_cents,
            "transactions": txn_dicts,
            "savings_records": record_dicts,
            "goals": goal_dicts,
            "pockets": [pocket_payload(p) for p in pockets],
            "spent_this_month_cents": spent_month,
            "saved_this_month_cents": saved_month,
            "round_ups_this_month_cents": roundups_month,
            "available_to_save_cents": max(affordability["headroom_cents"], 0),
            "affordability": affordability,
        }

    # ------------------------------------------------------------------
    # Agents
    # ------------------------------------------------------------------
    def run_agents(self, context: Mapping[str, Any]) -> dict:
        results: dict[str, dict] = {}
        for key, agent in self.agents.items():
            try:
                results[key] = agent.run(context)
            except Exception as exc:  # pragma: no cover - defensive isolation
                logger.exception("Agent %s failed", key)
                results[key] = {
                    "agent": key,
                    "name": agent.name,
                    "description": agent.description,
                    "headline": "Agent unavailable",
                    "engine": "rules",
                    "error": str(exc),
                }
        return results

    def agent_registry(self) -> list[dict]:
        return [
            {"key": agent.key, "name": agent.name, "description": agent.description}
            for agent in self.agents.values()
        ]

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------
    def snapshot(
        self,
        db: Session,
        user: User,
        today: dt.date | None = None,
        ai_brief: dict | None = None,
    ) -> dict:
        context = self.build_context(db, user, today)
        results = self.run_agents(context)

        summary = self._summary(db, user, context)
        spending = results.get("spending", {})
        insights = sorted(
            spending.get("insights", []),
            key=lambda item: SEVERITY_ORDER.get(item.get("severity", "info"), 3),
        )

        if ai_brief is None:
            ai_brief = self._latest_ai_brief(db, user) or llm.rules_brief(
                {"insights": insights, **results}
            )

        pockets = context["pockets"]
        goals = results.get("savings_goal", {}).get("goals", [])
        recent_transactions = context["transactions"][:8]
        ledger = context["savings_records"][:8]

        return {
            "user": user_payload(user),
            "summary": summary,
            "round_up": {
                "enabled": user.round_ups_enabled and settings.round_up_enabled,
                "nearest_cents": settings.round_up_nearest_cents,
                "max_cents": settings.max_round_up_cents,
                "this_month_cents": context["round_ups_this_month_cents"],
                "lifetime_cents": sum(
                    r["amount_cents"] for r in context["savings_records"] if r["kind"] == "roundup"
                ),
                "saved_this_month_cents": context["saved_this_month_cents"],
            },
            "affordability": context["affordability"],
            "agents": [
                {
                    "key": key,
                    "name": result.get("name", key),
                    "description": result.get("description", ""),
                    "headline": result.get("headline", ""),
                    "engine": result.get("engine", "rules"),
                    "status": "error" if result.get("error") else "ok",
                }
                for key, result in results.items()
            ],
            "transaction_agent": results.get("transaction", {}),
            "spending": spending,
            "savings_goal": results.get("savings_goal", {}),
            "behaviour": results.get("behaviour", {}),
            "budget": results.get("budget", {}),
            "goals": goals,
            "pockets": pockets,
            "transactions": recent_transactions,
            "ledger": ledger,
            "insights": insights,
            "ai": ai_brief,
            "generated_at": iso(dt.datetime.now(dt.timezone.utc)),
        }

    def _summary(self, db: Session, user: User, context: Mapping[str, Any]) -> dict:
        saved_total = sum(p["balance_cents"] for p in context["pockets"])
        goals = context["goals"]
        saved_month = context["saved_this_month_cents"]
        return {
            "balance_cents": user.balance_cents,
            "saved_total_cents": saved_total,
            "net_worth_cents": user.balance_cents + saved_total,
            "income_cents": user.monthly_income_cents,
            "spent_this_month_cents": context["spent_this_month_cents"],
            "saved_this_month_cents": saved_month,
            "roundups_this_month_cents": context["round_ups_this_month_cents"],
            "savings_rate": finance.savings_rate(user.monthly_income_cents, saved_month),
            "goals_active": len([g for g in goals if g["status"] == "active"]),
            "goals_completed": len([g for g in goals if g["status"] == "completed"]),
            "pockets_count": len(context["pockets"]),
            "transactions_count": len(context["transactions"]),
            "disposable_cents": context["affordability"]["disposable_cents"],
            "headroom_cents": context["affordability"]["headroom_cents"],
        }

    def _latest_ai_brief(self, db: Session, user: User) -> dict | None:
        run = db.scalars(
            select(AgentRun)
            .where(AgentRun.user_id == user.id, AgentRun.agent == "ai_brief")
            .order_by(AgentRun.created_at.desc())
            .limit(1)
        ).first()
        if not run:
            return None
        payload = run.payload()
        if isinstance(payload, dict) and payload.get("brief"):
            payload.setdefault("engine", run.engine)
            payload.setdefault("model", None)
            payload.setdefault("error", None)
            payload.setdefault("headline", run.headline)
            payload.setdefault("actions", [])
            return payload
        return None

    # ------------------------------------------------------------------
    # Ledger mutations
    # ------------------------------------------------------------------
    def process_transaction(
        self,
        db: Session,
        user: User,
        *,
        merchant: str,
        amount_cents: int,
        description: str = "",
        category: str | None = None,
        occurred_at: dt.datetime | None = None,
        source: str = "manual",
    ) -> dict:
        """Record a spend, apply its round-up and return a fresh snapshot."""
        if amount_cents <= 0:
            raise ValueError("Transaction amount must be greater than zero")
        merchant = merchant.strip()
        if not merchant:
            raise ValueError("Merchant is required")

        transaction_agent = self.agents["transaction"]
        resolved_category = category or transaction_agent.categorise(merchant, description)
        round_up_cents = (
            transaction_agent.round_up_for(amount_cents, settings.round_up_nearest_cents)
            if user.round_ups_enabled and settings.round_up_enabled
            else 0
        )
        round_up_cents = min(round_up_cents, settings.max_round_up_cents)

        occurred = _naive_utc(occurred_at)
        txn = Transaction(
            user_id=user.id,
            merchant=merchant,
            description=description,
            category=resolved_category,
            amount_cents=amount_cents,
            round_up_cents=round_up_cents,
            round_up_applied=False,
            source=source,
            occurred_at=occurred,
        )
        db.add(txn)
        user.balance_cents -= amount_cents
        db.flush()

        allocations: list[dict] = []
        if round_up_cents > 0:
            allocations = self._apply_round_up(db, user, round_up_cents, txn.id, occurred)
            txn.round_up_applied = True

        db.commit()

        context = self.build_context(db, user)
        affordability = finance.assess_affordability(
            monthly_income_cents=user.monthly_income_cents,
            spent_this_month_cents=context["spent_this_month_cents"],
            committed_savings_cents=context["saved_this_month_cents"],
            requested_cents=round_up_cents,
        )

        return {
            "transaction": transaction_payload(txn),
            "round_up": {
                "amount_cents": round_up_cents,
                "nearest_cents": settings.round_up_nearest_cents,
                "allocations": allocations,
            },
            "affordability": affordability,
            "dashboard": self.snapshot(db, user),
        }

    def _apply_round_up(
        self,
        db: Session,
        user: User,
        amount_cents: int,
        transaction_id: int | None,
        occurred_at: dt.datetime,
    ) -> list[dict]:
        goals = db.scalars(
            select(Goal).where(Goal.user_id == user.id, Goal.status == "active")
        ).all()
        goal_dicts = [goal_payload(g) for g in goals]
        allocations = self.agents["savings_goal"].allocate(amount_cents, goal_dicts)

        applied: list[dict] = []
        if allocations:
            for allocation in allocations:
                goal = next((g for g in goals if g.id == allocation["goal_id"]), None)
                if not goal:
                    continue
                pocket_id = goal.pocket_id or self._primary_pocket(db, user).id
                self._credit(
                    db,
                    user,
                    amount_cents=allocation["amount_cents"],
                    pocket_id=pocket_id,
                    goal_id=goal.id,
                    kind="roundup",
                    description=f"Round-up from transaction #{transaction_id}",
                    transaction_id=transaction_id,
                    occurred_at=occurred_at,
                )
                applied.append(
                    {
                        "goal_id": goal.id,
                        "goal_name": goal.name,
                        "pocket_id": pocket_id,
                        "amount_cents": allocation["amount_cents"],
                    }
                )
            return applied

        pocket = self._primary_pocket(db, user)
        self._credit(
            db,
            user,
            amount_cents=amount_cents,
            pocket_id=pocket.id,
            goal_id=None,
            kind="roundup",
            description=f"Round-up from transaction #{transaction_id}",
            transaction_id=transaction_id,
            occurred_at=occurred_at,
        )
        return [
            {
                "goal_id": None,
                "goal_name": "Round-Up Vault",
                "pocket_id": pocket.id,
                "amount_cents": amount_cents,
            }
        ]

    def _primary_pocket(self, db: Session, user: User) -> Pocket:
        pocket = db.scalars(
            select(Pocket)
            .where(Pocket.user_id == user.id)
            .order_by(Pocket.is_primary.desc(), Pocket.id)
            .limit(1)
        ).first()
        if pocket:
            return pocket
        pocket = Pocket(
            user_id=user.id,
            name="Round-Up Vault",
            emoji="🪙",
            color="#7c5cff",
            is_primary=True,
        )
        db.add(pocket)
        db.flush()
        return pocket

    def _credit(
        self,
        db: Session,
        user: User,
        *,
        amount_cents: int,
        pocket_id: int | None,
        goal_id: int | None,
        kind: str,
        description: str,
        transaction_id: int | None = None,
        occurred_at: dt.datetime | None = None,
    ) -> SavingsRecord:
        """Apply a signed savings movement to pocket, goal and ledger."""
        pocket = db.get(Pocket, pocket_id) if pocket_id else None
        if pocket and pocket.user_id == user.id:
            pocket.balance_cents += amount_cents
        else:
            pocket = None

        goal = db.get(Goal, goal_id) if goal_id else None
        if goal and goal.user_id == user.id:
            goal.saved_cents = max(goal.saved_cents + amount_cents, 0)
            if goal.saved_cents >= goal.target_cents and goal.status == "active":
                goal.status = "completed"
            elif goal.saved_cents < goal.target_cents and goal.status == "completed":
                goal.status = "active"
        else:
            goal = None

        record = SavingsRecord(
            user_id=user.id,
            pocket_id=pocket.id if pocket else None,
            goal_id=goal.id if goal else None,
            transaction_id=transaction_id,
            amount_cents=amount_cents,
            kind=kind,
            description=description,
            created_at=_naive_utc(occurred_at),
        )
        db.add(record)
        db.flush()
        return record

    def record_saving(
        self,
        db: Session,
        user: User,
        *,
        amount_cents: int,
        pocket_id: int | None = None,
        goal_id: int | None = None,
        kind: str = "manual",
        description: str = "",
        force: bool = False,
    ) -> dict:
        """Move money into a pocket/goal after an affordability check."""
        if amount_cents <= 0:
            raise ValueError("Contribution must be greater than zero")

        pocket = db.get(Pocket, pocket_id) if pocket_id else None
        if pocket_id and (not pocket or pocket.user_id != user.id):
            raise ValueError("Pocket not found")
        goal = db.get(Goal, goal_id) if goal_id else None
        if goal_id and (not goal or goal.user_id != user.id):
            raise ValueError("Goal not found")
        if goal and not pocket:
            pocket = goal.pocket or self._primary_pocket(db, user)

        context = self.build_context(db, user)
        assessment = finance.assess_affordability(
            monthly_income_cents=user.monthly_income_cents,
            spent_this_month_cents=context["spent_this_month_cents"],
            committed_savings_cents=context["saved_this_month_cents"],
            requested_cents=amount_cents,
        )
        if not assessment["safe"] and not force:
            return {
                "accepted": False,
                "reason": assessment["message"],
                "affordability": assessment,
                "dashboard": self.snapshot(db, user),
            }

        record = self._credit(
            db,
            user,
            amount_cents=amount_cents,
            pocket_id=pocket.id if pocket else None,
            goal_id=goal.id if goal else None,
            kind=kind,
            description=description or f"Manual contribution of {finance.to_dollars(amount_cents):.2f}",
        )
        db.commit()
        db.refresh(record)

        return {
            "accepted": True,
            "record": savings_payload(record),
            "goal": goal_payload(goal) if goal else None,
            "pocket": pocket_payload(pocket) if pocket else None,
            "affordability": assessment,
            "dashboard": self.snapshot(db, user),
        }

    def withdraw(
        self,
        db: Session,
        user: User,
        *,
        amount_cents: int,
        pocket_id: int,
        goal_id: int | None = None,
        description: str = "",
    ) -> dict:
        """Withdraw from a pocket (virtual ledger only, never a real transfer)."""
        if amount_cents <= 0:
            raise ValueError("Withdrawal must be greater than zero")
        pocket = db.get(Pocket, pocket_id)
        if not pocket or pocket.user_id != user.id:
            raise ValueError("Pocket not found")
        if pocket.balance_cents < amount_cents:
            return {"accepted": False, "reason": "Not enough saved in this pocket yet."}
        if goal_id:
            goal = db.get(Goal, goal_id)
            if not goal or goal.user_id != user.id:
                raise ValueError("Goal not found")
            if goal.saved_cents < amount_cents:
                return {"accepted": False, "reason": "Not enough saved toward this goal yet."}

        record = self._credit(
            db,
            user,
            amount_cents=-amount_cents,
            pocket_id=pocket.id,
            goal_id=goal_id,
            kind="withdrawal",
            description=description or f"Withdrawal of {finance.to_dollars(amount_cents):.2f}",
        )
        user.balance_cents += amount_cents
        db.commit()
        db.refresh(record)
        return {
            "accepted": True,
            "record": savings_payload(record),
            "dashboard": self.snapshot(db, user),
        }

    # ------------------------------------------------------------------
    # AI
    # ------------------------------------------------------------------
    async def refresh_ai_brief(self, db: Session, user: User) -> dict:
        snapshot = self.snapshot(db, user)
        brief = await llm.generate_brief(snapshot)
        run = AgentRun(
            user_id=user.id,
            agent="ai_brief",
            headline=brief.get("headline", "")[:290],
            engine=brief.get("engine", "rules"),
            payload_json=json.dumps(brief),
        )
        db.add(run)
        db.commit()
        snapshot["ai"] = brief
        return {"ai": brief, "dashboard": snapshot}

    def run_single_agent(self, db: Session, user: User, key: str) -> dict:
        agent = self.agents.get(key)
        if not agent:
            raise KeyError(key)
        context = self.build_context(db, user)
        result = agent.run(context)
        run = AgentRun(
            user_id=user.id,
            agent=key,
            headline=result.get("headline", "")[:290],
            engine=result.get("engine", "rules"),
            payload_json=json.dumps(result, default=str),
        )
        db.add(run)
        db.commit()
        return result

    def agent_runs(self, db: Session, user: User, limit: int = 12) -> list[dict]:
        runs = db.scalars(
            select(AgentRun)
            .where(AgentRun.user_id == user.id)
            .order_by(AgentRun.created_at.desc())
            .limit(limit)
        ).all()
        return [agent_run_payload(r) for r in runs]


def _parse_day(value: str) -> dt.date:
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "")).date()
    except ValueError:
        return dt.date.min


orchestrator = Orchestrator()
