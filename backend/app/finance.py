"""Deterministic financial engine for Pennywise.

Every monetary value is an integer number of cents. These helpers are pure
functions (no database, no network) so they can be unit tested exhaustively and
reused by every agent.
"""

from __future__ import annotations

import calendar
import datetime as dt
import math
import re
from collections import defaultdict
from typing import Iterable, Mapping, Sequence

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Groceries": (
        "grocer", "tesco", "aldi", "lidl", "sainsbury", "whole foods", "trader joe",
        "woolworth", "market", "supermarket", "safeway", "kroger", "costco",
    ),
    "Dining": (
        "coffee", "cafe", "café", "starbucks", "blue bottle", "restaurant", "sushi",
        "pizza", "burger", "sweetgreen", "deli", "bakery", "uber eats", "deliveroo",
        "doordash", "brunch", "bar ", "pub", "taco", "ramen",
    ),
    "Transport": (
        "uber", "lyft", "shell", "bp ", "esso", "petrol", "fuel", "metro", "transit",
        "train", "bus", "parking", "tfl", "rail", "taxi", "bolt",
    ),
    "Shopping": (
        "amazon", "ebay", "etsy", "uniqlo", "zara", "nike", "adidas", "apple store",
        "ikea", "target", "walmart", "asos", "store", "shop", "h&m",
    ),
    "Entertainment": (
        "netflix", "spotify", "disney", "hbo", "steam", "playstation", "xbox",
        "cinema", "theatre", "concert", "youtube", "prime video", "twitch",
    ),
    "Health": (
        "pharmacy", "chemist", "boots", "gym", "fitness", "clinic", "dental",
        "doctor", "hospital", "yoga", "pilates",
    ),
    "Bills": (
        "electric", "water", "gas bill", "internet", "broadband", "mobile", "phone",
        "insurance", "council", "utility", "rent", "verizon", "vodafone",
    ),
    "Travel": ("airbnb", "delta", "united", "ryanair", "easyjet", "hotel", "booking.com", "expedia", "flight"),
    "Income": ("salary", "payroll", "refund", "interest", "dividend"),
}

CATEGORY_COLORS: dict[str, str] = {
    "Groceries": "#34d399",
    "Dining": "#f59e0b",
    "Transport": "#60a5fa",
    "Shopping": "#a78bfa",
    "Entertainment": "#f472b6",
    "Health": "#2dd4bf",
    "Bills": "#fb7185",
    "Travel": "#38bdf8",
    "Other": "#94a3b8",
}

# 50 / 30 / 20 needs-wants-savings mapping used by the Smart Budget Agent.
CATEGORY_GROUPS: dict[str, str] = {
    "Groceries": "needs",
    "Transport": "needs",
    "Bills": "needs",
    "Health": "needs",
    "Dining": "wants",
    "Shopping": "wants",
    "Entertainment": "wants",
    "Travel": "wants",
    "Other": "wants",
}


# ---------------------------------------------------------------------------
# Money helpers
# ---------------------------------------------------------------------------
def to_cents(amount: float | int | str) -> int:
    """Convert a decimal amount to integer cents, half-up rounded."""
    return int(round(float(amount) * 100))


def to_dollars(cents: int) -> float:
    return round(cents / 100, 2)


def round_up(amount_cents: int, nearest: int = 100) -> int:
    """Round-up amount for a spend.

    ``340`` -> ``60`` (3.40 rounds up to 4.00). Exact multiples and
    non-positive amounts contribute nothing.
    """
    if amount_cents <= 0 or nearest <= 1:
        return 0
    remainder = amount_cents % nearest
    return 0 if remainder == 0 else nearest - remainder


def total_round_up(amounts: Iterable[int], nearest: int = 100) -> int:
    return sum(round_up(a, nearest) for a in amounts)


