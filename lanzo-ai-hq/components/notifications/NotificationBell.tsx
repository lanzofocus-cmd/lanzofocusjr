"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useHQ } from "@/lib/database/client";
import { Icon } from "@/components/ui/primitives";
import { NotificationItem, markRead } from "./NotificationItem";

/** Top-bar bell: unread count and the latest notifications. */
export function NotificationBell() {
  const snap = useHQ((s) => s.snap);
  const refresh = useHQ((s) => s.refresh);
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const list = snap?.notifications ?? [];
  const unread = list.filter((n) => !n.read_at).length;

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);

  return (
    <div className="relative" ref={box}>
      <button
        onClick={() => setOpen((o) => !o)}
        className="relative rounded-lg p-2 text-slate-300 hover:bg-white/10"
        aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
        aria-expanded={open}
        data-testid="bell"
      >
        <Icon name="bell" className="h-5 w-5" />
        {unread > 0 && (
          <span className="absolute -right-0.5 -top-0.5 min-w-[18px] rounded-full bg-cyan-400 px-1 text-center text-[10px] font-bold leading-[18px] text-slate-950" data-testid="bell-count">
            {unread > 99 ? "99+" : unread}
          </span>
        )}
      </button>
      {open && (
        <div className="glass-strong fixed inset-x-2 top-14 z-50 rounded-2xl sm:absolute sm:inset-x-auto sm:right-0 sm:top-11 sm:w-96" role="dialog" aria-label="Notifications">
          <div className="flex items-center justify-between border-b border-white/5 px-4 py-3">
            <span className="text-sm font-semibold text-white">Notifications</span>
            {unread > 0 && (
              <button className="text-xs text-cyan-300 hover:text-cyan-100" onClick={async () => (await markRead("all")) && refresh()}>
                Mark all read
              </button>
            )}
          </div>
          <div className="max-h-[60vh] overflow-y-auto p-1.5">
            {list.length === 0 ? (
              <p className="px-3 py-6 text-center text-sm text-slate-400">No notifications yet. You will be notified when an employee finishes a task, needs an approval, hits an error, the Manager needs you, or spending crosses 80% / 100%.</p>
            ) : (
              list.slice(0, 8).map((n) => <NotificationItem key={n.id} n={n} compact onOpen={() => setOpen(false)} />)
            )}
          </div>
          <Link href="/notifications" onClick={() => setOpen(false)} className="block border-t border-white/5 px-4 py-3 text-center text-xs font-medium text-cyan-300 hover:text-cyan-100">
            Open notification center
          </Link>
        </div>
      )}
    </div>
  );
}
