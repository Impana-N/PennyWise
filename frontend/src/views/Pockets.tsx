import { useState } from "react";
import { api } from "../api";
import { Card, Chip, EmptyState, Field, Icon, Modal, StatCard } from "../components/ui";
import { dateLabel, humanise, money, timeLabel } from "../format";
import { useDashboard } from "../store";
import type { Pocket } from "../types";

const COLORS = ["#f5b642", "#4ade9b", "#58c4f0", "#a78bfa", "#ff7a6b", "#e879c7"];

export default function Pockets() {
  const { snapshot, apply, toast } = useDashboard();
  const [createOpen, setCreateOpen] = useState(false);
  const [mode, setMode] = useState<"deposit" | "withdraw">("deposit");
  const [target, setTarget] = useState<Pocket | null>(null);
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: "", emoji: "💰", color: COLORS[0] });

  if (!snapshot) return null;
  const { pockets, ledger, summary } = snapshot;
  const credited = ledger.filter((record) => record.amount_cents > 0).reduce((sum, record) => sum + record.amount_cents, 0);
  const debited = ledger.filter((record) => record.amount_cents < 0).reduce((sum, record) => sum + record.amount_cents, 0);

  const openMove = (pocket: Pocket, nextMode: "deposit" | "withdraw") => {
    setTarget(pocket);
    setMode(nextMode);
    setAmount("");
  };

  const move = async () => {
    if (!target) return;
    const value = Number.parseFloat(amount);
    if (!Number.isFinite(value) || value <= 0) {
      toast("Enter an amount greater than zero.", "error");
      return;
    }
    setBusy(true);
    try {
      const result =
        mode === "deposit"
          ? await api.deposit(target.id, { amount: value })
          : await api.withdraw(target.id, { amount: value });
      apply(result.dashboard);
      toast(`${mode === "deposit" ? "Added" : "Withdrew"} ${money(Math.round(value * 100))} ${mode === "deposit" ? "to" : "from"} ${target.name}.`);
      setTarget(null);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Ledger update failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const createPocket = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!form.name.trim()) {
      toast("Give the pocket a name.", "error");
      return;
    }
    setBusy(true);
    try {
      const result = await api.createPocket({ name: form.name.trim(), emoji: form.emoji, color: form.color });
      apply(result.dashboard);
      toast(`Pocket “${result.pocket.name}” created.`);
      setCreateOpen(false);
      setForm({ name: "", emoji: "💰", color: COLORS[0] });
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not create the pocket", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Savings pockets</h2>
          <p>
            Pockets are the virtual accounts behind your goals. Every deposit and withdrawal writes a
            double-entry savings record so the ledger always reconciles.
          </p>
        </div>
        <div className="spacer">
          <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
            <Icon name="plus" size={15} /> New pocket
          </button>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Pockets" value={pockets.length} hint={`${pockets.filter((p) => p.is_primary).length} primary`} icon="pockets" />
        <StatCard label="Total balance" value={money(summary.saved_total_cents)} hint="Sum of every pocket" icon="wallet" tone="mint" />
        <StatCard label="Credited" value={money(credited)} hint="Deposits & round-ups" icon="arrowUp" tone="amber" />
        <StatCard label="Debited" value={money(Math.abs(debited))} hint="Withdrawals from the ledger" icon="arrowDown" tone="coral" />
      </div>

      {pockets.length === 0 ? (
        <Card title="No pockets yet">
          <EmptyState
            icon="pockets"
            title="Create your first pocket"
            text="A pocket holds a balance independently of your goals, or backs a goal one-to-one."
            action={
              <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
                Create pocket
              </button>
            }
          />
        </Card>
      ) : (
        <div className="grid cols-3">
          {pockets.map((pocket) => (
            <article className="goal-card" key={pocket.id}>
              <div className="goal-top">
                <span className="goal-emoji" style={{ background: `${pocket.color}1f`, borderColor: `${pocket.color}44` }}>
                  {pocket.emoji}
                </span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="goal-name">
                    {pocket.name}
                    {pocket.is_primary && <Chip tone="amber">Primary</Chip>}
                  </div>
                  <div className="goal-sub">
                    {pocket.goal_id ? `Backs goal #${pocket.goal_id}` : "Standalone pocket"}
                  </div>
                </div>
              </div>
              <div className="goal-figures">
                <strong>{money(pocket.balance_cents)}</strong>
                <span>available</span>
              </div>
              <div className="goal-foot">
                <span className="meta">Opened {dateLabel(pocket.created_at)}</span>
                <div style={{ display: "flex", gap: 6 }}>
                  <button type="button" className="btn btn-sm" onClick={() => openMove(pocket, "deposit")}>
                    Deposit
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm btn-ghost"
                    onClick={() => openMove(pocket, "withdraw")}
                    disabled={pocket.balance_cents <= 0}
                  >
                    Withdraw
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <Card title="Savings ledger" subtitle="Newest first — every entry is persisted in SQLite.">
        {ledger.length === 0 ? (
          <EmptyState icon="wallet" title="The ledger is empty" text="Log a spend with round-ups on, or deposit into a pocket." />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Entry</th>
                  <th>Type</th>
                  <th>When</th>
                  <th className="right">Amount</th>
                </tr>
              </thead>
              <tbody>
                {ledger.slice(0, 40).map((record) => (
                  <tr key={record.id}>
                    <td>
                      <div className="merchant-name">{record.description}</div>
                      <div className="merchant-meta">
                        {record.pocket_id ? `Pocket #${record.pocket_id}` : "Unassigned"}
                        {record.goal_id ? ` · Goal #${record.goal_id}` : ""}
                        {record.transaction_id ? ` · Tx #${record.transaction_id}` : ""}
                      </div>
                    </td>
                    <td>
                      <Chip tone={record.amount_cents >= 0 ? "mint" : "coral"}>{humanise(record.kind)}</Chip>
                    </td>
                    <td>
                      {dateLabel(record.created_at)}
                      <div className="merchant-meta">{timeLabel(record.created_at)}</div>
                    </td>
                    <td className={`right strong ${record.amount_cents >= 0 ? "" : ""}`} style={{ color: record.amount_cents >= 0 ? "#8ff0c3" : "#ffa79b" }}>
                      {record.amount_cents >= 0 ? "+" : "−"}
                      {money(Math.abs(record.amount_cents))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal
        open={Boolean(target)}
        title={target ? `${mode === "deposit" ? "Deposit into" : "Withdraw from"} ${target.name}` : ""}
        subtitle={target ? `Balance ${money(target.balance_cents)} · virtual ledger only` : undefined}
        onClose={() => setTarget(null)}
        footer={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setTarget(null)}>
              Cancel
            </button>
            <button type="button" className={`btn ${mode === "deposit" ? "btn-primary" : "btn-danger"}`} onClick={() => void move()} disabled={busy}>
              {busy ? "Updating…" : mode === "deposit" ? "Deposit" : "Withdraw"}
            </button>
          </>
        }
      >
        <Field
          label="Amount"
          hint={mode === "deposit" ? "Moves virtual money into the pocket and records a savings entry." : "Moves virtual money out of the pocket and records a withdrawal."}
        >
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
          {[10, 25, 50, 100].map((value) => (
            <button key={value} type="button" onClick={() => setAmount(String(value))}>
              ${value}
            </button>
          ))}
        </div>
      </Modal>

      <Modal
        open={createOpen}
        title="New savings pocket"
        subtitle="Pockets are independent of goals unless you link them."
        onClose={() => setCreateOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-ghost" onClick={() => setCreateOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="pocket-form" className="btn btn-primary" disabled={busy}>
              {busy ? "Creating…" : "Create pocket"}
            </button>
          </>
        }
      >
        <form id="pocket-form" className="form-grid" onSubmit={createPocket}>
          <Field label="Pocket name">
            <input
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              placeholder="Holiday fund"
              maxLength={80}
              autoFocus
            />
          </Field>
          <div className="form-row">
            <Field label="Icon">
              <select value={form.emoji} onChange={(event) => setForm({ ...form, emoji: event.target.value })}>
                {["💰", "🏖️", "🚀", "🐖", "🎁", "🛟", "🏠", "📈"].map((emoji) => (
                  <option key={emoji} value={emoji}>
                    {emoji}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Accent">
              <select value={form.color} onChange={(event) => setForm({ ...form, color: event.target.value })}>
                {COLORS.map((color) => (
                  <option key={color} value={color}>
                    {color}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </form>
      </Modal>
    </div>
  );
}
