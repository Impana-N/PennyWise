"""The five specialist agents that power Pennywise."""

from __future__ import annotations

from .behaviour_agent import FinancialBehaviourAgent
from .budget_agent import SmartBudgetAgent
from .savings_goal_agent import SavingsGoalAgent
from .spending_agent import SpendingIntelligenceAgent
from .transaction_agent import TransactionAgent

__all__ = [
    "TransactionAgent",
    "SpendingIntelligenceAgent",
    "SavingsGoalAgent",
    "FinancialBehaviourAgent",
    "SmartBudgetAgent",
    "AGENT_CLASSES",
]

AGENT_CLASSES = [
    TransactionAgent,
    SpendingIntelligenceAgent,
    SavingsGoalAgent,
    FinancialBehaviourAgent,
    SmartBudgetAgent,
]
