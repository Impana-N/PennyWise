/** Small presentational building blocks shared across views. */

import { useEffect, type ReactNode } from "react";
import { money, pct, ratioPct } from "../format";
import type { CategorySlice, DailyPoint } from "../types";

/* ------------------------------------------------------------------ icons */

export type IconName =
  | "dashboard"
  | "transactions"
  | "goals"
  | "pockets"
  | "insights"
  | "reports"
  | "agents"
  | "plus"
  | "arrowUp"
  | "arrowDown"
  | "refresh"
  | "close"
  | "check"
  | "spark"
  | "target"
  | "wallet"
  | "chart"
  | "cpu"
  | "trash"
  | "search"
  | "alert"
  | "info"
  | "menu";

const PATHS: Record<IconName, ReactNode> = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7.5" height="8.5" rx="2" />
      <rect x="13.5" y="3" width="7.5" height="5.5" rx="2" />
      <rect x="3" y="15" width="7.5" height="6" rx="2" />
      <rect x="13.5" y="11.5" width="7.5" height="9.5" rx="2" />
    </>
  ),
  transactions: (
    <>
      <path d="M4 8h13l-3-3" />
      <path d="M20 16H7l3 3" />
    </>
  ),
  goals: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <circle cx="12" cy="12" r="4.5" />
      <circle cx="12" cy="12" r="0.8" />
    </>
  ),
  pockets: (
    <>
      <path d="M4 8.5A2.5 2.5 0 0 1 6.5 6H18a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H6.5A2.5 2.5 0 0 1 4 16.5Z" />
      <path d="M4 9.5h16" />
      <circle cx="16.5" cy="14" r="1" />
    </>
  ),
  insights: (
    <>
      <path d="M12 3v2.5M12 18.5V21M4.5 12H2M22 12h-2.5M6.7 6.7 5 5M19 19l-1.7-1.7M6.7 17.3 5 19M19 5l-1.7 1.7" />
      <circle cx="12" cy="12" r="4" />
    </>
  ),
  reports: (
    <>
      <path d="M4 20h16" />
      <path d="M7 20V11M12 20V5M17 20v-6" />
    </>
  ),
  agents: (
    <>
      <rect x="6.5" y="6.5" width="11" height="11" rx="3" />
      <path d="M12 3v3.5M12 17.5V21M3 12h3.5M17.5 12H21" />
      <circle cx="10.2" cy="11" r="0.9" />
      <circle cx="13.8" cy="11" r="0.9" />
    </>
  ),
  plus: <path d="M12 5v14M5 12h14" />,
  arrowUp: <path d="M12 19V5M6 11l6-6 6 6" />,
  arrowDown: <path d="M12 5v14M18 13l-6 6-6-6" />,
  refresh: (
    <>
      <path d="M20 12a8 8 0 1 1-2.6-5.9" />
      <path d="M20 4v4.5h-4.5" />
    </>
  ),
  close: <path d="M6 6l12 12M18 6 6 18" />,
  check: <path d="M4.5 12.5l5 5 10-11" />,
  spark: (
    <>
      <path d="M12 3.5l1.9 5.1 5.1 1.9-5.1 1.9L12 17.5l-1.9-5.1L5 10.5l5.1-1.9Z" />
      <path d="M18.5 16.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8Z" />
    </>
  ),
  target: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <circle cx="12" cy="12" r="4" />
      <path d="M12 3.5V1.5M12 22.5v-2" />
    </>
  ),
  wallet: (
    <>
      <path d="M3.5 8.5A2.5 2.5 0 0 1 6 6h11.5A2.5 2.5 0 0 1 20 8.5v8A2.5 2.5 0 0 1 17.5 19H6a2.5 2.5 0 0 1-2.5-2.5Z" />
      <path d="M16.5 12.5h.01" />
      <path d="M3.5 10h17" />
    </>
  ),
  chart: (
    <>
      <path d="M3.5 17.5 9 11l4 3.5 7-8" />
      <path d="M15 6.5h5v5" />
    </>
  ),
  cpu: (
    <>
      <rect x="7" y="7" width="10" height="10" rx="2" />
      <path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4" />
    </>
  ),
  trash: (
    <>
      <path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.8 12.2A1.8 1.8 0 0 0 9.1 21h5.8a1.8 1.8 0 0 0 1.8-1.8L17.5 7" />
      <path d="M10.5 11v6M13.5 11v6" />
    </>
  ),
  search: (
    <>
      <circle cx="11" cy="11" r="6.5" />
      <path d="M16 16l4.5 4.5" />
    </>
  ),
  alert: (
    <>
      <path d="M12 4.5 21 20H3Z" />
      <path d="M12 10v4.5M12 17.2v.1" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 11v5.5M12 7.8v.1" />
    </>
  ),
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
};

