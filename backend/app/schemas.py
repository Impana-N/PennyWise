"""Pydantic request/response schemas for the Pennywise API."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field, field_validator


class TransactionCreate(BaseModel):
    merchant: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0, le=100_000, description="Spend amount in currency units")
    category: str | None = Field(default=None, max_length=60)
    description: str = Field(default="", max_length=200)
    occurred_at: dt.datetime | None = None

    @field_validator("merchant")
    @classmethod
    def strip_merchant(cls, value: str) -> str:
        return value.strip()


class SimulateRequest(BaseModel):
    count: int = Field(default=3, ge=1, le=15)


class GoalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    target: float = Field(gt=0, le=1_000_000)
    emoji: str = Field(default="🎯", max_length=8)
    deadline: dt.date | None = None
    priority: int = Field(default=2, ge=1, le=3)
    create_pocket: bool = True


class GoalUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    target: float | None = Field(default=None, gt=0, le=1_000_000)
    emoji: str | None = Field(default=None, max_length=8)
    deadline: dt.date | None = None
    priority: int | None = Field(default=None, ge=1, le=3)
    status: str | None = None


class PocketCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    emoji: str = Field(default="🪙", max_length=8)
    color: str = Field(default="#22d3ee", max_length=20)


class ContributionCreate(BaseModel):
    amount: float = Field(gt=0, le=100_000)
    pocket_id: int | None = None
    goal_id: int | None = None
    description: str = Field(default="", max_length=200)
    force: bool = False


class WithdrawalCreate(BaseModel):
    amount: float = Field(gt=0, le=100_000)
    pocket_id: int
    goal_id: int | None = None
    description: str = Field(default="", max_length=200)


class SessionUpdate(BaseModel):
    round_ups_enabled: bool | None = None
    monthly_income: float | None = Field(default=None, gt=0, le=1_000_000)
    name: str | None = Field(default=None, min_length=1, max_length=120)