def _keyword_hit(keyword: str, haystack: str) -> bool:
    """Whole-token keyword match.

    Plain substring matching mislabels merchants (``tfl`` is a Transport
    keyword but also sits inside ``netflix``). Lookarounds keep short keywords
    honest while still matching multi-word phrases such as ``uber eats``.
    """
    pattern = r"(?<![a-z0-9])" + re.escape(keyword.strip()) + r"(?![a-z0-9])"
    return re.search(pattern, haystack) is not None


def categorize(merchant: str, description: str = "") -> str:
    """Keyword based categorisation used by the Transaction Agent."""
    haystack = f"{merchant} {description}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if _keyword_hit(keyword, haystack):
                return category
    return "Other"


# ---------------------------------------------------------------------------
# Affordability
# ---------------------------------------------------------------------------
def assess_affordability(
    *,
    monthly_income_cents: int,
    spent_this_month_cents: int,
    committed_savings_cents: int,
    requested_cents: int = 0,
    safety_buffer_cents: int | None = None,
    spent_last_month_cents: int | None = None,
) -> dict:
    """Decide whether an extra saving contribution is comfortable.

    Returns a dict with ``safe``, ``headroom_cents`` (what could still be saved
    after the request), ``disposable_cents`` and a human readable message.
    """
    buffer = safety_buffer_cents
    if buffer is None:
        buffer = max(to_cents(50), int(monthly_income_cents * 0.05))

    disposable = monthly_income_cents - spent_this_month_cents - committed_savings_cents
    headroom = disposable - buffer
    ratio = 0.0
    if monthly_income_cents > 0:
        ratio = round((spent_this_month_cents + committed_savings_cents) / monthly_income_cents, 4)

    safe = requested_cents <= headroom
    if safe:
        message = "Comfortably within this month's disposable income."
    elif headroom > 0:
        message = (
            "This would dip into your safety buffer. Consider a smaller amount "
            "or move the goal date out."
        )
    else:
        message = (
            "Spending and committed savings already use this month's income. "
            "Pause new savings until your next payday."
        )

    return {
        "safe": bool(safe),
        "requested_cents": requested_cents,
        "monthly_income_cents": monthly_income_cents,
        "spent_this_month_cents": spent_this_month_cents,
        "committed_savings_cents": committed_savings_cents,
        "disposable_cents": disposable,
        "headroom_cents": headroom,
        "safety_buffer_cents": buffer,
        "income_used_ratio": ratio,
        "spent_last_month_cents": spent_last_month_cents,
        "message": message,
    }


# ---------------------------------------------------------------------------
# Allocation
# ---------------------------------------------------------------------------
def goal_weight(goal: Mapping, today: dt.date | None = None) -> float:
    """Weight a goal by priority and urgency (closer deadline = heavier)."""
    priority = int(goal.get("priority", 2) or 2)
    weight = {1: 3.0, 2: 2.0, 3: 1.0}.get(priority, 2.0)
    remaining = max(int(goal.get("target_cents", 0)) - int(goal.get("saved_cents", 0)), 0)
    if remaining == 0:
        return 0.0
    deadline = goal.get("deadline")
    if isinstance(deadline, str):
        try:
            deadline = dt.date.fromisoformat(deadline)
        except ValueError:
            deadline = None
    if isinstance(deadline, dt.date):
        today = today or dt.date.today()
        days_left = (deadline - today).days
        if days_left <= 0:
            weight *= 2.0
        elif days_left <= 30:
            weight *= 1.6
        elif days_left <= 90:
            weight *= 1.25
    return weight


