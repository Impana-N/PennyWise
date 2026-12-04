import { useState } from "react";
import { api } from "./api";
import { Icon, type IconName } from "./components/ui";
import { useDashboard } from "./store";
import type { ViewKey } from "./types";
import Dashboard from "./views/Dashboard";
import Transactions from "./views/Transactions";
import Goals from "./views/Goals";
import Pockets from "./views/Pockets";
import Insights from "./views/Insights";
import Reports from "./views/Reports";
import Agents from "./views/Agents";

const NAV: { key: ViewKey; label: string; icon: IconName; hint: string }[] = [
  { key: "dashboard", label: "Overview", icon: "dashboard", hint: "Your money at a glance" },
  { key: "transactions", label: "Transactions", icon: "transactions", hint: "Every spend, rounded up" },
  { key: "goals", label: "Goals", icon: "goals", hint: "Save towards what matters" },
  { key: "pockets", label: "Pockets", icon: "pockets", hint: "Your virtual savings ledger" },
  { key: "insights", label: "Insights", icon: "insights", hint: "What your spending is telling you" },
  { key: "reports", label: "Reports", icon: "reports", hint: "Monthly statements and trends" },
  { key: "agents", label: "Agents", icon: "agents", hint: "Five specialists, one orchestrator" },
];

export default function App() {
  const { snapshot, loading, error, refresh, apply, toast, toasts, dismiss } = useDashboard();
  const [view, setView] = useState<ViewKey>("dashboard");
  const [busy, setBusy] = useState(false);
  const meta = NAV.find((item) => item.key === view) ?? NAV[0];

  const toggleRoundUps = async () => {
    if (!snapshot || busy) return;
    setBusy(true);
    const next = !snapshot.round_up.enabled;
    try {
      const result = await api.updateSession({ round_ups_enabled: next });
      apply(result.dashboard);
      toast(next ? "Round-ups are on — small spends now grow savings." : "Round-ups paused.", next ? "success" : "info");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Could not update round-ups", "error");
    } finally {
      setBusy(false);
    }
  };

  const resetDemo = async () => {
    if (busy) return;
    if (!window.confirm("Reset the demo ledger? This clears all transactions, goals and savings records and reseeds sample data.")) {
      return;
    }
    setBusy(true);
    try {
      const result = await api.resetDemo();
      apply(result.dashboard);
      toast("Demo ledger reset with fresh sample data.");
    } catch (err) {
      toast(err instanceof Error ? err.message : "Reset failed", "error");
    } finally {
      setBusy(false);
    }
  };

  if (loading && !snapshot) {
    return (
      <div className="splash">
        <div className="splash-inner">
          <div className="brand-mark">P</div>
          <h1>Pennywise</h1>
          <p>Small spends. Smarter savings.</p>
          <div className="skeleton" style={{ width: 220 }}>
            <span />
            <span />
            <span />
          </div>
        </div>
      </div>
    );
  }

  if (!snapshot) {
    return (
      <div className="splash">
        <div className="splash-inner">
          <div className="brand-mark">P</div>
          <h1>Pennywise</h1>
          <div className="error-card">
            <strong>We couldn’t load your dashboard</strong>
            <p>{error ?? "The Pennywise API did not respond. Start the backend and try again."}</p>
            <button type="button" className="btn btn-primary" onClick={() => void refresh()}>
              <Icon name="refresh" size={15} /> Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">P</div>
          <div className="brand-copy">
            <strong>Pennywise</strong>
            <span>Small spends · smarter savings</span>
          </div>
        </div>

        <nav className="nav" aria-label="Primary">
          <p className="nav-label">Workspace</p>
          {NAV.map((item) => (
            <button
              key={item.key}
              type="button"
              className={`nav-item ${view === item.key ? "active" : ""}`.trim()}
              onClick={() => setView(item.key)}
              aria-current={view === item.key ? "page" : undefined}
            >
              <Icon name={item.icon} size={17} />
              {item.label}
              {item.key === "goals" && snapshot.summary.goals_active > 0 && (
                <em>{snapshot.summary.goals_active}</em>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="ledger-note">
            <strong>
              <span className="dot" /> Virtual ledger
            </strong>
            <p>
              Pennywise never moves real money or connects to a bank. Every balance here is a
              simulated savings record stored in your own database.
            </p>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => void resetDemo()} disabled={busy}>
            <Icon name="refresh" size={14} /> Reset demo data
          </button>
        </div>
      </aside>

      <div className="main">
        <header className="topbar">
          <div className="topbar-titles">
            <h1>{meta.label}</h1>
            <p>{meta.hint}</p>
          </div>
          <div className="topbar-actions">
            <button
              type="button"
              className={`toggle ${snapshot.round_up.enabled ? "on" : ""}`.trim()}
              onClick={() => void toggleRoundUps()}
              disabled={busy}
              aria-pressed={snapshot.round_up.enabled}
              title="Toggle round-up savings"
            >
              <span className="switch" />
              <span className="label">Round-ups</span>
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={() => {
                void refresh();
                toast("Dashboard refreshed", "info");
              }}
              aria-label="Refresh dashboard"
              title="Refresh"
            >
              <Icon name="refresh" size={17} />
            </button>
            <div className="avatar" title={`${snapshot.user.name} · ${snapshot.user.email}`}>
              {snapshot.user.initials}
            </div>
          </div>
        </header>

        <main className="content" key={view}>
          {view === "dashboard" && <Dashboard goTo={setView} />}
          {view === "transactions" && <Transactions />}
          {view === "goals" && <Goals />}
          {view === "pockets" && <Pockets />}
          {view === "insights" && <Insights />}
          {view === "reports" && <Reports />}
          {view === "agents" && <Agents />}
        </main>
      </div>

      <div className="toaster" role="status" aria-live="polite">
        {toasts.map((item) => (
          <div key={item.id} className={`toast toast-${item.kind}`}>
            <Icon
              name={item.kind === "error" ? "alert" : item.kind === "info" ? "info" : "check"}
              size={16}
            />
            <span>{item.message}</span>
            <button type="button" onClick={() => dismiss(item.id)} aria-label="Dismiss notification">
              <Icon name="close" size={13} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
