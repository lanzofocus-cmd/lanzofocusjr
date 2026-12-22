"use client";
import Link from "next/link";
import { Card, Icon } from "@/components/ui/primitives";
import type { HQSnapshot } from "@/lib/database/schema";
import { dayIn, employeeOfWeek } from "@/lib/utilities/content";

/** Dashboard row: today's brief (same numbers as the notification) and employee of the week. */
export function TodayCards({ snap }: { snap: HQSnapshot }) {
  const today = dayIn(new Date(), snap.settings.timezone);
  const since = Date.now() - 86_400_000;
  const rows = [
    { label: "Videos ready", value: snap.videos.filter((v) => v.status === "ready").length, href: "/library" },
    { label: "Planned today", value: snap.videos.filter((v) => v.scheduled_for === today && v.status !== "posted").length, href: "/calendar" },
    { label: "Approvals waiting", value: snap.approvals.filter((a) => a.status === "pending").length, href: "/approvals" },
    { label: "Tasks done (24 h)", value: snap.tasks.filter((t) => t.status === "completed" && t.completed_at && Date.parse(t.completed_at) >= since).length, href: "/tasks" },
    { label: "Ideas in inbox", value: snap.videos.filter((v) => v.status === "idea").length, href: "/library" },
  ];
  const best = employeeOfWeek(snap);
  const agent = best && snap.agents.find((a) => a.id === best.agentId);
  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-3">
      <Card
        title="Today's brief"
        className="lg:col-span-2"
        action={
          <Link href="/notifications" className="text-xs text-cyan-300 hover:underline">
            {snap.settings.brief_time ? `Daily at ${snap.settings.brief_time}` : "Set a daily time"}
          </Link>
        }
      >
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5" data-testid="today-brief">
          {rows.map((r) => (
            <Link key={r.label} href={r.href} className="rounded-xl border border-white/10 bg-white/[0.02] p-3 hover:bg-white/5">
              <div className="text-2xl font-bold text-white">{r.value}</div>
              <div className="text-[11px] leading-tight text-slate-400">{r.label}</div>
            </Link>
          ))}
        </div>
      </Card>
      <Card title="Employee of the week">
        {agent && best ? (
          <div className="flex items-center gap-4" data-testid="employee-of-week">
            <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-amber-300/15 text-amber-200">
              <Icon name="trophy" className="h-8 w-8" />
            </span>
            <div>
              <Link href={`/employees/${agent.id}`} className="text-lg font-semibold hover:underline" style={{ color: agent.color }}>{agent.name}</Link>
              <p className="text-sm text-slate-300">{best.count} task{best.count === 1 ? "" : "s"} finished in the last 7 days</p>
              <p className="text-[11px] text-slate-500">The trophy sits on their desk in the office.</p>
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-400">Nobody has finished a task in the last 7 days yet. The first one to finish wins the trophy.</p>
        )}
      </Card>
    </div>
  );
}
