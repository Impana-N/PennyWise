import { useState } from "react";
import { api } from "../api";
import {
  Card,
  Chip,
  EmptyState,
  Eyebrow,
  Icon,
  Progress,
  Ring,
  SectionTitle,
  SeverityChip,
  StatCard,
} from "../components/ui";
import { dateLabel, money, ratioPct, signedMoney, timeLabel } from "../format";
import { useDashboard } from "../store";
import type { ViewKey } from "../types";

/** Overview: hero totals, quick spend logging, AI brief, agents and live feeds. */
export default function Dashboard({ goTo }: { goTo: (view: ViewKey) => void }) {
  const { snapshot, apply, toast } = useDashboard();
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);

  if (!snapshot) return null;

  const { summary, round_up: roundUp, ai, agents, goals, pockets, transactions, insights } = snapshot;
  const activeGoals = goals.filter((goal) => goal.status === "active");

  const logSpend = async (event: React.FormEvent) => {
    event.preventDefault();
    const value = Number.parseFloat(amount);
    if (!merchant.trim() || !Number.isFinite(value) || value <= 0) {
      toast("Add a merchant and an amount greater than zero.", "error");
      return;
    }
    setBusy(true);
    try {
      const result = await api.createTransaction({ merchant: merchant.trim(), amount: value });
      apply(result.dashboard);
      const saved = result.round_up?.amount_cents ?? result.transaction.round_up_cents;
      toast(
        saved > 0
          ? `${result.transaction.merchant} logged — ${money(saved)} rounded into savings.`
          : `${result.transaction.merchant} logged. Round-ups are paused, so nothing was saved.`,
        saved > 0 ? "success" : "info",
      );
      setMerchant("");
      setAmount("");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not log that transaction", "error");
    } finally {
      setBusy(false);
    }
  };

  const scrollToQuickAdd = () => {
    document.getElementById("quick-add")?.scrollIntoView({ behavior: "smooth", block: "center" });
    document.getElementById("quick-add-merchant")?.focus({ preventScroll: true });
  };

  return (
    <div className="stack">
      <section className="hero">
        <div className="hero-main">
          <span className="hero-tag">
            <Icon name="spark" size={12} /> AI micro-savings
          </span>
          <div>
            <Eyebrow>Total saved</Eyebrow>
            <h2 className="num">{money(summary.saved_total_cents)}</h2>
          </div>
          <p className="hero-sub">
            Across {summary.pockets_count} savings pocket{summary.pockets_count === 1 ? "" : "s"} and{" "}
            {summary.goals_active} active goal{summary.goals_active === 1 ? "" : "s"}. This month your
            round-ups added <b>{money(summary.roundups_this_month_cents)}</b> — no transfers, just spare
            change from {summary.transactions_count} logged spends.
          </p>
          <div className="hero-pills">
            <Chip tone="mint">Net worth {money(summary.net_worth_cents)}</Chip>
            <Chip tone="amber">Savings rate {ratioPct(summary.savings_rate)}</Chip>
            <Chip tone={roundUp.enabled ? "sky" : "neutral"}>
              Round-ups {roundUp.enabled ? "on" : "paused"}
            </Chip>
          </div>
          <div className="hero-pills" style={{ marginTop: 4 }}>
            <button type="button" className="btn btn-primary" onClick={scrollToQuickAdd}>
              <Icon name="plus" size={15} /> Log a spend
            </button>
            <button type="button" className="btn" onClick={() => goTo("goals")}>
              <Icon name="target" size={15} /> Top up a goal
            </button>
          </div>
        </div>
        <div className="hero-side">
          <Ring value={summary.savings_rate * 100} label="savings rate" sub={`${money(summary.saved_this_month_cents)} this month`} />
          <div className="hero-facts">
            <div className="fact amber">
              <span>Round-up engine</span>
              <strong>{money(roundUp.this_month_cents)} / mo</strong>
            </div>
            <div className="fact mint">
              <span>Safe to save</span>
              <strong>{money(summary.headroom_cents)}</strong>
            </div>
            <div className="fact">
              <span>Spent this month</span>
              <strong>{money(summary.spent_this_month_cents)}</strong>
            </div>
          </div>
        </div>
      </section>

      <div className="stat-grid">
        <StatCard
          label="Spent this month"
          value={money(summary.spent_this_month_cents)}
          hint={`${summary.transactions_count} transactions on record`}
          icon="transactions"
          tone="coral"
        />
        <StatCard
          label="Saved this month"
          value={money(summary.saved_this_month_cents)}
          hint={`${money(summary.roundups_this_month_cents)} from round-ups`}
          icon="pockets"
          tone="mint"
        />
        <StatCard
          label="Round-ups"
          value={money(roundUp.lifetime_cents)}
          hint={`Lifetime · nearest ${money(roundUp.nearest_cents)}`}
          icon="spark"
          tone="amber"
        />
        <StatCard
          label="Monthly headroom"
          value={money(summary.headroom_cents)}
          hint={`Of ${money(summary.income_cents)} income`}
          icon="wallet"
          tone="violet"
        />
      </div>

      <div className="split">
        <div className="stack">
          <div className="ai-brief">
            <div className="ai-head">
              <span className="ai-orb">
                <Icon name="spark" size={15} />
              </span>
              <div>
                <Eyebrow>AI money brief</Eyebrow>
                <strong style={{ fontSize: 13 }}>{ai.headline}</strong>
              </div>
              <Chip tone={ai.engine === "llm" ? "violet" : "sky"} className="ml-auto">
                {ai.engine === "llm" ? "AI model" : "Rules engine"}
              </Chip>
            </div>
            <p className="brief">{ai.brief}</p>
            {!!ai.actions?.length && (
              <ul className="ai-actions">
                {ai.actions.slice(0, 3).map((action, index) => {
                  const title = typeof action === "string" ? action : action.title;
                  const detail = typeof action === "string" ? "" : action.detail ?? "";
                  return (
                    <li key={`${title}-${index}`}>
                      <Icon name="check" size={13} />
                      <span>
                        <strong style={{ color: "var(--text)", fontWeight: 600 }}>{title}</strong>
                        {detail ? ` — ${detail}` : ""}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
            <div style={{ marginTop: 13, display: "flex", gap: 8 }}>
              <button type="button" className="btn btn-sm" onClick={() => goTo("insights")}>
                <Icon name="insights" size={14} /> Open insights
              </button>
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => goTo("agents")}>
                <Icon name="cpu" size={14} /> Agent runs
              </button>
            </div>
          </div>

          <Card
            title="Recent activity"
            subtitle="Round-ups are applied the moment a spend is logged."
            action={
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => goTo("transactions")}>
                View all
              </button>
            }
          >
            {transactions.length === 0 ? (
              <EmptyState
                icon="transactions"
                title="No transactions yet"
                text="Log your first spend above and Pennywise will round it up into savings."
              />
            ) : (
              <div className="list">
                {transactions.slice(0, 6).map((tx) => (
                  <div className="list-row" key={tx.id}>
                    <span
                      className="merchant-mark"
                      style={{ color: tx.color, borderColor: `${tx.color}44` }}
                    >
                      {tx.merchant.slice(0, 2).toUpperCase()}
                    </span>
                    <div className="grow">
                      <div className="title">{tx.merchant}</div>
                      <div className="meta">
                        <span>{tx.category}</span>
                        <span>·</span>
                        <span>{dateLabel(tx.occurred_at)}</span>
                        <span>·</span>
                        <span>{timeLabel(tx.occurred_at)}</span>
                      </div>
                    </div>
                    {tx.round_up_cents > 0 && <Chip tone="mint">+{money(tx.round_up_cents)}</Chip>}
                    <span className="amount">−{money(tx.amount_cents)}</span>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card
            title="Spending signals"
            subtitle="What the Spending Intelligence Agent noticed."
            action={
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => goTo("insights")}>
                Details
              </button>
            }
          >
            {insights.length === 0 ? (
              <EmptyState title="Nothing unusual" text="Spending looks steady this month." />
            ) : (
              <div className="grid cols-2">
                {insights.slice(0, 4).map((insight, index) => (
                  <div className={`insight ${insight.severity}`.trim()} key={insight.id ?? `${insight.title}-${index}`}>
                    <div className="insight-top">
                      <SeverityChip severity={insight.severity} />
                      <strong>{insight.title}</strong>
                    </div>
                    <p>{insight.detail ?? insight.message}</p>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        <div className="stack">
          <Card
            title="Goal progress"
            subtitle={`${activeGoals.length} active · ${summary.goals_completed} completed`}
            action={
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => goTo("goals")}>
                Manage
              </button>
            }
          >
            {activeGoals.length === 0 ? (
              <EmptyState
                icon="target"
                title="No active goals"
                text="Create a goal and every round-up will flow into it automatically."
                action={
                  <button type="button" className="btn btn-sm btn-primary" onClick={() => goTo("goals")}>
                    Create a goal
                  </button>
                }
              />
            ) : (
              <div className="list">
                {activeGoals.slice(0, 4).map((goal) => (
                  <div key={goal.id} style={{ padding: "10px 0", borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
                    <div className="list-row" style={{ border: "none", padding: "0 0 7px" }}>
                      <span className="goal-emoji" style={{ width: 30, height: 30, fontSize: 15 }}>
                        {goal.emoji}
                      </span>
                      <div className="grow">
                        <div className="title">{goal.name}</div>
                        <div className="meta">
                          {money(goal.saved_cents)} of {money(goal.target_cents)}
                        </div>
                      </div>
                      <span className="amount">{Math.round(goal.progress_pct)}%</span>
                    </div>
                    <Progress value={goal.progress_pct} tone={goal.progress_pct >= 100 ? "mint" : "amber"} />
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card
            title="Savings pockets"
            subtitle="Virtual buckets backing your goals."
            action={
              <button type="button" className="btn btn-sm btn-ghost" onClick={() => goTo("pockets")}>
                Ledger
              </button>
            }
          >
            {pockets.length === 0 ? (
              <EmptyState icon="pockets" title="No pockets yet" />
            ) : (
              <div className="list">
                {pockets.slice(0, 5).map((pocket) => (
                  <div className="list-row" key={pocket.id}>
                    <span className="goal-emoji" style={{ width: 30, height: 30, fontSize: 15 }}>
                      {pocket.emoji}
                    </span>
                    <div className="grow">
                      <div className="title">{pocket.name}</div>
                      <div className="meta">
                        {pocket.is_primary && <Chip tone="amber">Primary</Chip>}
                        {pocket.goal_id ? <span>Linked goal</span> : <span>Standalone</span>}
                      </div>
                    </div>
                    <span className="amount">{money(pocket.balance_cents)}</span>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card title="Round-up engine" subtitle={`Rounds to the nearest ${money(roundUp.nearest_cents)}, capped at ${money(roundUp.max_cents)}.`}>
            <div className="list">
              <div className="list-row">
                <div className="grow">
                  <div className="title">Status</div>
                  <div className="meta">Toggle in the header</div>
                </div>
                <Chip tone={roundUp.enabled ? "mint" : "neutral"}>{roundUp.enabled ? "Active" : "Paused"}</Chip>
              </div>
              <div className="list-row">
                <div className="grow">
                  <div className="title">This month</div>
                  <div className="meta">{money(roundUp.saved_this_month_cents)} allocated to goals</div>
                </div>
                <span className="amount pos">{signedMoney(roundUp.this_month_cents)}</span>
              </div>
              <div className="list-row">
                <div className="grow">
                  <div className="title">Lifetime saved</div>
                  <div className="meta">From {summary.transactions_count} rounded spends</div>
                </div>
                <span className="amount">{money(roundUp.lifetime_cents)}</span>
              </div>
            </div>
          </Card>
        </div>
      </div>

      <section>
        <SectionTitle
          title="Specialist agents"
          subtitle="The orchestrator runs all five against one consistent snapshot."
          action={
            <button type="button" className="btn btn-sm" onClick={() => goTo("agents")}>
              <Icon name="cpu" size={14} /> Open agent console
            </button>
          }
        />
        <div className="grid cols-3">
          {agents.map((agent) => (
            <article className="agent-card" key={agent.key}>
              <div className="agent-head">
                <span className="agent-orb">
                  <Icon name="cpu" size={15} />
                </span>
                <div>
                  <strong>{agent.name}</strong>
                  <span>{agent.engine === "llm" ? "AI model" : "Deterministic"}</span>
                </div>
              </div>
              <p>{agent.headline}</p>
              <div className="agent-foot">
                <span className="status">
                  <i /> {agent.status}
                </span>
                <Chip tone="neutral">Orchestrated</Chip>
              </div>
            </article>
          ))}
        </div>
      </section>

      <Card id="quick-add" title="Log a spend" subtitle="Cash, card, whatever — Pennywise rounds the difference into savings.">
        <form className="inline-form" onSubmit={logSpend} id="quick-add-form">
          <label className="field">
            <span className="field-label">Merchant</span>
            <input
              id="quick-add-merchant"
              value={merchant}
              onChange={(event) => setMerchant(event.target.value)}
              placeholder="e.g. Blue Bottle Coffee"
              autoComplete="off"
              maxLength={80}
            />
          </label>
          <label className="field field-amount">
            <span className="field-label">Amount</span>
            <span className="amount-wrap">
              <span>$</span>
              <input
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
                placeholder="0.00"
                inputMode="decimal"
                autoComplete="off"
              />
            </span>
          </label>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            <Icon name="plus" size={15} /> {busy ? "Saving…" : "Log spend"}
          </button>
        </form>
        <p className="muted" style={{ fontSize: 11, marginTop: 10 }}>
          Category is inferred automatically by the Transaction Agent. {roundUp.enabled ? `A spend of $4.35 saves ${money(65)}.` : "Turn round-ups on to start saving spare change."}
        </p>
      </Card>
    </div>
  );
}
