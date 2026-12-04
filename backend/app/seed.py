"""Realistic demonstration data for Pennywise.

The seed is idempotent: it only runs when the database has no user. It creates a
single demo profile with two months of plausible transactions, three goals and
four pockets, then replays every round-up through the same ledger logic used by
the live API so balances, goals and the savings ledger agree.
"""

from __future__ import annotations

import datetime as dt
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import finance
from .config import settings
from .models import Goal, Pocket, SavingsRecord, Transaction, User

# (merchant, category, min_cents, max_cents, weight)
MERCHANTS: list[tuple[str, str, int, int, int]] = [
    ("Blue Bottle Coffee", "Dining", 420, 760, 9),
    ("Starbucks", "Dining", 380, 720, 6),
    ("Sweetgreen", "Dining", 1250, 1850, 5),
    ("Sushi Nakamura", "Dining", 2400, 4200, 2),
    ("The Breakfast Club", "Dining", 1600, 2800, 3),
    ("Deliveroo", "Dining", 1900, 3400, 3),
    ("Whole Foods Market", "Groceries", 3200, 7800, 4),
    ("Trader Joe's", "Groceries", 2400, 5600, 4),
    ("Tesco Express", "Groceries", 900, 2600, 6),
    ("Uber", "Transport", 850, 2900, 5),
    ("Shell", "Transport", 3800, 6200, 2),
    ("Metro Transit", "Transport", 280, 620, 5),
    ("Amazon", "Shopping", 1200, 6400, 5),
    ("Uniqlo", "Shopping", 2900, 7400, 2),
    ("Nike", "Shopping", 4500, 9800, 1),
    ("Netflix", "Entertainment", 1799, 1799, 1),
    ("Spotify", "Entertainment", 1499, 1499, 1),
    ("Steam", "Entertainment", 900, 4500, 2),
    ("Cinema City", "Entertainment", 1800, 3200, 1),
    ("Boots Pharmacy", "Health", 700, 2400, 2),
    ("Pulse Fitness", "Health", 4500, 4500, 1),
    ("City Power & Light", "Bills", 6800, 9200, 1),
    ("Fibre Broadband", "Bills", 3999, 3999, 1),
    ("Mobile Plan", "Bills", 2200, 2200, 1),
    ("Airbnb", "Travel", 18000, 32000, 1),
]

MONTHLY_MERCHANTS = {"Netflix", "Spotify", "Pulse Fitness", "Fibre Broadband", "Mobile Plan", "City Power & Light"}


def _random_amount(rng: random.Random, low: int, high: int) -> int:
    """Bias towards the lower end so most spends are small."""
    span = max(high - low, 1)
    value = low + int(span * (rng.random() ** 1.7))
    return max(value, 100)


