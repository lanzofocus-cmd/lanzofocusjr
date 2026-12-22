"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { signOut, useHQ } from "@/lib/database/client";
import { Icon } from "@/components/ui/primitives";
import { IdeaInbox } from "@/components/content/IdeaInbox";
import { NotificationBell } from "@/components/notifications/NotificationBell";
import { markRead } from "@/components/notifications/NotificationItem";
import { setBadge, showLocal } from "@/lib/notifications/client";

export const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/monitor", label: "Monitor", icon: "monitor" },
  { href: "/office", label: "Virtual Office", icon: "office" },
  { href: "/employees", label: "Employees", icon: "employees" },
  { href: "/tasks", label: "Tasks", icon: "tasks" },
  { href: "/communications", label: "Communications", icon: "comms" },
  { href: "/library", label: "Video Library", icon: "library" },
  { href: "/calendar", label: "Content Calendar", icon: "calendar" },
  { href: "/deliverables", label: "Deliverables", icon: "deliverables" },
  { href: "/approvals", label: "Approvals", icon: "approvals" },
  { href: "/notifications", label: "Notifications", icon: "bell" },
  { href: "/analytics", label: "Analytics", icon: "analytics" },
  { href: "/costs", label: "API Usage & Costs", icon: "costs" },
  { href: "/company", label: "Company", icon: "company" },
  { href: "/settings", label: "Settings", icon: "settings" },
] as const;

/** Bottom tab bar on phones and small tablets: monitoring, tasks and approvals first. */
const TABS = [
  { href: "/monitor", label: "Monitor", icon: "monitor" },
  { href: "/tasks", label: "Tasks", icon: "tasks" },
  { href: "/approvals", label: "Approvals", icon: "approvals" },
  { href: "/office", label: "Office", icon: "office" },
  { href: "/notifications", label: "Alerts", icon: "bell" },
] as const;

const POLL_MS = 4000;

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  // The sign-in screen has no console chrome and loads no company data.
  if (path === "/login") return <>{children}</>;
  return <Console path={path}>{children}</Console>;
}

