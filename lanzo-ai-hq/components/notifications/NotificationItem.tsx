"use client";
import { useRouter } from "next/navigation";
import type { Notification } from "@/lib/database/schema";
import { CATEGORY_META } from "@/lib/notifications/categories";
import { Icon } from "@/components/ui/primitives";
import { timeAgo } from "@/lib/utilities/status";

export async function markRead(ids: string[] | "all", unread = false) {
  const body = ids === "all" ? { all: true } : { ids, ...(unread ? { unread: true } : {}) };
  const r = await fetch("/api/notifications/read", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  return r.ok;
}

/** One notification row. Clicking marks it read and opens the related task, approval or page. */
export function NotificationItem({ n, onOpen, compact }: { n: Notification; onOpen?: () => void; compact?: boolean }) {
  const router = useRouter();
  const meta = CATEGORY_META[n.category];
  const unread = !n.read_at;
  const open = async () => {
    onOpen?.();
    if (unread) await markRead([n.id]);
    router.push(n.url);
  };
  return (
    <button
      onClick={open}
      data-notification={n.id}
      className={`group flex w-full items-start gap-3 rounded-xl px-3 text-left transition hover:bg-white/5 ${compact ? "py-2.5" : "py-3"} ${unread ? "bg-cyan-400/[0.04]" : ""}`}
    >
      <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg" style={{ background: meta.color + "1f", color: meta.color }}>
        <Icon name={meta.icon} className="h-4 w-4" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="flex items-center gap-2">
          <span className={`truncate text-sm ${unread ? "font-semibold text-white" : "text-slate-300"}`}>{n.title}</span>
          {unread && <span className="h-2 w-2 shrink-0 rounded-full bg-cyan-400" aria-label="unread" />}
        </span>
        <span className={`mt-0.5 block text-xs text-slate-400 ${compact ? "line-clamp-2" : ""}`}>{n.body}</span>
        <span className="mt-1 block text-[11px] text-slate-500">
          {meta.label} · {timeAgo(n.created_at)}
        </span>
      </span>
    </button>
  );
}