def allocate_savings(
    amount_cents: int,
    goals: Sequence[Mapping],
    today: dt.date | None = None,
    max_goals: int | None = None,
) -> list[dict]:
    """Split ``amount_cents`` across active goals using weights.

    The split is deterministic: largest-remainder rounding guarantees the
    allocated cents add up exactly to ``amount_cents``. Completed goals are
    skipped and any surplus goes to the first eligible goal.
    """
    if amount_cents <= 0:
        return []

    candidates = [
        g for g in goals
        if str(g.get("status", "active")) == "active"
        and int(g.get("target_cents", 0)) - int(g.get("saved_cents", 0)) > 0
    ]
    if not candidates:
        return []
    if max_goals:
        candidates = candidates[:max_goals]

    weights = [goal_weight(g, today) for g in candidates]
    total_weight = sum(weights)
    if total_weight <= 0:
        return []

    raw = [amount_cents * w / total_weight for w in weights]
    floors = [int(math.floor(x)) for x in raw]
    allocated = amount_cents - sum(floors)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - floors[i], reverse=True)

    result: list[dict] = []
    for index, goal in enumerate(candidates):
        share = floors[index] + (1 if index in order[:allocated] else 0)
        if share <= 0:
            continue
        remaining = int(goal["target_cents"]) - int(goal["saved_cents"])
        share = min(share, remaining)
        result.append(
            {
                "goal_id": goal.get("id"),
                "goal_name": goal.get("name", "Goal"),
                "amount_cents": share,
            }
        )

    # Guarantee the full amount is allocated when capacity allows.
    leftover = amount_cents - sum(r["amount_cents"] for r in result)
    if leftover > 0 and result:
        for entry in result:
            goal = next(g for g in candidates if g.get("id") == entry["goal_id"])
            room = int(goal["target_cents"]) - int(goal["saved_cents"]) - entry["amount_cents"]
            if room > 0:
                extra = min(room, leftover)
                entry["amount_cents"] += extra
                leftover -= extra
                if leftover == 0:
                    break
    return result


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------
def month_key(value: dt.date | dt.datetime) -> str:
    return f"{value.year:04d}-{value.month:02d}"


def parse_month(month: str) -> tuple[dt.date, dt.date]:
    """Return the inclusive first day and exclusive next-month day."""
    year, mon = (int(part) for part in month.split("-")[:2])
    if not 1 <= mon <= 12:
        raise ValueError("month must be formatted YYYY-MM")
    start = dt.date(year, mon, 1)
    end = dt.date(year + (mon == 12), (mon % 12) + 1, 1)
    return start, end


def category_breakdown(transactions: Iterable[Mapping]) -> list[dict]:
    totals: dict[str, int] = defaultdict(int)
    counts: dict[str, int] = defaultdict(int)
    for txn in transactions:
        category = str(txn.get("category") or "Other")
        totals[category] += int(txn.get("amount_cents", 0))
        counts[category] += 1
    grand = sum(totals.values()) or 1
    rows = [
        {
            "category": category,
            "total_cents": total,
            "count": counts[category],
            "share": round(total / grand, 4),
            "color": CATEGORY_COLORS.get(category, CATEGORY_COLORS["Other"]),
        }
        for category, total in totals.items()
    ]
    rows.sort(key=lambda row: row["total_cents"], reverse=True)
    return rows


def top_merchants(transactions: Iterable[Mapping], limit: int = 5) -> list[dict]:
    totals: dict[str, int] = defaultdict(int)
    counts: dict[str, int] = defaultdict(int)
    for txn in transactions:
        merchant = str(txn.get("merchant") or "Unknown")
        totals[merchant] += int(txn.get("amount_cents", 0))
        counts[merchant] += 1
    rows = [
        {"merchant": merchant, "total_cents": total, "count": counts[merchant]}
        for merchant, total in totals.items()
    ]
    rows.sort(key=lambda row: row["total_cents"], reverse=True)
    return rows[:limit]


def savings_rate(income_cents: int, saved_cents: int) -> float:
    if income_cents <= 0:
        return 0.0
    return round(max(saved_cents, 0) / income_cents, 4)


