import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { Card, Chip, EmptyState, Field, Icon, Skeleton, StatCard } from "../components/ui";
import { dateLabel, money, timeLabel } from "../format";
import { useDashboard } from "../store";
import type { Transaction, TransactionList } from "../types";

const CATEGORIES = [
  "Groceries",
  "Dining",
  "Transport",
  "Shopping",
  "Entertainment",
  "Health",
  "Bills",
  "Travel",
  "Other",
];

export default function Transactions() {
  const { snapshot, apply, toast } = useDashboard();
  const [data, setData] = useState<TransactionList | null>(null);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [simulating, setSimulating] = useState(false);
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [chosenCategory, setChosenCategory] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const result = await api.transactions({ search, category, limit: 120 });
      setData(result);
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not load transactions", "error");
    } finally {
      setLoading(false);
    }
  }, [search, category, toast]);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), search ? 280 : 0);
    return () => window.clearTimeout(timer);
  }, [load, search]);

  const items: Transaction[] = useMemo(() => data?.items ?? [], [data]);
  const total = useMemo(
    () => items.reduce((sum, item) => sum + item.amount_cents, 0),
    [items],
  );
  const roundUps = useMemo(
    () => items.reduce((sum, item) => sum + item.round_up_cents, 0),
    [items],
  );

  const addTransaction = async (event: React.FormEvent) => {
    event.preventDefault();
    const value = Number.parseFloat(amount);
    if (!merchant.trim() || !Number.isFinite(value) || value <= 0) {
      toast("Enter a merchant and a positive amount.", "error");
      return;
    }
    setBusy(true);
    try {
      const result = await api.createTransaction({
        merchant: merchant.trim(),
        amount: value,
        category: chosenCategory || undefined,
      });
      apply(result.dashboard);
      toast(
        result.round_up?.amount_cents
          ? `${merchant.trim()} logged · ${money(result.round_up.amount_cents)} saved`
          : `${merchant.trim()} logged`,
      );
      setMerchant("");
      setAmount("");
      setChosenCategory("");
      await load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not log the transaction", "error");
    } finally {
      setBusy(false);
    }
  };

  const simulate = async () => {
    setSimulating(true);
    try {
      const result = await api.simulateTransactions(5);
      apply(result.dashboard);
      toast(`${result.created.length} realistic demo transactions added.`);
      await load();
    } catch (err) {
      toast(err instanceof Error ? err.message : "Simulation failed", "error");
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="stack">
      <div className="view-head">
        <div>
          <h2>Transactions</h2>
          <p>
            Every spend is categorised, rounded up and written to SQLite. Filters and search hit the
            API, not a cached copy.
          </p>
        </div>
        <div className="spacer">
          <button type="button" className="btn" onClick={() => void simulate()} disabled={simulating}>
            <Icon name="spark" size={15} /> {simulating ? "Simulating…" : "Simulate 5 spends"}
          </button>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Transactions" value={items.length} hint="Matching current filters" icon="transactions" />
        <StatCard label="Total spent" value={money(total)} hint="Across matched records" icon="wallet" tone="coral" />
        <StatCard label="Round-ups saved" value={money(roundUps)} hint="Spare change from these spends" icon="spark" tone="mint" />
        <StatCard
          label="Round-ups status"
          value={snapshot?.round_up.enabled ? "Active" : "Paused"}
          hint={snapshot ? `Nearest ${money(snapshot.round_up.nearest_cents)}` : ""}
          icon="pockets"
          tone="amber"
        />
      </div>

      <Card title="Add a transaction" subtitle="Leave the category on Auto and the Transaction Agent classifies it.">
        <form className="inline-form" onSubmit={addTransaction}>
          <Field label="Merchant">
            <input
              value={merchant}
              onChange={(event) => setMerchant(event.target.value)}
              placeholder="Trader Joe's"
              maxLength={80}
              autoComplete="off"
            />
          </Field>
          <Field label="Amount">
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
          </Field>
          <Field label="Category">
            <select value={chosenCategory} onChange={(event) => setChosenCategory(event.target.value)}>
              <option value="">Auto-detect</option>
              {CATEGORIES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </Field>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            <Icon name="plus" size={15} /> {busy ? "Saving…" : "Add"}
          </button>
        </form>
      </Card>

      <Card
        title="History"
        subtitle={`${items.length} record${items.length === 1 ? "" : "s"} · newest first`}
        action={
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <span className="amount-wrap" style={{ minWidth: 180 }}>
              <span style={{ left: 10 }}>
                <Icon name="search" size={13} />
              </span>
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search merchant or note"
                aria-label="Search transactions"
                style={{ paddingLeft: 30 }}
              />
            </span>
            <select
              value={category}
              onChange={(event) => setCategory(event.target.value)}
              aria-label="Filter by category"
              style={{ width: 150 }}
            >
              <option value="">All categories</option>
              {CATEGORIES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
        }
      >
        {loading ? (
          <Skeleton rows={5} />
        ) : items.length === 0 ? (
          <EmptyState
            icon="transactions"
            title="No matching transactions"
            text="Adjust the filters, or log a new spend above."
          />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Merchant</th>
                  <th>Category</th>
                  <th>Date</th>
                  <th className="right">Round-up</th>
                  <th className="right">Amount</th>
                </tr>
              </thead>
              <tbody>
                {items.map((tx) => (
                  <tr key={tx.id}>
                    <td>
                      <div className="cell-merchant">
                        <span className="merchant-mark" style={{ color: tx.color, borderColor: `${tx.color}44` }}>
                          {tx.merchant.slice(0, 2).toUpperCase()}
                        </span>
                        <div>
                          <div className="merchant-name">{tx.merchant}</div>
                          <div className="merchant-meta">
                            {tx.source === "demo" ? "Sample data" : tx.source === "simulated" ? "Simulated" : "Logged by you"}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <Chip tone="neutral">{tx.category}</Chip>
                    </td>
                    <td>
                      {dateLabel(tx.occurred_at)}
                      <div className="merchant-meta">{timeLabel(tx.occurred_at)}</div>
                    </td>
                    <td className="right">
                      {tx.round_up_cents > 0 ? (
                        <Chip tone="mint">+{money(tx.round_up_cents)}</Chip>
                      ) : (
                        <span className="muted">—</span>
                      )}
                    </td>
                    <td className="right strong">−{money(tx.amount_cents)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
