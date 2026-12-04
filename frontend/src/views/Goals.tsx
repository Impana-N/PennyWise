import { useState } from "react";
import { api, ApiError } from "../api";
import { Card, Chip, EmptyState, Field, Icon, Modal, Progress, StatCard } from "../components/ui";
import { dateLabel, daysUntil, money } from "../format";
import { useDashboard } from "../store";
import type { Goal } from "../types";

const EMOJIS = ["🎯", "🏝️", "🚗", "🏡", "💻", "🎓", "💍", "🛟", "🎸", "✈️", "🐣", "🧘"];

export default function Goals() {
  const { snapshot, apply, toast } = useDashboard();
  const [createOpen, setCreateOpen] = useState(false);
  const [contributeTo, setContributeTo] = useState<Goal | null>(null);
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);
  const [needsForce, setNeedsForce] = useState(false);
  const [form, setForm] = useState({
    name: "",
    target: "",
    emoji: "🎯",
    deadline: "",
    priority: "3",
    create_pocket: true,
  });

  if (!snapshot) return null;
  const { goals, summary } = snapshot;
  const active = goals.filter((goal) => goal.status === "active");
  const totalTarget = active.reduce((sum, goal) => sum + goal.target_cents, 0);
  const totalSaved = active.reduce((sum, goal) => sum + goal.saved_cents, 0);

  const openContribute = (goal: Goal) => {
    setContributeTo(goal);
    setAmount("");
    setNeedsForce(false);
  };

  const contribute = async (force = false) => {
    if (!contributeTo) return;
    const value = Number.parseFloat(amount);
    if (!Number.isFinite(value) || value <= 0) {
      toast("Enter an amount greater than zero.", "error");
      return;
    }
    setBusy(true);
    try {
      const result = await api.contributeGoal(contributeTo.id, { amount: value, force });
      apply(result.dashboard);
      toast(`${money(Math.round(value * 100))} added to ${result.goal.name}.`);
      setContributeTo(null);
      setNeedsForce(false);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setNeedsForce(true);
        toast(err.message, "error");
      } else {
        toast(err instanceof Error ? err.message : "Contribution failed", "error");
      }
    } finally {
      setBusy(false);
    }
  };

  const createGoal = async (event: React.FormEvent) => {
    event.preventDefault();
    const target = Number.parseFloat(form.target);
    if (!form.name.trim() || !Number.isFinite(target) || target <= 0) {
      toast("Give the goal a name and a target above zero.", "error");
      return;
    }
    setBusy(true);
    try {
      const result = await api.createGoal({
        name: form.name.trim(),
        target,
        emoji: form.emoji,
        deadline: form.deadline || null,
        priority: Number.parseInt(form.priority, 10) || 3,
        create_pocket: form.create_pocket,
      });
      apply(result.dashboard);
      toast(`Goal “${result.goal.name}” created${form.create_pocket ? " with a savings pocket" : ""}.`);
      setCreateOpen(false);
      setForm({ name: "", target: "", emoji: "🎯", deadline: "", priority: "3", create_pocket: true });
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create the goal", "error");
    } finally {
      setBusy(false);
    }
  };

  const removeGoal = async (goal: Goal) => {
    if (!window.confirm(`Delete “${goal.name}”? Its savings records stay in the ledger.`)) return;
    try {
      const result = await api.deleteGoal(goal.id);
      apply(result.dashboard);
      toast(`“${goal.name}” removed.`, "info");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not delete the goal", "error");
    }
  };

  const headroom = snapshot.affordability?.headroom_cents ?? summary.headroom_cents;

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Goals</h2>
          <p>
            The Savings Goal Agent prioritises by deadline and priority, then allocates every round-up
            to the goals that need it most.
          </p>
        </div>
        <div className="spacer">
          <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
            <Icon name="plus" size={15} /> New goal
          </button>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Active goals" value={active.length} hint={`${summary.goals_completed} completed`} icon="goals" tone="amber" />
        <StatCard label="Targets" value={money(totalTarget)} hint="Combined active targets" icon="target" />
        <StatCard label="Saved so far" value={money(totalSaved)} hint={`${totalTarget ? Math.round((totalSaved / totalTarget) * 100) : 0}% of targets`} icon="pockets" tone="mint" />
        <StatCard label="Safe headroom" value={money(headroom)} hint="Affordability ceiling this month" icon="wallet" tone="violet" />
      </div>

      {goals.length === 0 ? (
        <Card title="No goals yet">
          <EmptyState
            icon="target"
            title="Start with something worth saving for"
            text="Create a goal with a target and deadline. Pennywise will work out the monthly pace and route round-ups into it."
            action={
              <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
                Create your first goal
              </button>
            }
          />
        </Card>
      ) : (
        <div className="grid cols-3">
          {goals.map((goal) => {
            const days = daysUntil(goal.deadline);
            return (
              <article className="goal-card" key={goal.id}>
                <div className="goal-top">
                  <span className="goal-emoji">{goal.emoji}</span>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div className="goal-name">
                      {goal.name}
                      <Chip tone={goal.status === "completed" ? "mint" : "amber"}>
                        {goal.status === "completed" ? "Funded" : "Active"}
                      </Chip>
                    </div>
                    <div className="goal-sub">
                      {goal.pocket_name ? `Pocket · ${goal.pocket_name}` : "No pocket linked"} · priority {goal.priority}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="icon-btn"
                    onClick={() => void removeGoal(goal)}
                    aria-label={`Delete ${goal.name}`}
                  >
                    <Icon name="trash" size={15} />
                  </button>
                </div>

                <div>
                  <div className="goal-figures">
                    <strong>{money(goal.saved_cents)}</strong>
                    <span>of {money(goal.target_cents)}</span>
                  </div>
                  <div style={{ marginTop: 8 }}>
                    <Progress value={goal.progress_pct} tone={goal.status === "completed" ? "mint" : "amber"} />
                  </div>
                </div>

                <div className="goal-foot">
                  <div className="meta">
                    <span>{Math.round(goal.progress_pct)}% funded</span>
                    {goal.deadline && (
                      <span>
                        {days !== null && days >= 0 ? `${days} days left` : `${dateLabel(goal.deadline)}`}
                      </span>
                    )}
                    {goal.required_monthly_cents ? (
                      <span>{money(goal.required_monthly_cents)}/mo needed</span>
                    ) : null}
                  </div>
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    onClick={() => openContribute(goal)}
                    disabled={goal.status === "completed"}
                  >
                    Add money
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <Modal
        open={Boolean(contributeTo)}
        title={contributeTo ? `Add to ${contributeTo.name}` : "Add to goal"}
        subtitle={`Saved ${money(contributeTo?.saved_cents ?? 0)} of ${money(contributeTo?.target_cents ?? 0)} · safe headroom ${money(headroom)}`}
        onClose={() => setContributeTo(null)}
        footer={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setContributeTo(null)}>
              Cancel
            </button>
            <button
              type="button"
              className={`btn ${needsForce ? "btn-danger" : "btn-primary"}`}
              onClick={() => void contribute(needsForce)}
              disabled={busy}
            >
              {busy ? "Saving…" : needsForce ? "Contribute anyway" : "Contribute"}
            </button>
          </>
        }
      >
        <Field label="Amount" hint="This is a virtual ledger entry — no real money moves.">
          <span className="amount-wrap">
            <span>$</span>
            <input
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              placeholder="0.00"
              inputMode="decimal"
              autoFocus
            />
          </span>
        </Field>
        <div className="quick-amounts">
          {[5, 10, 25, 50].map((value) => (
            <button key={value} type="button" onClick={() => setAmount(String(value))}>
              ${value}
            </button>
          ))}
        </div>
        {needsForce && (
          <div className="error-card">
            <strong>That’s above your safe headroom</strong>
            <p>
              The affordability check protects your monthly buffer. You can override it, but the
              dashboard will record the lower headroom.
            </p>
          </div>
        )}
      </Modal>

      <Modal
        open={createOpen}
        title="New savings goal"
        subtitle="Targets, deadlines and priorities feed the Savings Goal Agent."
        onClose={() => setCreateOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setCreateOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="goal-form" className="btn btn-primary" disabled={busy}>
              {busy ? "Creating…" : "Create goal"}
            </button>
          </>
        }
      >
        <form id="goal-form" className="form-grid" onSubmit={createGoal}>
          <Field label="Goal name">
            <input
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              placeholder="Emergency fund"
              maxLength={80}
              autoFocus
            />
          </Field>
          <div className="form-row">
            <Field label="Target">
              <span className="amount-wrap">
                <span>$</span>
                <input
                  value={form.target}
                  onChange={(event) => setForm({ ...form, target: event.target.value })}
                  placeholder="1,000"
                  inputMode="decimal"
                />
              </span>
            </Field>
            <Field label="Deadline">
              <input
                type="date"
                value={form.deadline}
                onChange={(event) => setForm({ ...form, deadline: event.target.value })}
              />
            </Field>
          </div>
          <div className="form-row">
            <Field label="Priority" hint="1 is highest — round-ups land here first.">
              <select
                value={form.priority}
                onChange={(event) => setForm({ ...form, priority: event.target.value })}
              >
                {[1, 2, 3, 4, 5].map((value) => (
                  <option key={value} value={value}>
                    Priority {value}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Icon">
              <select value={form.emoji} onChange={(event) => setForm({ ...form, emoji: event.target.value })}>
                {EMOJIS.map((emoji) => (
                  <option key={emoji} value={emoji}>
                    {emoji}
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <label className="toggle" style={{ width: "fit-content" }}>
            <input
              type="checkbox"
              checked={form.create_pocket}
              onChange={(event) => setForm({ ...form, create_pocket: event.target.checked })}
              style={{ width: 15, height: 15 }}
            />
            <span style={{ fontSize: 12 }}>Create a matching savings pocket</span>
          </label>
        </form>
      </Modal>
    </div>
  );
}