export function Icon({
  name,
  size = 18,
  className = "",
}: {
  name: IconName;
  size?: number;
  className?: string;
}) {
  return (
    <svg
      className={`icon ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.7}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {PATHS[name]}
    </svg>
  );
}

/* ------------------------------------------------------------------ cards */

export function Card({
  id,
  title,
  subtitle,
  action,
  children,
  className = "",
  bodyClass = "",
}: {
  id?: string;
  title?: ReactNode;
  subtitle?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
  bodyClass?: string;
}) {
  return (
    <section id={id} className={`card ${className}`.trim()}>
      {(title || action) && (
        <header className="card-head">
          <div>
            {title && <h2 className="card-title">{title}</h2>}
            {subtitle && <p className="card-sub">{subtitle}</p>}
          </div>
          {action && <div className="card-action">{action}</div>}
        </header>
      )}
      <div className={`card-body ${bodyClass}`.trim()}>{children}</div>
    </section>
  );
}

export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="eyebrow">{children}</p>;
}

export function StatCard({
  label,
  value,
  hint,
  icon,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
  icon?: IconName;
  tone?: "neutral" | "amber" | "mint" | "coral" | "violet";
}) {
  return (
    <div className={`stat stat-${tone}`}>
      <div className="stat-top">
        <span className="stat-label">{label}</span>
        {icon && (
          <span className="stat-icon">
            <Icon name={icon} size={16} />
          </span>
        )}
      </div>
      <strong className="stat-value">{value}</strong>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}

export type ChipTone = "neutral" | "amber" | "mint" | "coral" | "violet" | "sky";

export function Chip({
  children,
  tone = "neutral",
  className = "",
}: {
  children: ReactNode;
  tone?: ChipTone;
  className?: string;
}) {
  return <span className={`chip chip-${tone} ${className}`.trim()}>{children}</span>;
}

export function SeverityChip({ severity }: { severity: string }) {
  const key = (severity || "info").toLowerCase();
  const tone: ChipTone =
    key === "alert" || key === "critical" || key === "danger"
      ? "coral"
      : key === "warn" || key === "warning"
        ? "amber"
        : key === "good" || key === "success"
          ? "mint"
          : "sky";
  return <Chip tone={tone}>{key === "warn" ? "Watch" : key === "alert" ? "Alert" : key === "good" ? "Good" : "Info"}</Chip>;
}

/* ----------------------------------------------------------------- charts */

export function Progress({
  value,
  tone = "amber",
}: {
  value: number;
  tone?: "amber" | "mint" | "coral" | "violet";
}) {
  const clamped = Math.max(0, Math.min(100, value || 0));
  return (
    <div
      className={`progress progress-${tone}`}
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <span style={{ width: `${clamped}%` }} />
    </div>
  );
}

export function Ring({
  value,
  label,
  sub,
  size = 132,
}: {
  value: number;
  label: string;
  sub?: string;
  size?: number;
}) {
  const clamped = Math.max(0, Math.min(100, value || 0));
  const stroke = size / 11;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.08)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="url(#ringGradient)"
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={`${(clamped / 100) * circumference} ${circumference}`}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <defs>
          <linearGradient id="ringGradient" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#f7c56a" />
            <stop offset="60%" stopColor="#f5a623" />
            <stop offset="100%" stopColor="#4ade9b" />
          </linearGradient>
        </defs>
      </svg>
      <div className="ring-center">
        <strong>{pct(clamped)}</strong>
        <span>{label}</span>
        {sub && <em>{sub}</em>}
      </div>
    </div>
  );
}

const FALLBACK_COLORS = ["#f5b642", "#4ade9b", "#58c4f0", "#a78bfa", "#ff7a6b", "#e879c7", "#8bd3a0"];

export function Donut({ slices, total }: { slices: CategorySlice[]; total: number }) {
  const sum = slices.reduce((acc, slice) => acc + (slice.total_cents || 0), 0) || total || 1;
  let cursor = 0;
  const stops = slices.map((slice, index) => {
    const start = (cursor / sum) * 360;
    cursor += slice.total_cents || 0;
    const end = (cursor / sum) * 360;
    const color = slice.color || FALLBACK_COLORS[index % FALLBACK_COLORS.length];
    return `${color} ${start}deg ${Math.max(end, start + 0.6)}deg`;
  });

  return (
    <div className="donut-wrap">
      <div
        className="donut"
        style={{
          background: stops.length
            ? `conic-gradient(from -90deg, ${stops.join(", ")})`
            : "rgba(255,255,255,0.06)",
        }}
        role="img"
        aria-label="Spending by category"
      >
        <div className="donut-hole">
          <span>Total</span>
          <strong>{money(sum)}</strong>
        </div>
      </div>
      <ul className="donut-legend">
        {slices.slice(0, 7).map((slice, index) => (
          <li key={`${slice.category}-${index}`}>
            <i style={{ background: slice.color || FALLBACK_COLORS[index % FALLBACK_COLORS.length] }} />
            <span>{slice.category}</span>
            <em>{ratioPct((slice.total_cents || 0) / sum, 0)}</em>
            <b>{money(slice.total_cents)}</b>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function Bars({ points }: { points: DailyPoint[] }) {
  const max = Math.max(...points.map((point) => point.total_cents || 0), 1);
  return (
    <div className="bars" role="img" aria-label="Daily spending">
      {points.map((point, index) => {
        const height = Math.max(2, ((point.total_cents || 0) / max) * 100);
        const label = point.label || point.day || point.date?.slice(-2) || String(index + 1);
        return (
          <div className="bar" key={`${label}-${index}`} title={`${label}: ${money(point.total_cents)}`}>
            <span style={{ height: `${height}%` }} className={point.total_cents ? "has-value" : ""} />
            <em>{label}</em>
          </div>
        );
      })}
    </div>
  );
}

/* ------------------------------------------------------------------ modal */

export function Modal({
  open,
  title,
  subtitle,
  onClose,
  children,
  footer,
}: {
  open: boolean;
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = previous;
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header className="modal-head">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close dialog">
            <Icon name="close" size={18} />
          </button>
        </header>
        <div className="modal-body">{children}</div>
        {footer && <footer className="modal-foot">{footer}</footer>}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------- misc */

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: ReactNode;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      {children}
      {hint && <span className="field-hint">{hint}</span>}
    </label>
  );
}

export function EmptyState({
  icon = "spark",
  title,
  text,
  action,
}: {
  icon?: IconName;
  title: string;
  text?: string;
  action?: ReactNode;
}) {
  return (
    <div className="empty">
      <span className="empty-icon">
        <Icon name={icon} size={22} />
      </span>
      <h3>{title}</h3>
      {text && <p>{text}</p>}
      {action}
    </div>
  );
}

export function Skeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="skeleton">
      {Array.from({ length: rows }).map((_, index) => (
        <span key={index} style={{ width: `${100 - index * 12}%` }} />
      ))}
    </div>
  );
}

export function SectionTitle({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="section-title">
      <div>
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