def weekly_spend(transactions: Iterable[Mapping], weeks: int = 8, today: dt.date | None = None) -> list[dict]:
    """Spend per ISO week, oldest first, including empty weeks."""
    today = today or dt.date.today()
    start_of_week = today - dt.timedelta(days=today.weekday())
    buckets: dict[str, int] = {}
    for offset in range(weeks - 1, -1, -1):
        week_start = start_of_week - dt.timedelta(weeks=offset)
        buckets[week_start.isoformat()] = 0
    for txn in transactions:
        occurred = txn.get("occurred_at")
        if isinstance(occurred, str):
            try:
                occurred = dt.datetime.fromisoformat(occurred.replace("Z", ""))
            except ValueError:
                continue
        if not isinstance(occurred, (dt.date, dt.datetime)):
            continue
        day = occurred.date() if isinstance(occurred, dt.datetime) else occurred
        week_start = day - dt.timedelta(days=day.weekday())
        key = week_start.isoformat()
        if key in buckets:
            buckets[key] += int(txn.get("amount_cents", 0))
    return [{"week_start": key, "total_cents": value} for key, value in buckets.items()]


def daily_series(transactions: Iterable[Mapping], days: int = 30, today: dt.date | None = None) -> list[dict]:
    today = today or dt.date.today()
    buckets = {
        (today - dt.timedelta(days=offset)).isoformat(): 0
        for offset in range(days - 1, -1, -1)
    }
    for txn in transactions:
        occurred = txn.get("occurred_at")
        if isinstance(occurred, str):
            try:
                occurred = dt.datetime.fromisoformat(occurred.replace("Z", ""))
            except ValueError:
                continue
        if not isinstance(occurred, (dt.date, dt.datetime)):
            continue
        day = occurred.date() if isinstance(occurred, dt.datetime) else occurred
        key = day.isoformat()
        if key in buckets:
            buckets[key] += int(txn.get("amount_cents", 0))
    return [{"date": key, "total_cents": value} for key, value in buckets.items()]


def detect_impulse_spends(transactions: Iterable[Mapping], threshold_cents: int = 1500) -> list[dict]:
    """Small late-evening spends are treated as impulse candidates."""
    flagged = []
    for txn in transactions:
        occurred = txn.get("occurred_at")
        if isinstance(occurred, str):
            try:
                occurred = dt.datetime.fromisoformat(occurred.replace("Z", ""))
            except ValueError:
                continue
        if not isinstance(occurred, dt.datetime):
            continue
        amount = int(txn.get("amount_cents", 0))
        if amount <= threshold_cents and occurred.hour >= 21:
            flagged.append(
                {
                    "merchant": txn.get("merchant"),
                    "amount_cents": amount,
                    "occurred_at": occurred.isoformat(),
                    "category": txn.get("category", "Other"),
                }
            )
    return flagged


def detect_duplicates(transactions: Sequence[Mapping], window_hours: int = 24) -> list[dict]:
    """Same merchant + same amount within the window suggests a double charge."""
    by_key: dict[tuple[str, int], list[dt.datetime]] = defaultdict(list)
    for txn in transactions:
        occurred = txn.get("occurred_at")
        if isinstance(occurred, str):
            try:
                occurred = dt.datetime.fromisoformat(occurred.replace("Z", ""))
            except ValueError:
                continue
        if isinstance(occurred, dt.datetime):
            by_key[(str(txn.get("merchant")), int(txn.get("amount_cents", 0)))].append(occurred)
    findings = []
    for (merchant, amount), times in by_key.items():
        times.sort()
        for earlier, later in zip(times, times[1:]):
            if (later - earlier) <= dt.timedelta(hours=window_hours):
                findings.append(
                    {
                        "merchant": merchant,
                        "amount_cents": amount,
                        "occurred_at": later.isoformat(),
                    }
                )
                break
    return findings


