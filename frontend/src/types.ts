/** Shared response types mirroring the FastAPI payloads. */

export interface User {
  id: number;
  name: string;
  email: string;
  initials: string;
  monthly_income_cents: number;
  balance_cents: number;
  round_ups_enabled: boolean;
  avatar_color: string;
  created_at: string | null;
}

export interface Summary {
  balance_cents: number;
  saved_total_cents: number;
  net_worth_cents: number;
  income_cents: number;
  spent_this_month_cents: number;
  saved_this_month_cents: number;
  roundups_this_month_cents: number;
  savings_rate: number;
  goals_active: number;
  goals_completed: number;
  pockets_count: number;
  transactions_count: number;
  disposable_cents: number;
  headroom_cents: number;
}

export interface AgentSummary {
  key: string;
  name: string;
  description: string;
  headline: string;
  engine: string;
  status: string;
}

export interface Transaction {
  id: number;
  merchant: string;
  description?: string | null;
  category: string;
  amount_cents: number;
  round_up_cents: number;
  round_up_applied: boolean;
  source: string;
  occurred_at: string;
  color: string;
}

export interface Pocket {
  id: number;
  name: string;
  emoji: string;
  color: string;
  balance_cents: number;
  is_primary: boolean;
  created_at: string;
  goal_id: number | null;
}

export interface Goal {
  id: number;
  name: string;
  emoji: string;
  target_cents: number;
  saved_cents: number;
  deadline: string | null;
  priority: number;
  status: string;
  pocket_id: number | null;
  pocket_name: string | null;
  progress_pct: number;
  remaining_cents: number;
  days_left?: number | null;
  months_left?: number | null;
  required_monthly_cents?: number;
  on_track?: boolean;
  pace?: string;
}

export interface SavingsRecord {
  id: number;
  pocket_id: number | null;
  goal_id: number | null;
  transaction_id: number | null;
  amount_cents: number;
  kind: string;
  description: string;
  created_at: string;
}

export interface Insight {
  id?: string;
  severity: string;
  title: string;
  detail?: string;
  message?: string;
  amount_cents?: number;
  category?: string;
}

export interface Recommendation {
  title: string;
  detail?: string;
  message?: string;
  impact_cents?: number;
  action?: string;
}

export interface CategorySlice {
  category: string;
  total_cents: number;
  share?: number;
  color?: string;
  count?: number;
}

export interface Merchant {
  merchant: string;
  total_cents: number;
  count: number;
  category?: string;
}

export interface BudgetRow {
  category: string;
  budget_cents: number;
  spent_cents: number;
  remaining_cents: number;
  ratio?: number;
  group?: string;
  color?: string;
  status?: string;
}

export interface Budget {
  headline?: string;
  categories: BudgetRow[];
  total_budget_cents: number;
  total_spent_cents: number;
  pace?: string;
  pace_ratio?: number;
}

export interface Behaviour {
  headline?: string;
  score: number;
  band?: string;
  recommendations: Recommendation[];
  streak_days?: number;
  saving_months?: number;
}

export interface Spending {
  headline?: string;
  insights: Insight[];
  categories?: CategorySlice[];
  top_merchants?: Merchant[];
  forecast?: {
    projected_spend_cents?: number;
    daily_average_cents?: number;
    days_elapsed?: number;
    days_in_month?: number;
  };
  subscriptions?: { merchant: string; amount_cents: number; cadence?: string }[];
}

export interface AiBrief {
  headline: string;
  brief: string;
  /** The orchestrator returns rich actions; older payloads may still send plain strings. */
  actions?: Array<string | { title: string; detail?: string }>;
  engine: string;
  model?: string | null;
  error?: string | null;
  generated_at?: string | null;
}

export interface Affordability {
  safe: boolean;
  disposable_cents: number;
  headroom_cents: number;
  requested_cents: number;
  monthly_income_cents: number;
  spent_this_month_cents: number;
  committed_savings_cents: number;
  safety_buffer_cents: number;
  message: string;
}

export interface Snapshot {
  user: User;
  summary: Summary;
  round_up: {
    enabled: boolean;
    nearest_cents: number;
    max_cents: number;
    this_month_cents: number;
    lifetime_cents: number;
    saved_this_month_cents: number;
  };
  affordability: Affordability;
  agents: AgentSummary[];
  transaction_agent: {
    headline?: string;
    totals: {
      count: number;
      amount_cents: number;
      month_count: number;
      month_amount_cents: number;
      round_up_cents: number;
      average_cents: number;
    };
    largest?: { merchant: string; amount_cents: number; category: string } | null;
    duplicates?: unknown[];
    impulse?: unknown[];
    categories?: CategorySlice[];
    top_merchants?: Merchant[];
  };
  spending: Spending;
  savings_goal: { headline?: string; goals?: Goal[] };
  behaviour: Behaviour;
  budget: Budget;
  goals: Goal[];
  pockets: Pocket[];
  transactions: Transaction[];
  ledger: SavingsRecord[];
  insights: Insight[];
  ai: AiBrief;
  generated_at: string;
}

export interface TransactionList {
  items: Transaction[];
  count: number;
  total_cents?: number;
  round_up_cents?: number;
}

export interface AgentRun {
  id: number;
  agent: string;
  headline: string;
  engine: string;
  payload: Record<string, unknown> | null;
  created_at: string;
}

export interface DailyPoint {
  date?: string;
  day?: string;
  label?: string;
  total_cents: number;
  count?: number;
}

export interface Report {
  month: string;
  label: string;
  period: { start: string; end: string };
  totals: {
    spent_cents: number;
    income_cents: number;
    saved_cents: number;
    roundups_cents: number;
    withdrawn_cents: number;
    net_cents: number;
    savings_rate: number;
    transactions: number;
  };
  comparison: {
    previous_month: string;
    previous_spent_cents: number;
    change_cents: number;
    change_pct: number;
  };
  categories: CategorySlice[];
  top_merchants: Merchant[];
  daily: DailyPoint[];
  budget: Budget;
  behaviour: Behaviour;
  spending: { headline?: string; insights: Insight[] };
  savings_goal: { headline?: string; goals?: Goal[] };
  goals: Goal[];
  ai: AiBrief;
  generated_at: string;
}

export interface LedgerResponse {
  items: SavingsRecord[];
  credited_cents: number;
  debited_cents: number;
}

export interface MutationResult {
  dashboard: Snapshot;
  [key: string]: unknown;
}

export type ViewKey =
  | "dashboard"
  | "transactions"
  | "goals"
  | "pockets"
  | "insights"
  | "reports"
  | "agents";
