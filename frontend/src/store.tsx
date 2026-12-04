/** Dashboard state shared by every view.
 *
 * Every mutating endpoint returns a fresh dashboard snapshot, so applying that
 * payload keeps the whole UI in sync the moment a transaction or savings record
 * changes — no polling, no stale local copies.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api } from "./api";
import type { Snapshot } from "./types";

export type ToastKind = "success" | "error" | "info";

export interface Toast {
  id: number;
  message: string;
  kind: ToastKind;
}

interface StoreValue {
  snapshot: Snapshot | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  apply: (snapshot: Snapshot) => void;
  toast: (message: string, kind?: ToastKind) => void;
  toasts: Toast[];
  dismiss: (id: number) => void;
}

const StoreContext = createContext<StoreValue | null>(null);

let toastSeed = 0;

export function DashboardProvider({ children }: { children: ReactNode }) {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const dismiss = useCallback((id: number) => {
    setToasts((current) => current.filter((item) => item.id !== id));
  }, []);

  const toast = useCallback(
    (message: string, kind: ToastKind = "success") => {
      const id = ++toastSeed;
      setToasts((current) => [...current.slice(-2), { id, message, kind }]);
      window.setTimeout(() => dismiss(id), 5200);
    },
    [dismiss],
  );

  const apply = useCallback((next: Snapshot) => {
    setSnapshot(next);
    setError(null);
  }, []);

  const refresh = useCallback(async () => {
    try {
      const next = await api.dashboard();
      setSnapshot(next);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load your dashboard");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const value = useMemo<StoreValue>(
    () => ({ snapshot, loading, error, refresh, apply, toast, toasts, dismiss }),
    [snapshot, loading, error, refresh, apply, toast, toasts, dismiss],
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useDashboard(): StoreValue {
  const context = useContext(StoreContext);
  if (!context) {
    throw new Error("useDashboard must be used inside <DashboardProvider>");
  }
  return context;
}