def month_progress(today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    elapsed = today.day / days_in_month
    return {
        "days_elapsed": today.day,
        "days_in_month": days_in_month,
        "elapsed_ratio": round(elapsed, 4),
        "days_remaining": days_in_month - today.day,
    }


def forecast_month_end(spent_this_month_cents: int, today: dt.date | None = None) -> dict:
    progress = month_progress(today)
    elapsed = max(progress["elapsed_ratio"], 0.01)
    projected = int(round(spent_this_month_cents / elapsed))
    return {
        "projected_spend_cents": projected,
        "daily_average_cents": int(round(spent_this_month_cents / max(progress["days_elapsed"], 1))),
        **progress,
    }


def required_monthly_contribution(remaining_cents: int, deadline: dt.date | None, today: dt.date | None = None) -> int:
    if remaining_cents <= 0 or deadline is None:
        return 0
    today = today or dt.date.today()
    months_left = max(
        (deadline.year - today.year) * 12 + (deadline.month - today.month),
        1,
    )
    return int(math.ceil(remaining_cents / months_left))


def goal_progress(goal: Mapping, today: dt.date | None = None) -> dict:
    target = max(int(goal.get("target_cents", 0)), 1)
    saved = max(int(goal.get("saved_cents", 0)), 0)
    remaining = max(target - saved, 0)
    deadline = goal.get("deadline")
    if isinstance(deadline, str):
        try:
            deadline = dt.date.fromisoformat(deadline)
        except ValueError:
            deadline = None
    today = today or dt.date.today()
    days_left = (deadline - today).days if isinstance(deadline, dt.date) else None
    monthly_needed = required_monthly_contribution(remaining, deadline, today)
    projected_months = math.ceil(remaining / monthly_needed) if monthly_needed else 0
    on_track = remaining == 0 or (days_left is not None and days_left >= projected_months * 30) or days_left is None
    return {
        "progress_pct": round(min(saved / target, 1.0) * 100, 1),
        "remaining_cents": remaining,
        "days_left": days_left,
        "required_monthly_cents": monthly_needed,
        "on_track": bool(on_track),
        "status": str(goal.get("status", "active")),
    }


def savings_streak(savings_dates: Iterable[dt.date], today: dt.date | None = None) -> int:
    """Consecutive weeks (ending this week) containing at least one saving."""
    today = today or dt.date.today()
    current_week = today - dt.timedelta(days=today.weekday())
    weeks = {(d - dt.timedelta(days=d.weekday())) for d in savings_dates}
    streak = 0
    cursor = current_week
    while cursor in weeks:
        streak += 1
        cursor -= dt.timedelta(weeks=1)
    return streak


def budget_plan(
    monthly_income_cents: int,
    category_totals: Mapping[str, int],
    *,
    months_observed: int = 1,
) -> list[dict]:
    """Blend a 50/30/20 envelope with the user's observed category spend."""
    income = max(monthly_income_cents, 0)
    group_target = {
        "needs": income * 0.50,
        "wants": income * 0.30,
        "savings": income * 0.20,
    }
    observed = {c: max(v, 0) / max(months_observed, 1) for c, v in category_totals.items()}
    observed_total = sum(observed.values())

    grouped: dict[str, list[str]] = defaultdict(list)
    for category in observed:
        grouped[CATEGORY_GROUPS.get(category, "wants")].append(category)

    rows: list[dict] = []
    for group, categories in grouped.items():
        target = group_target.get(group, income * 0.30)
        group_observed = sum(observed[c] for c in categories)
        for category in categories:
            share = observed[category] / group_observed if group_observed else 1 / len(categories)
            budget = int(round(target * share))
            spent = int(round(observed[category]))
            rows.append(
                {
                    "category": category,
                    "group": group,
                    "budget_cents": budget,
                    "spent_cents": spent,
                    "remaining_cents": budget - spent,
                    "used_ratio": round(spent / budget, 3) if budget else 0.0,
                    "color": CATEGORY_COLORS.get(category, CATEGORY_COLORS["Other"]),
                }
            )
    rows.sort(key=lambda row: row["budget_cents"], reverse=True)
    return rows
