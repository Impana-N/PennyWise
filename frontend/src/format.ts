/** Currency, percentage and date formatting helpers. */

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const currencyWhole = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

/** Format integer cents as currency, e.g. 123456 -> "$1,234.56". */
export function money(cents: number | null | undefined): string {
  return currency.format((cents ?? 0) / 100);
}

/** Compact currency for tight spaces, e.g. "$1.2k". */
export function moneyShort(cents: number | null | undefined): string {
  const value = (cents ?? 0) / 100;
  if (Math.abs(value) >= 1000) {
    return `$${(value / 1000).toFixed(value >= 10000 ? 0 : 1)}k`;
  }
  return currencyWhole.format(value);
}

/** Signed currency, e.g. "+$4.20" or "-$1.00". */
export function signedMoney(cents: number): string {
  const formatted = money(Math.abs(cents));
  return cents < 0 ? `-${formatted}` : `+${formatted}`;
}

/** Ratio (0.084) to a display percentage string ("8.4%"). */
export function ratioPct(ratio: number | null | undefined, digits = 1): string {
  return `${((ratio ?? 0) * 100).toFixed(digits)}%`;
}

/** Already-percentage value (25) to "25%". */
export function pct(value: number | null | undefined): string {
  return `${Math.round(value ?? 0)}%`;
}

/** "2025-02-14T09:30:00" -> "14 Feb 2025". */
export function dateLabel(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value.length <= 10 ? `${value}T00:00:00` : value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

/** "2025-02-14T09:30:00" -> "14 Feb". */
export function shortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value.length <= 10 ? `${value}T00:00:00` : value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("en-GB", { day: "2-digit", month: "short" });
}

/** "2025-02-14T09:30:00" -> "09:30". */
export function timeLabel(value: string | null | undefined): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
}

/** "2025-02" -> "February 2025". */
export function monthLabel(month: string): string {
  const [year, value] = month.split("-").map(Number);
  if (!year || !value) return month;
  return new Date(year, value - 1, 1).toLocaleDateString("en-GB", {
    month: "long",
    year: "numeric",
  });
}

/** "goal_contribution" -> "Goal contribution". */
export function humanise(value: string | null | undefined): string {
  if (!value) return "";
  return value
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

/** Days until a deadline, negative when overdue. */
export function daysUntil(deadline: string | null | undefined): number | null {
  if (!deadline) return null;
  const target = new Date(`${deadline.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(target.getTime())) return null;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return Math.round((target.getTime() - today.getTime()) / 86_400_000);
}

export function initialsOf(name: string): string {
  return (
    name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase() ?? "")
      .join("") || "PW"
  );
}