function Console({ children, path }: { children: ReactNode; path: string }) {
  const { snap, refresh, error, toasts, dismiss } = useHQ();
  const [open, setOpen] = useState(false);
  const isOffice = path.startsWith("/office");

  useEffect(() => {
    refresh();
    const t = setInterval(() => document.visibilityState === "visible" && refresh(), POLL_MS);
    return () => clearInterval(t);
  }, [refresh]);
  useEffect(() => setOpen(false), [path]);

  // Opened from a notification (push click or local notification): mark it read, then tidy the URL.
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const nid = q.get("nid");
    if (!nid) return;
    q.delete("nid");
    window.history.replaceState(null, "", window.location.pathname + (q.size ? `?${q}` : ""));
    markRead([nid]).then(() => refresh());
  }, [path, refresh]);

  const pending = snap?.approvals.filter((a) => a.status === "pending").length ?? 0;
  const unread = snap?.notifications.filter((n) => !n.read_at).length ?? 0;

  // Local delivery (devices without push) + app icon badge.
  useEffect(() => {
    if (!snap) return;
    setBadge(unread);
    showLocal(snap.notifications, snap.settings.notification_prefs).catch(() => {});
  }, [snap, unread]);

  return (
    <div className="flex min-h-dvh">
      {/* Sidebar */}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col overflow-y-auto pt-[env(safe-area-inset-top)] transform border-r border-cyan-400/10 bg-[#050a17]/95 backdrop-blur-xl transition lg:sticky lg:top-0 lg:h-dvh lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-16 shrink-0 items-center gap-3 px-5">
          <div className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 text-sm font-black text-slate-950 shadow-[0_0_24px_-2px_rgba(34,211,238,.8)]">L</div>
          <div>
            <div className="text-sm font-bold tracking-[0.2em] text-white">LANZO</div>
            <div className="text-[10px] tracking-[0.3em] text-cyan-300/70">AI HEADQUARTERS</div>
          </div>
        </div>
        <nav className="mb-4 mt-2 space-y-0.5 px-3" aria-label="Main">
          {NAV.map((n) => {
            const active = path === n.href || path.startsWith(n.href + "/");
            return (
              <Link key={n.href} href={n.href} className={`group flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${active ? "bg-cyan-400/10 text-cyan-100 shadow-[inset_2px_0_0_#22d3ee]" : "text-slate-400 hover:bg-white/5 hover:text-slate-100"}`}>
                <Icon name={n.icon} className={`h-4 w-4 ${active ? "text-cyan-300" : "text-slate-500 group-hover:text-slate-300"}`} />
                <span className="flex-1">{n.label}</span>
                {n.href === "/approvals" && pending > 0 && <span className="rounded-full bg-amber-400 px-1.5 text-[10px] font-bold text-slate-950">{pending}</span>}
                {n.href === "/notifications" && unread > 0 && <span className="rounded-full bg-cyan-400 px-1.5 text-[10px] font-bold text-slate-950">{unread}</span>}
              </Link>
            );
          })}
        </nav>
        <div className="mx-3 mb-3 mt-auto rounded-xl border border-white/5 bg-white/[0.02] p-3 text-xs">
          <div className="flex items-center gap-2">
            <span className={`h-2 w-2 rounded-full ${snap?.worker_online ? "bg-emerald-400" : "bg-slate-500"}`} />
            <span className="text-slate-300">AI worker {snap?.worker_online ? "online" : "offline"}</span>
          </div>
          <p className="mt-1 text-[11px] leading-snug text-slate-500">
            {snap?.worker_online ? "Tasks are being executed." : "Phase 1: no worker is connected, so queued tasks wait. Nothing runs in the background yet."}
          </p>
        </div>
        <button onClick={() => signOut()} className="mx-3 mb-4 flex items-center justify-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-xs text-slate-300 hover:border-red-400/40 hover:text-red-200" data-testid="sign-out">
          Sign out
        </button>
      </aside>
      {open && <div className="fixed inset-0 z-30 bg-black/50 lg:hidden" onClick={() => setOpen(false)} />}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-[calc(3.5rem+env(safe-area-inset-top))] items-center gap-3 border-b border-cyan-400/10 bg-[#04070f]/80 px-4 pl-[max(1rem,env(safe-area-inset-left))] pr-[max(1rem,env(safe-area-inset-right))] pt-[env(safe-area-inset-top)] backdrop-blur-xl">
          <button className="rounded p-1.5 text-slate-300 hover:bg-white/10 lg:hidden" aria-label="Open menu" onClick={() => setOpen(true)}>
            <Icon name="menu" className="h-5 w-5" />
          </button>
          <div className="hidden text-xs uppercase tracking-[0.2em] text-slate-500 sm:block">{snap?.settings.company_name ?? "LANZO AI HQ"} · CEO console</div>
          <div className="ml-auto flex items-center gap-2">
            {snap && snap.mode === "demo" && (
              <span title="Data is stored locally in .data/hq.json. Records marked DEMO are seeded sample data." className="rounded-md border border-amber-300/30 bg-amber-300/10 px-2 py-1 text-[10px] font-bold tracking-widest text-amber-200">
                <span className="hidden sm:inline">LOCAL STORE · </span>DEMO DATA SHOWN
              </span>
            )}
            {snap?.settings.spending_suspended && <span className="rounded-md border border-red-400/40 bg-red-500/10 px-2 py-1 text-[10px] font-bold tracking-widest text-red-200">SPENDING SUSPENDED</span>}
            <IdeaInbox />
            <NotificationBell />
          </div>
        </header>
        {error && <div className="border-b border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-200">Could not load HQ data: {error}</div>}
        <main className={isOffice ? "relative flex-1" : "flex-1 px-4 pb-[calc(var(--tabbar-h)+1.5rem)] pt-6 sm:px-8 sm:pt-8 lg:pb-8"}>{children}</main>
      </div>

      <nav aria-label="Quick" className="fixed inset-x-0 bottom-0 z-30 border-t border-cyan-400/10 bg-[#050a17]/95 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden" data-testid="tabbar">
        <div className="mx-auto grid h-[var(--tabbar-core)] max-w-xl grid-cols-5">
          {TABS.map((t) => {
            const active = path === t.href || path.startsWith(t.href + "/");
            const badge = t.href === "/approvals" ? pending : t.href === "/notifications" ? unread : 0;
            return (
              <Link key={t.href} href={t.href} className={`relative flex flex-col items-center justify-center gap-0.5 text-[10px] font-medium ${active ? "text-cyan-200" : "text-slate-400"}`}>
                <span className="relative">
                  <Icon name={t.icon} className={`h-5 w-5 ${active ? "text-cyan-300" : ""}`} />
                  {badge > 0 && <span className="absolute -right-2.5 -top-1.5 min-w-[16px] rounded-full bg-amber-400 px-1 text-center text-[9px] font-bold leading-4 text-slate-950">{badge > 99 ? "99+" : badge}</span>}
                </span>
                {t.label}
              </Link>
            );
          })}
        </div>
      </nav>

      <div className="pointer-events-none fixed bottom-[calc(var(--tabbar-h)+1rem)] right-4 z-[60] flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2 lg:bottom-4" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} onClick={() => dismiss(t.id)} className={`pointer-events-auto glass-strong rounded-xl px-4 py-3 text-sm ${t.kind === "error" ? "border-red-400/40 text-red-100" : "text-cyan-50"}`}>
            {t.text}
          </div>
        ))}
      </div>
    </div>
  );
}

/** Small helper for pages: render children only once data is loaded. */
export function useSnap() {
  return useHQ((s) => s.snap);
}