def ensure_seed(db: Session, force: bool = False) -> User:
    existing = db.scalars(select(User).order_by(User.id).limit(1)).first()
    if existing and not force:
        return existing

    if existing and force:
        for model in (SavingsRecord, Transaction, Goal, Pocket, User):
            for row in db.scalars(select(model)).all():
                db.delete(row)
        db.commit()

    rng = random.Random(11)
    today = dt.date.today()
    user = User(
        name="Ava Bennett",
        email=settings.demo_user_email,
        monthly_income_cents=640_000,
        balance_cents=0,
        round_ups_enabled=True,
        avatar_color="#7c5cff",
    )
    db.add(user)
    db.flush()

    vault = Pocket(user_id=user.id, name="Round-Up Vault", emoji="🪙", color="#7c5cff", is_primary=True)
    safety = Pocket(user_id=user.id, name="Safety Net", emoji="🛡️", color="#34d399")
    japan = Pocket(user_id=user.id, name="Japan Trip", emoji="🗾", color="#f472b6")
    tech = Pocket(user_id=user.id, name="Tech Fund", emoji="💻", color="#60a5fa")
    db.add_all([vault, safety, japan, tech])
    db.flush()

    goals = [
        Goal(
            user_id=user.id,
            pocket_id=safety.id,
            name="Emergency Fund",
            emoji="🛡️",
            target_cents=250_000,
            saved_cents=84_500,
            deadline=today + dt.timedelta(days=120),
            priority=1,
            status="active",
        ),
        Goal(
            user_id=user.id,
            pocket_id=japan.id,
            name="Japan Trip",
            emoji="🗾",
            target_cents=450_000,
            saved_cents=62_000,
            deadline=today + dt.timedelta(days=240),
            priority=2,
            status="active",
        ),
        Goal(
            user_id=user.id,
            pocket_id=tech.id,
            name="New MacBook",
            emoji="💻",
            target_cents=220_000,
            saved_cents=15_000,
            deadline=today + dt.timedelta(days=90),
            priority=3,
            status="active",
        ),
    ]
    db.add_all(goals)
    vault.balance_cents = 12_340
    safety.balance_cents = goals[0].saved_cents
    japan.balance_cents = goals[1].saved_cents
    tech.balance_cents = goals[2].saved_cents
    db.flush()

    # Two months of transactions, newest last so round-ups accumulate in order.
    transactions: list[Transaction] = []
    start_day = today - dt.timedelta(days=62)
    for offset in range(63):
        day = start_day + dt.timedelta(days=offset)
        # Daily coffee habit.
        if rng.random() < 0.72:
            merchant, category, low, high, _ = MERCHANTS[0]
            transactions.append(_txn(user, rng, merchant, category, low, high, day, rng.randint(7, 10)))
        # Most days include one or two discretionary spends.
        for _ in range(rng.choices([0, 1, 2, 3], weights=[15, 40, 30, 15])[0]):
            merchant, category, low, high, _ = rng.choices(MERCHANTS, weights=[m[4] for m in MERCHANTS])[0]
            if merchant in MONTHLY_MERCHANTS:
                continue
            transactions.append(
                _txn(user, rng, merchant, category, low, high, day, rng.choice([8, 12, 13, 18, 19, 20, 21, 22]))
            )
        # Weekly grocery shop.
        if day.weekday() == 5:
            merchant, category, low, high, _ = rng.choice([MERCHANTS[6], MERCHANTS[7]])
            transactions.append(_txn(user, rng, merchant, category, low, high, day, 11))
        # Rent on the 1st.
        if day.day == 1:
            transactions.append(_txn(user, rng, "Maple Court Rent", "Bills", 185_000, 185_000, day, 9))
            transactions.append(_txn(user, rng, "Salary Deposit Fee", "Bills", 0, 0, day, 9, skip=True))
        # Monthly subscriptions on the 3rd.
        if day.day == 3:
            for merchant, category, low, high, _ in MERCHANTS:
                if merchant in MONTHLY_MERCHANTS and merchant != "City Power & Light":
                    transactions.append(_txn(user, rng, merchant, category, low, high, day, 12))
        # Utilities mid-month.
        if day.day == 14:
            merchant, category, low, high, _ = MERCHANTS[21]
            transactions.append(_txn(user, rng, merchant, category, low, high, day, 10))
        # Occasional trip splurge.
        if offset == 34:
            transactions.append(_txn(user, rng, "Airbnb", "Travel", 24_500, 24_500, day, 15))
            transactions.append(_txn(user, rng, "Delta Air Lines", "Travel", 31_200, 31_200, day, 16))

    transactions = [t for t in transactions if t.amount_cents > 0]
    transactions.sort(key=lambda t: t.occurred_at)
    db.add_all(transactions)
    db.flush()

    # Replay round-ups through the same allocation rules the orchestrator uses.
    active_goals = [g for g in goals]
    total_spend = 0
    for txn in transactions:
        total_spend += txn.amount_cents
        round_up_cents = finance.round_up(txn.amount_cents, settings.round_up_nearest_cents)
        if round_up_cents <= 0:
            continue
        txn.round_up_cents = round_up_cents
        txn.round_up_applied = True
        goal_dicts = [
            {
                "id": g.id,
                "name": g.name,
                "priority": g.priority,
                "target_cents": g.target_cents,
                "saved_cents": g.saved_cents,
                "deadline": g.deadline,
                "status": g.status,
            }
            for g in active_goals
        ]
        allocations = finance.allocate_savings(round_up_cents, goal_dicts, today=txn.occurred_at.date())
        if not allocations:
            vault.balance_cents += round_up_cents
            db.add(
                SavingsRecord(
                    user_id=user.id,
                    pocket_id=vault.id,
                    amount_cents=round_up_cents,
                    kind="roundup",
                    description=f"Round-up from {txn.merchant}",
                    transaction_id=txn.id,
                    created_at=txn.occurred_at,
                )
            )
            continue
        for allocation in allocations:
            goal = next(g for g in active_goals if g.id == allocation["goal_id"])
            goal.saved_cents += allocation["amount_cents"]
            if goal.pocket:
                goal.pocket.balance_cents += allocation["amount_cents"]
            if goal.saved_cents >= goal.target_cents:
                goal.status = "completed"
            db.add(
                SavingsRecord(
                    user_id=user.id,
                    pocket_id=goal.pocket_id,
                    goal_id=goal.id,
                    amount_cents=allocation["amount_cents"],
                    kind="roundup",
                    description=f"Round-up from {txn.merchant}",
                    transaction_id=txn.id,
                    created_at=txn.occurred_at,
                )
            )

    # A couple of manual top-ups make the ledger look lived-in.
    manual_entries = [
        (safety, goals[0], 12_000, 9),
        (japan, goals[1], 8_000, 4),
    ]
    for pocket, goal, amount, days_ago in manual_entries:
        when = dt.datetime.now() - dt.timedelta(days=days_ago, hours=3)
        pocket.balance_cents += amount
        goal.saved_cents += amount
        db.add(
            SavingsRecord(
                user_id=user.id,
                pocket_id=pocket.id,
                goal_id=goal.id,
                amount_cents=amount,
                kind="manual",
                description=f"Manual top-up to {goal.name}",
                created_at=when,
            )
        )

    user.balance_cents = max(1_280_000 - total_spend, 120_000)
    db.commit()
    db.refresh(user)
    return user


def _txn(
    user: User,
    rng: random.Random,
    merchant: str,
    category: str,
    low: int,
    high: int,
    day: dt.date,
    hour: int,
    skip: bool = False,
) -> Transaction:
    amount = _random_amount(rng, low, high)
    occurred = dt.datetime.combine(day, dt.time(hour=hour, minute=rng.randint(0, 59)))
    return Transaction(
        user_id=user.id,
        merchant=merchant,
        description="",
        category=category,
        amount_cents=amount,
        source="sample",
        occurred_at=occurred,
        created_at=occurred,
    )
