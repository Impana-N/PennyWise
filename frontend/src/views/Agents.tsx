import { useEffect, useState } from "react";
import { api } from "../api";
import { Card, Chip, Eyebrow, EmptyState, Icon, Skeleton } from "../components/ui";
import { dateLabel, humanise, timeLabel } from "../format";
import { useDashboard } from "../store";
import type { AgentRun } from "../types";

const AGENT_ICONS: Record<string, "transactions" | "chart" | "target" | "spark" | "wallet"> = {
  transaction: "transactions",
  spending: "chart",
  savings_goal: "target",
  behaviour: "spark",
  budget: "wallet",
};

export default function Agents() {
  const { snapshot, refresh, toast } = useDashboard();
  const [running, setRunning] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, { headline: string; engine: string }>>({});
  const [runs, setRuns] = useState<AgentRun[] | null>(null);

  const loadRuns = async () => {
    try {
      const data = await api.agentRuns(12);
      setRuns(data.items);
    } catch {
      setRuns([]);
    }
  };

  useEffect(() => {
    void loadRuns();
  }, []);

  if (!snapshot) return null;

  const run = async (key: string, name: string) => {
    setRunning(key);
    try {
      const data = await api.runAgent(key);
      const headline = String((data.result as { headline?: unknown }).headline ?? "Agent finished");
      const engine = String((data.result as { engine?: unknown }).engine ?? "rules");
      setResults((prev) => ({ ...prev, [key]: { headline, engine } }));
      setRuns(data.runs);
      await refresh();
      toast(`${name} finished: ${headline}`);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Agent run failed", "error");
    } finally {
      setRunning(null);
    }
  };

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Agent control room</h2>
          <p>
            The orchestrator runs all five specialists against one consistent snapshot. Each run is
            persisted, so you can inspect what every agent concluded and when.
          </p>
        </div>
        <div className="spacer">
          <button
            type="button"
            className="btn"
            onClick={() => {
              void loadRuns();
              void refresh();
            }}
          >
            <Icon name="refresh" size={15} /> Reload
          </button>
        </div>
      </div>

      <div className="grid cols-2">
        {snapshot.agents.map((agent) => {
          const result = results[agent.key];
          const busy = running === agent.key;
          return (
            <article className="agent-card" key={agent.key}>
              <div className="goal-top">
                <span className="goal-emoji" style={{ background: "rgba(245,182,66,0.14)", borderColor: "rgba(245,182,66,0.32)" }}>
                  <Icon name={AGENT_ICONS[agent.key] ?? "cpu"} size={19} />
                </span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="goal-name">
                    {agent.name}
                    <Chip tone={agent.engine === "llm" ? "violet" : "sky"}>{agent.engine === "llm" ? "AI" : "Rules"}</Chip>
                  </div>
                  <div className="goal-sub">{agent.description}</div>
                </div>
              </div>

              <div className="agent-headline">
                <Eyebrow>Latest headline</Eyebrow>
                <p>{result?.headline ?? agent.headline}</p>
              </div>

              <div className="goal-foot">
                <span className="meta">Status · {humanise(agent.status ?? "ready")}</span>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => void run(agent.key, agent.name)}
                  disabled={busy}
                >
                  {busy ? "Running…" : "Run agent"}
                </button>
              </div>
            </article>
          );
        })}
      </div>

      <Card
        title="Recent agent runs"
        subtitle="Persisted by the orchestrator — newest first."
        action={<Chip tone="neutral">{runs?.length ?? 0} runs</Chip>}
      >
        {runs === null ? (
          <Skeleton rows={4} />
        ) : runs.length === 0 ? (
          <EmptyState icon="cpu" title="No runs recorded yet" text="Run an agent above to create the first persisted record." />
        ) : (
          <div className="list">
            {runs.map((entry) => (
              <div className="list-row" key={entry.id}>
                <span className="merchant-mark">{entry.agent.slice(0, 2).toUpperCase()}</span>
                <div className="grow">
                  <div className="title">{entry.headline}</div>
                  <div className="meta">
                    {humanise(entry.agent)} · {entry.engine === "llm" ? "AI" : "rules"} · {dateLabel(entry.created_at)}{" "}
                    {timeLabel(entry.created_at)}
                  </div>
                </div>
                <Chip tone={entry.engine === "llm" ? "violet" : "sky"}>{entry.engine === "llm" ? "AI" : "Rules"}</Chip>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
