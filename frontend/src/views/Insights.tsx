import { useState } from "react";
import { api } from "../api";
import { Card, Chip, Eyebrow, Icon, Progress, Ring, SeverityChip, StatCard } from "../components/ui";
import { money, pct, ratioPct } from "../format";
import { useDashboard } from "../store";

export default function Insights() {
  const { snapshot, apply, toast } = useDashboard();
  const [busy, setBusy] = useState(false);

  if (!snapshot) return null;
  const { insights, behaviour, budget, spending, ai, summary, transaction_agent: txAgent } = snapshot;

  const refreshBrief = async () => {
    setBusy(true);
    try {
      const result = await api.refreshAi();
      apply(result.dashboard);
      toast(
        result.configured
          ? "AI brief regenerated with the configured model."
          : "Brief regenerated with the deterministic rules engine (no AI key configured).",
        result.configured ? "success" : "info",
      );
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not refresh the brief", "error");
    } finally {
      setBusy(false);
    }
  };

  const forecast = spending.forecast;
  const budgetPace = budget.pace_ratio ?? 0;

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Insights</h2>
          <p>
            The Spending Intelligence, Financial Behaviour and Smart Budget agents each contribute to
            this view through the orchestrator — the same snapshot that powers your dashboard.
          </p>
        </div>
        <div className="spacer">
          <button type="button" className="btn" onClick={() => void refreshBrief()} disabled={busy}>
            <Icon name="spark" size={15} /> {busy ? "Thinking…" : "Refresh AI brief"}
          </button>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Behaviour score" value={`${Math.round(behaviour.score)}/100`} hint={behaviour.band ?? "Composite financial habit score"} icon="chart" tone="violet" />
        <StatCard label="Spent this month" value={money(summary.spent_this_month_cents)} hint={`${money(txAgent.totals.month_count ? txAgent.totals.month_amount_cents : 0)} across ${txAgent.totals.month_count} spends`} icon="transactions" tone="coral" />
        <StatCard label="Projected month" value={money(forecast?.projected_spend_cents ?? 0)} hint={forecast?.daily_average_cents ? `${money(forecast.daily_average_cents)}/day average` : "Based on month to date"} icon="chart" tone="amber" />
        <StatCard label="Budget used" value={ratioPct(budgetPace)} hint={`${money(budget.total_spent_cents)} of ${money(budget.total_budget_cents)}`} icon="wallet" tone="mint" />
      </div>

      <div className="ai-brief">
        <div className="ai-head">
          <span className="ai-orb">
            <Icon name="spark" size={15} />
          </span>
          <div style={{ flex: 1, minWidth: 0 }}>
            <Eyebrow>Orchestrated brief</Eyebrow>
            <strong style={{ fontSize: 13 }}>{ai.headline}</strong>
          </div>
          <Chip tone={ai.engine === "llm" ? "violet" : "sky"}>{ai.engine === "llm" ? `AI · ${ai.model ?? "model"}` : "Rules engine"}</Chip>
        </div>
        <p className="brief">{ai.brief}</p>
        {!!ai.actions?.length && (
          <ul className="ai-actions">
            {ai.actions.map((action, index) => {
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
        {ai.error && (
          <p className="muted" style={{ fontSize: 11, marginTop: 10 }}>
            AI provider note: {ai.error}
          </p>
        )}
      </div>

      <div className="split">
        <Card title="Spending signals" subtitle={spending.headline ?? "Detected patterns and anomalies"}>
          {insights.length === 0 ? (
            <p className="muted" style={{ fontSize: 12 }}>No anomalies detected this month.</p>
          ) : (
            <div className="grid cols-2">
              {insights.map((insight, index) => (
                <div className={`insight ${insight.severity}`.trim()} key={insight.id ?? `${insight.title}-${index}`}>
                  <div className="insight-top">
                    <SeverityChip severity={insight.severity} />
                    <strong>{insight.title}</strong>
                  </div>
                  <p>{insight.detail ?? insight.message}</p>
                  {typeof insight.amount_cents === "number" && insight.amount_cents !== 0 && (
                    <span className="muted" style={{ fontSize: 11 }}>{money(insight.amount_cents)}</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title="Financial behaviour" subtitle={behaviour.headline ?? "Habit scoring and coaching"}>
          <div style={{ display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap" }}>
            <Ring value={behaviour.score} label="score" sub={behaviour.band} size={118} />
            <div style={{ flex: 1, minWidth: 140 }}>
              <Eyebrow>Recommendations</Eyebrow>
              <ul className="ai-actions" style={{ marginTop: 8 }}>
                {(behaviour.recommendations ?? []).slice(0, 4).map((rec, index) => (
                  <li key={`${rec.title}-${index}`}>
                    <Icon name="check" size={13} />
                    <span>
                      <strong style={{ color: "var(--text)", fontWeight: 600 }}>{rec.title}</strong>
                      {rec.detail || rec.message ? ` — ${rec.detail ?? rec.message}` : ""}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Card>
      </div>

      <Card
        title="Smart budget"
        subtitle={budget.headline ?? "Envelope budgets derived from your income and spending history"}
        action={<Chip tone={budgetPace > 1 ? "coral" : "mint"}>{ratioPct(budgetPace)} of plan</Chip>}
      >
        <div className="grid cols-2">
          {(budget.categories ?? []).map((row) => {
            const used = row.ratio ?? (row.budget_cents ? row.spent_cents / row.budget_cents : 0);
            const over = row.remaining_cents < 0;
            return (
              <div className="budget-row" key={row.category}>
                <div className="budget-line">
                  <span className="dot" style={{ color: row.color ?? "var(--amber)" }} />
                  <strong>{row.category}</strong>
                  {row.group && <Chip tone="neutral">{row.group}</Chip>}
                  <span className="amount">
                    <b>{money(row.spent_cents)}</b> / {money(row.budget_cents)}
                  </span>
                </div>
                <Progress value={used * 100} tone={over ? "coral" : used > 0.85 ? "amber" : "mint"} />
                <div className="budget-line" style={{ fontSize: 10.5 }}>
                  <span className="muted">{pct(used * 100)} used</span>
                  <span className="amount" style={{ color: over ? "var(--coral)" : "var(--muted)" }}>
                    {over ? `${money(Math.abs(row.remaining_cents))} over` : `${money(row.remaining_cents)} left`}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </Card>

      <div className="grid cols-2">
        <Card title="Top merchants" subtitle="Where the money actually goes">
          <div className="list">
            {(spending.top_merchants ?? []).slice(0, 6).map((merchant) => (
              <div className="list-row" key={merchant.merchant}>
                <span className="merchant-mark">{merchant.merchant.slice(0, 2).toUpperCase()}</span>
                <div className="grow">
                  <div className="title">{merchant.merchant}</div>
                  <div className="meta">{merchant.count} visits{merchant.category ? ` · ${merchant.category}` : ""}</div>
                </div>
                <span className="amount">{money(merchant.total_cents)}</span>
              </div>
            ))}
            {(spending.top_merchants ?? []).length === 0 && <p className="muted" style={{ fontSize: 12 }}>No merchant history yet.</p>}
          </div>
        </Card>

        <Card title="Category mix" subtitle="Share of this month's spend">
          <div className="list">
            {(txAgent.categories ?? []).slice(0, 6).map((slice) => (
              <div className="list-row" key={slice.category}>
                <span className="dot" style={{ color: slice.color ?? "var(--amber)" }} />
                <div className="grow">
                  <div className="title">{slice.category}</div>
                  <Progress value={(slice.share ?? 0) * 100} tone="amber" />
                </div>
                <span className="amount">{ratioPct(slice.share ?? 0, 0)}</span>
                <span className="muted" style={{ fontSize: 11, minWidth: 66, textAlign: "right" }}>{money(slice.total_cents)}</span>
              </div>
            ))}
            {(txAgent.categories ?? []).length === 0 && <p className="muted" style={{ fontSize: 12 }}>Nothing categorised yet.</p>}
          </div>
        </Card>
      </div>
    </div>
  );
}
