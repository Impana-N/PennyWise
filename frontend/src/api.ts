/** Typed client for the Pennywise FastAPI backend. */

import type {
  AgentRun,
  AgentSummary,
  DailyPoint,
  Goal,
  LedgerResponse,
  MutationResult,
  Pocket,
  Report,
  SavingsRecord,
  Snapshot,
  Transaction,
  TransactionList,
  User,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function detailFromBody(body: unknown): string | null {
  if (!body || typeof body !== "object") return null;
  const detail = (body as { detail?: unknown }).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) =>
        item && typeof item === "object" && "msg" in item
          ? String((item as { msg: unknown }).msg)
          : null,
      )
      .filter((item): item is string => Boolean(item));
    if (parts.length) return parts.join(" · ");
  }
  return null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(0, "Cannot reach the Pennywise server. Check your connection.");
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = detailFromBody(body) ?? message;
    } catch {
      // Non-JSON error body: keep the status-based message.
    }
    throw new ApiError(response.status, message);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  body: JSON.stringify(body),
});

export const api = {
  // Session & dashboard -------------------------------------------------
  session: () => request<{ user: User; dashboard: Snapshot }>("/api/session"),
  dashboard: () => request<Snapshot>("/api/dashboard"),
  updateSession: (body: {
    round_ups_enabled?: boolean;
    monthly_income?: number;
    name?: string;
  }) => request<MutationResult>("/api/session", { method: "PATCH", body: JSON.stringify(body) }),
  resetDemo: () => request<MutationResult>("/api/demo/reset", { method: "POST" }),

  // Transactions --------------------------------------------------------
  transactions: (params: { category?: string; search?: string; limit?: number } = {}) => {
    const query = new URLSearchParams();
    if (params.category) query.set("category", params.category);
    if (params.search) query.set("search", params.search);
    query.set("limit", String(params.limit ?? 100));
    return request<TransactionList>(`/api/transactions?${query.toString()}`);
  },
  createTransaction: (body: {
    merchant: string;
    amount: number;
    category?: string;
    description?: string;
  }) =>
    request<{ transaction: Transaction; round_up: { amount_cents: number }; dashboard: Snapshot }>(
      "/api/transactions",
      json(body),
    ),
  simulateTransactions: (count: number) =>
    request<{ created: Transaction[]; dashboard: Snapshot }>(
      "/api/transactions/simulate",
      json({ count }),
    ),

  // Goals ---------------------------------------------------------------
  goals: () => request<{ items: Goal[] }>("/api/goals"),
  createGoal: (body: {
    name: string;
    target: number;
    emoji?: string;
    deadline?: string | null;
    priority?: number;
    create_pocket?: boolean;
  }) => request<{ goal: Goal; dashboard: Snapshot }>("/api/goals", json(body)),
  updateGoal: (id: number, body: { status?: string; name?: string; target?: number }) =>
    request<{ goal: Goal; dashboard: Snapshot }>(`/api/goals/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  contributeGoal: (id: number, body: { amount: number; description?: string; force?: boolean }) =>
    request<{
      accepted: boolean;
      goal: Goal;
      record: SavingsRecord;
      affordability: Snapshot["affordability"];
      dashboard: Snapshot;
    }>(`/api/goals/${id}/contribute`, json(body)),
  deleteGoal: (id: number) =>
    request<{ dashboard: Snapshot }>(`/api/goals/${id}`, { method: "DELETE" }),

  // Pockets & ledger ----------------------------------------------------
  pockets: () => request<{ items: Pocket[] }>("/api/pockets"),
  createPocket: (body: { name: string; emoji?: string; color?: string }) =>
    request<{ pocket: Pocket; dashboard: Snapshot }>("/api/pockets", json(body)),
  deposit: (id: number, body: { amount: number; goal_id?: number }) =>
    request<{ pocket: Pocket; record: SavingsRecord; dashboard: Snapshot }>(
      `/api/pockets/${id}/deposit`,
      json(body),
    ),
  withdraw: (id: number, body: { amount: number; description?: string }) =>
    request<{ pocket: Pocket; record: SavingsRecord; dashboard: Snapshot }>(
      `/api/pockets/${id}/withdraw`,
      json(body),
    ),
  ledger: (limit = 60) => request<LedgerResponse>(`/api/ledger?limit=${limit}`),

  // Insights & agents ---------------------------------------------------
  insights: () => request<Record<string, unknown>>("/api/insights"),
  refreshAi: () =>
    request<{ ai: Snapshot["ai"]; dashboard: Snapshot; configured: boolean }>(
      "/api/insights/refresh",
      { method: "POST" },
    ),
  agents: () => request<{ agents: AgentSummary[] }>("/api/agents"),
  runAgent: (key: string) =>
    request<{ result: Record<string, unknown>; runs: AgentRun[] }>(`/api/agents/${key}/run`, {
      method: "POST",
    }),
  agentRuns: (limit = 12) => request<{ items: AgentRun[] }>(`/api/agents/runs?limit=${limit}`),

  // Reports -------------------------------------------------------------
  reportMonths: () => request<{ months: string[]; current: string }>("/api/reports/months"),
  report: (month?: string) =>
    request<Report>(`/api/reports${month ? `?month=${encodeURIComponent(month)}` : ""}`),

  // Misc ----------------------------------------------------------------
  health: () => request<{ status: string; database: string }>("/api/health"),
  config: () =>
    request<{
      tagline: string;
      ai_enabled: boolean;
      ai_model: string;
      round_up_nearest_cents: number;
      virtual_ledger: boolean;
    }>("/api/config"),
};

export type { DailyPoint };
