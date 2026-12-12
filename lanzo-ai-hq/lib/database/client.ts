"use client";
/**
 * Browser-side data access. The UI renders from one snapshot of the HQ, refreshed by polling
 * (Phase 2 replaces polling with Supabase Realtime subscriptions on the same tables).
 * All writes go through the server API; the browser never holds credentials.
 */
import { create } from "zustand";
import type { HQSnapshot } from "./schema";

type Toast = { id: number; kind: "ok" | "error"; text: string };

type HQState = {
  snap: HQSnapshot | null;
  error: string | null;
  loading: boolean;
  toasts: Toast[];
  refresh: () => Promise<void>;
  toast: (kind: Toast["kind"], text: string) => void;
  dismiss: (id: number) => void;
};

/** The session ended (expired, signed out elsewhere, password reset): go to the sign-in screen. */
export function toLogin() {
  if (typeof window === "undefined" || window.location.pathname === "/login") return;
  const next = window.location.pathname + window.location.search;
  window.location.assign(`/login?next=${encodeURIComponent(next)}`);
}

/** Sign out this device (or all devices) and drop cached pages from the service worker. */
export async function signOut(all = false) {
  await fetch("/api/auth/logout", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ all }) }).catch(() => {});
  if ("caches" in window) for (const k of await caches.keys()) if (k.includes("-pages")) await caches.delete(k);
  window.location.assign("/login");
}

export const useHQ = create<HQState>((set, get) => ({
  snap: null,
  error: null,
  loading: true,
  toasts: [],
  refresh: async () => {
    try {
      const r = await fetch("/api/state", { cache: "no-store" });
      if (r.status === 401 || r.status === 403) return toLogin();
      const j = await r.json();
      if (!j.ok) throw new Error(j.error);
      set({ snap: j.data, error: null, loading: false });
    } catch (e) {
      set({ error: e instanceof Error ? e.message : String(e), loading: false });
    }
  },
  toast: (kind, text) => {
    const id = Date.now() + Math.random();
    set({ toasts: [...get().toasts, { id, kind, text }] });
    setTimeout(() => get().dismiss(id), 4500);
  },
  dismiss: (id) => set({ toasts: get().toasts.filter((t) => t.id !== id) }),
}));

/** Call a mutating endpoint, toast the outcome, refresh the snapshot. Returns data or null. */
export async function api<T = unknown>(path: string, method: "POST" | "PATCH" | "DELETE", body?: unknown, success?: string): Promise<T | null> {
  const { toast, refresh } = useHQ.getState();
  try {
    const r = await fetch(path, { method, headers: { "content-type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
    if (r.status === 401) {
      toLogin();
      return null;
    }
    const j = await r.json();
    if (!j.ok) {
      const detail = Array.isArray(j.issues) && j.issues[0]?.message ? `: ${j.issues[0].path?.join(".")} ${j.issues[0].message}` : "";
      toast("error", `${j.error}${detail}`);
      return null;
    }
    if (success) toast("ok", success);
    await refresh();
    return j.data as T;
  } catch (e) {
    toast("error", e instanceof Error ? e.message : "Network error");
    return null;
  }
}

export const idemKey = () => (typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`);
