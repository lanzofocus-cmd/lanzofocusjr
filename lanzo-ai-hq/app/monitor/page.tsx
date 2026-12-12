"use client";
/** Mobile-first monitoring dashboard: employees, tasks, approvals and spending at a glance. */
import Link from "next/link";
import { useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { summarize } from "@/backend/execution/budget";
import { AgentStatusPill, Button, DemoTag, Icon, Modal, TaskStatusPill } from "@/components/ui/primitives";
import { Avatar } from "@/components/employee-panels/EmployeeProfile";
import { AssignTaskForm } from "@/components/employee-panels/forms";
import { TaskDetail } from "@/components/employee-panels/TaskControls";
import { NotificationItem } from "@/components/notifications/NotificationItem";
import { timeAgo, usd } from "@/lib/utilities/status";

export default function Monitor() {
  const snap = useHQ((s) => s.snap);
  const [openTask, setOpenTask] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const { agents, tasks, approvals, settings } = snap;
  const spend = summarize(snap.usage);
  const monthPct = settings.monthly_limit_usd > 0 ? spend.month / settings.monthly_limit_usd : 1;
  const dayPct = settings.daily_limit_usd > 0 ? spend.today / settings.daily_limit_usd : 1;
  const pending = approvals.filter((a) => a.status === "pending");
  const errored = agents.filter((a) => a.status === "error");
  const working = agents.filter((a) => !["idle", "completed", "error"].includes(a.status));
  const live = tasks.filter((t) => ["in_progress", "queued", "waiting", "under_review"].includes(t.status)).sort((a, b) => (b.started_at ?? b.created_at).localeCompare(a.started_at ?? a.created_at));
  const unread = snap.notifications.filter((n) => !n.read_at);
  const name = (id: string) => (id === "ceo" ? "CEO" : (agents.find((a) => a.id === id)?.name ?? id));

  return (
    <div className="mx-auto max-w-3xl space-y-5" data-testid="monitor">
      <div className="flex items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-white">Monitor</h1>
          <p className="text-xs text-slate-400">
            Live from the company backend · <span className={snap.worker_online ? "text-emerald-300" : "text-amber-200"}>worker {snap.worker_online ? "online" : "offline"}</span>
          </p>
        </div>
        <Button size="sm" onClick={() => setCreating(true)}><Icon name="plus" className="h-3.5 w-3.5" /> Task</Button>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Kpi label="Working" value={`${working.length}/${agents.length}`} color="#22d3ee" />
        <Kpi label="Live tasks" value={live.length} color="#a78bfa" />
        <Kpi label="Approvals" value={pending.length} color="#fbbf24" href="/approvals" />
        <Kpi label="Errors" value={errored.length} color={errored.length ? "#f87171" : "#64748b"} />
      </div>

      <section className="glass rounded-2xl p-4">
        <div className="flex items-center justify-between text-xs">
          <span className="font-semibold uppercase tracking-[0.18em] text-cyan-200/80">Spending this month</span>
          <Link href="/costs" className="text-cyan-300">Details</Link>
        </div>
        <div className="mt-2 flex items-baseline gap-2">
          <span className="text-2xl font-semibold text-white">{usd(spend.month)}</span>
          <span className="text-xs text-slate-400">of {usd(settings.monthly_limit_usd)} · today {usd(spend.today)} / {usd(settings.daily_limit_usd)}</span>
        </div>
        <Bar pct={monthPct} />
        <Bar pct={dayPct} thin />
        {settings.spending_suspended && <p className="mt-2 text-xs font-semibold text-red-300">Spending is suspended.</p>}
        {snap.usage.some((u) => u.is_demo) && <p className="mt-2 text-[11px] text-slate-500">Includes DEMO usage records.</p>}
      </section>

      <section>
        <H>Needs your attention</H>
        {pending.length === 0 && errored.length === 0 && unread.length === 0 ? (
          <p className="glass rounded-2xl p-4 text-sm text-slate-400">All clear. Nothing is waiting for you.</p>
        ) : (
          <div className="space-y-3">
            {pending.map((a) => (
              <div key={a.id} className="glass rounded-2xl p-4" data-attention-approval={a.id}>
                <div className="flex items-center gap-2 text-[11px] text-amber-200">
                  <Icon name="approvals" className="h-3.5 w-3.5" /> Approval · {name(a.requested_by)} · {timeAgo(a.created_at)} <DemoTag show={a.is_demo} />
                </div>
                <Link href={`/approvals?approval=${a.id}`} className="mt-1 block font-medium text-white">{a.title}</Link>
                <p className="mt-1 line-clamp-2 text-xs text-slate-400">{a.details}</p>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <Button size="sm" onClick={() => api(`/api/approvals/${a.id}`, "PATCH", { decision: "approved" }, "Approved")}>Approve</Button>
                  <Button size="sm" variant="danger" onClick={() => api(`/api/approvals/${a.id}`, "PATCH", { decision: "rejected" }, "Rejected")}>Reject</Button>
                </div>
              </div>
            ))}
            {errored.map((a) => (
              <Link key={a.id} href={`/employees/${a.id}`} className="glass flex items-center gap-3 rounded-2xl p-3">
                <Avatar agent={a} size={36} />
                <div className="min-w-0 flex-1">
                  <div className="text-sm text-white">{a.name} reported an error</div>
                  <div className="truncate text-xs text-slate-400">{(a.current_task_id && tasks.find((t) => t.id === a.current_task_id)?.title) ?? "Open the profile for details"}</div>
                </div>
                <AgentStatusPill status={a.status} />
              </Link>
            ))}
            {unread.length > 0 && (
              <div className="glass rounded-2xl p-1.5">
                {unread.slice(0, 4).map((n) => <NotificationItem key={n.id} n={n} compact />)}
                {unread.length > 4 && <Link href="/notifications" className="block px-3 py-2 text-xs text-cyan-300">{unread.length - 4} more unread</Link>}
              </div>
            )}
          </div>
        )}
      </section>

      <section>
        <H>Employees</H>
        <div className="glass divide-y divide-white/5 rounded-2xl">
          {agents.map((a) => (
            <Link key={a.id} href={`/employees/${a.id}`} className="flex items-center gap-3 px-3 py-2.5" data-monitor-agent={a.id}>
              <Avatar agent={a} size={34} />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5 text-sm text-white">{a.name} <DemoTag show={snap.agent_status_source[a.id] === "demo"} /></div>
                <div className="truncate text-xs text-slate-400">{(a.current_task_id && tasks.find((t) => t.id === a.current_task_id)?.title) || a.title}</div>
              </div>
              <AgentStatusPill status={a.status} />
            </Link>
          ))}
        </div>
      </section>

      <section>
        <H>Live tasks</H>
        {live.length === 0 ? (
          <p className="glass rounded-2xl p-4 text-sm text-slate-400">No tasks are queued or running.</p>
        ) : (
          <div className="glass divide-y divide-white/5 rounded-2xl">
            {live.slice(0, 8).map((t) => (
              <button key={t.id} onClick={() => setOpenTask(t.id)} className="flex w-full items-center gap-3 px-3 py-2.5 text-left">
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-1.5 truncate text-sm text-white">{t.title} <DemoTag show={t.is_demo} /></div>
                  <div className="text-xs text-slate-400">{t.assigned_agent_id ? name(t.assigned_agent_id) : "Unassigned"} · {timeAgo(t.started_at ?? t.created_at)}</div>
                </div>
                <TaskStatusPill status={t.status} paused={t.paused} />
              </button>
            ))}
            <Link href="/tasks" className="block px-3 py-2.5 text-center text-xs text-cyan-300">All tasks</Link>
          </div>
        )}
      </section>

      <Modal open={creating} onClose={() => setCreating(false)} title="New task">
        <AssignTaskForm onDone={() => setCreating(false)} />
      </Modal>
      {openTask && <TaskDetail taskId={openTask} onClose={() => setOpenTask(null)} />}
    </div>
  );
}

function H({ children }: { children: React.ReactNode }) {
  return <h2 className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-400">{children}</h2>;
}

function Kpi({ label, value, color, href }: { label: string; value: React.ReactNode; color: string; href?: string }) {
  const inner = (
    <div className="glass rounded-2xl p-3" style={{ boxShadow: `inset 0 2px 0 ${color}55` }}>
      <div className="text-[10px] uppercase tracking-[0.18em] text-slate-400">{label}</div>
      <div className="mt-1 text-2xl font-semibold" style={{ color }}>{value}</div>
    </div>
  );
  return href ? <Link href={href}>{inner}</Link> : inner;
}

function Bar({ pct, thin }: { pct: number; thin?: boolean }) {
  const p = Math.min(1, Math.max(0, pct));
  const color = pct >= 1 ? "#f87171" : pct >= 0.8 ? "#fb923c" : "#22d3ee";
  return (
    <div className={`mt-2 overflow-hidden rounded-full bg-white/5 ${thin ? "h-1" : "h-2"}`} role="progressbar" aria-valuenow={Math.round(p * 100)} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full transition-all" style={{ width: `${p * 100}%`, background: color, boxShadow: `0 0 10px ${color}` }} />
    </div>
  );
}
