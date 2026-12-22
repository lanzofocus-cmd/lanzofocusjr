"use client";
import { useState } from "react";
import { useHQ } from "@/lib/database/client";
import { Button, Empty, PageHeader } from "@/components/ui/primitives";
import { NOTIFICATION_CATEGORIES, type NotificationCategory } from "@/lib/database/schema";
import { CATEGORY_META } from "@/lib/notifications/categories";
import { NotificationItem, markRead } from "@/components/notifications/NotificationItem";
import { DeviceNotifications, NotificationPreferences } from "@/components/notifications/NotificationSettings";
import { BriefSettings } from "@/components/content/BriefSettings";

export default function NotificationsPage() {
  const snap = useHQ((s) => s.snap);
  const refresh = useHQ((s) => s.refresh);
  const [filter, setFilter] = useState<"all" | "unread" | NotificationCategory>("all");
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const list = snap.notifications.filter((n) => (filter === "all" ? true : filter === "unread" ? !n.read_at : n.category === filter));
  const unread = snap.notifications.filter((n) => !n.read_at).length;
  const chip = (k: typeof filter, label: string) => (
    <button key={k} onClick={() => setFilter(k)} className={`shrink-0 rounded-full px-3 py-1 text-xs transition ${filter === k ? "bg-cyan-400/15 text-cyan-100 ring-1 ring-cyan-400/40" : "bg-white/5 text-slate-400 hover:text-slate-200"}`}>
      {label}
    </button>
  );

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader
        title="Notification center"
        subtitle="Every notification here was created by a real event in the company: a finished task, an approval request, an employee error, the Manager asking for you, or spending crossing a limit. Demo data never notifies."
        action={unread > 0 ? <Button variant="ghost" onClick={async () => (await markRead("all")) && refresh()}>Mark all read ({unread})</Button> : undefined}
      />
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <section className="glass min-w-0 rounded-2xl">
          <div className="flex gap-2 overflow-x-auto border-b border-white/5 px-4 py-3">
            {chip("all", "All")}
            {chip("unread", `Unread${unread ? ` (${unread})` : ""}`)}
            {NOTIFICATION_CATEGORIES.map((c) => chip(c, CATEGORY_META[c].label))}
          </div>
          <div className="p-2" data-testid="notification-list">
            {list.length === 0 ? (
              <div className="p-4"><Empty>{snap.notifications.length === 0 ? "No notifications yet. They appear as soon as real work happens: queued tasks need the Phase 2 worker to complete, and approvals appear when an employee requests one." : "Nothing matches this filter."}</Empty></div>
            ) : (
              list.map((n) => (
                <div key={n.id} className="flex items-center gap-1">
                  <div className="min-w-0 flex-1"><NotificationItem n={n} /></div>
                  <button
                    className="shrink-0 rounded-lg px-2 py-1 text-[11px] text-slate-500 hover:bg-white/5 hover:text-slate-200"
                    onClick={async () => (await markRead([n.id], !!n.read_at)) && refresh()}
                    aria-label={n.read_at ? "Mark as unread" : "Mark as read"}
                  >
                    {n.read_at ? "Unread" : "Read"}
                  </button>
                </div>
              ))
            )}
          </div>
        </section>
        <div className="space-y-6">
          <DeviceNotifications />
          <NotificationPreferences />
          <BriefSettings />
        </div>
      </div>
    </div>
  );
}
