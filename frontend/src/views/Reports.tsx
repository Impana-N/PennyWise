import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { Bars, Card, Chip, Donut, EmptyState, Icon, Progress, Skeleton, StatCard } from "../components/ui";
import { money, monthLabel, pct, ratioPct, signedMoney } from "../format";
import { useDashboard } from "../store";
import type { Report } from "../types";

export default function Reports() {
  const { toast } = useDashboard();
  const [months, setMonths] = useState<string[]>([]);
  const [month, setMonth] = useState<string>("");
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(
    async (target?: string) => {
      setLoading(true);
      try {
        const data = await api.report(target);
        setReport(data);
        setMonth(data.month);
      } catch (err) {
        toast(err instanceof Error ? err.message : "Could not load the report", "error");
      } finally {
        setLoading(false);
      }
    },
    [toast],
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const data = await api.reportMonths();
        if (cancelled) return;
        setMonths(data.months);
        await load(data.current);
      } catch (err) {
        if (!cancelled) {
          setLoading(false);
          toast(err instanceof Error ? err.message : "Could not load report months", "error");
        }
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const exportJson = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `pennywise-${report.month}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    toast("Report exported as JSON.", "info");
  };

  const previous = report?.comparison.previous_spent_cents ?? 0;
  const change = report?.comparison.change_cents ?? 0;
  const changePct = previous > 0 ? (change / previous) * 100 : 0;
  const over = change > 0;

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Monthly reports</h2>
          <p>
            Every figure is computed from persisted transactions and savings records — spending, savings
            rate, category mix, budget performance and the agents' written commentary.
          </p>
        </div>
        <div className="spacer" style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <select
            className="select"
            value={month}
            onChange={(event) => void load(event.target.value)}
            aria-label="Report month"
          >
            {(months.length ? months : month ? [month] : []).map((value) => (
              <option key={value} value={value}>
                {monthLabel(value)}
              </option>
            ))}
          </select>
          <button type="button" className="btn" onClick={() => void load(month)} disabled={loading}>
            <Icon name="refresh" size={15} /> Refresh
          </button>
          <button type="button" className="btn btn-primary" onClick={exportJson} disabled={!report}>
            <Icon name="reports" size={15} /> Export
          </button>
        </div>
      </div>

      {loading && !report ? (
        <Card title="Building report">
          <Skeleton rows={5} />
        </Card>
      ) : !report ? (
        <Card title="No report available">
          <EmptyState icon="reports" title="Nothing to report yet" text="Log a transaction and the monthly report appears here." />
        </Card>
      ) : (
        <>
          <div className="stat-grid">
            <StatCard label="Spent" value={money(report.totals.spent_cents)} hint={`${report.totals.transactions} transactions`} icon="transactions" tone="coral" />
            <StatCard label="Saved" value={money(report.totals.saved_cents)} hint={`${money(report.totals.roundups_cents)} from round-ups`} icon="pockets" tone="mint" />
            <StatCard label="Savings rate" value={ratioPct(report.totals.savings_rate)} hint={`Income ${money(report.totals.income_cents)}`} icon="chart" tone="violet" />
            <StatCard
              label="vs previous month"
              value={signedMoney(change)}
              hint={`${over ? "+" : ""}${pct(changePct)} · ${money(previous)} in ${monthLabel(report.comparison.previous_month)}`}
              icon={over ? "arrowUp" : "arrowDown"}
              tone={over ? "amber" : "mint"}
            />
          </div>

          <div className="split">
            <Card
              title="Category mix"
              subtitle={`${monthLabel(report.month)} · ${report.period.start} → ${report.period.end}`}
              action={<Chip tone="amber">{money(report.totals.spent_cents)}</Chip>}
            >
              {report.categories.length ? (
                <Donut slices={report.categories} total={report.totals.spent_cents} />
              ) : (
                <EmptyState icon="chart" title="No spending this month" text="Nothing was logged in this period." />
              )}
            </Card>

            <Card title="Daily rhythm" subtitle="Spend by day across the month">
              {report.daily.length ? (
                <Bars points={report.daily} />
              ) : (
                <EmptyState icon="chart" title="No daily data" text="Log a transaction to populate the chart." />
              )}
            </Card>
          </div>

          <div className="split">
            <Card title="Top merchants" subtitle="Ranked by total spend">
              <div className="table-wrap">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Merchant</th>
                      <th>Visits</th>
                      <th className="right">Spend</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.top_merchants.slice(0, 8).map((merchant) => (
                      <tr key={merchant.merchant}>
                        <td>
                          <div className="merchant-name">{merchant.merchant}</div>
                          {merchant.category && <div className="merchant-meta">{merchant.category}</div>}
                        </td>
                        <td>{merchant.count}</td>
                        <td className="right strong">{money(merchant.total_cents)}</td>
                      </tr>
                    ))}
                    {report.top_merchants.length === 0 && (
                      <tr>
                        <td colSpan={3} className="muted">
                          No merchant activity.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card title="Budget performance" subtitle={report.budget.headline ?? "Envelope plan for the month"}>
              <div className="stack-sm">
                {report.budget.categories.slice(0, 8).map((row) => {
                  const used = row.ratio ?? (row.budget_cents ? row.spent_cents / row.budget_cents : 0);
                  const isOver = row.remaining_cents < 0;
                  return (
                    <div key={row.category}>
                      <div className="budget-line">
                        <span className="dot" style={{ color: row.color ?? "var(--amber)" }} />
                        <strong>{row.category}</strong>
                        <span className="amount">
                          <b>{money(row.spent_cents)}</b> / {money(row.budget_cents)}
                        </span>
                      </div>
                      <Progress value={used * 100} tone={isOver ? "coral" : used > 0.85 ? "amber" : "mint"} />
                    </div>
                  );
                })}
                {report.budget.categories.length === 0 && <p className="muted" style={{ fontSize: 12 }}>No budget rows.</p>}
              </div>
            </Card>
          </div>

          <div className="grid cols-2">
            <Card title="Behaviour review" subtitle={report.behaviour.headline ?? "Financial Behaviour Agent"}>
              <div className="score-row">
                <div className="score-big">{Math.round(report.behaviour.score)}</div>
                <div>
                  <Chip tone="violet">{report.behaviour.band ?? "Composite score"}</Chip>
                  <p className="muted" style={{ fontSize: 11.5, marginTop: 8 }}>
                    Savings rate {ratioPct(report.totals.savings_rate)} · net {signedMoney(report.totals.net_cents)}
                  </p>
                </div>
              </div>
              <ul className="ai-actions" style={{ marginTop: 14 }}>
                {report.behaviour.recommendations.slice(0, 3).map((rec, index) => (
                  <li key={`${rec.title}-${index}`}>
                    <Icon name="check" size={13} />
                    <span>{rec.title}{rec.detail ? ` — ${rec.detail}` : ""}</span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card title="Agent commentary" subtitle="Spending Intelligence · Savings Goal · Orchestrator">
              <div className="ai-brief" style={{ margin: 0 }}>
                <div className="ai-head">
                  <span className="ai-orb">
                    <Icon name="spark" size={15} />
                  </span>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <strong style={{ fontSize: 13 }}>{report.ai.headline}</strong>
                    <p className="muted" style={{ fontSize: 11 }}>
                      {report.ai.engine === "llm" ? `AI · ${report.ai.model ?? "model"}` : "Rules engine"}
                    </p>
                  </div>
                </div>
                <p className="brief">{report.ai.brief}</p>
                {report.savings_goal.headline && (
                  <p className="muted" style={{ fontSize: 11.5, marginTop: 8 }}>
                    {report.savings_goal.headline}
                  </p>
                )}
                {report.spending.headline && (
                  <p className="muted" style={{ fontSize: 11.5, marginTop: 4 }}>
                    {report.spending.headline}
                  </p>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
