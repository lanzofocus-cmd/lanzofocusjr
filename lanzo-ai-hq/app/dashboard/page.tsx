"use client";
import Link from "next/link";
import { useState } from "react";
import { useHQ } from "@/lib/database/client";
import { summarize } from "@/backend/execution/budget";
import { TodayCards } from "@/components/content/TodayCards";
import { AgentStatusPill, Button, Card, DemoTag, EstimatedTag, Icon, Modal, PageHeader, Stat, TaskStatusPill } from "@/components/ui/primitives";
import { BarList } from "@/components/dashboard/charts";
import { AssignTaskForm } from "@/components/employee-panels/forms";
import { TaskDetail } from "@/components/employee-panels/TaskControls";
import { Avatar } from "@/components/employee-panels/EmployeeProfile";
import { timeAgo, usd } from "@/lib/utilities/status";

export default function Dashboard() {
  const snap = useHQ((s) => s.snap);
  const [creating, setCreating] = useState(false);
  const [openTask, setOpenTask] = useState<string | null>(null);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const { agents, tasks, approvals, settings } = snap;
  const count = (f: (t: (typeof tasks)[number]) => boolean) => tasks.filter(f).length;
  const active = agents.filter((a) => !["idle", "completed"].includes(a.status));
  const spend = summarize(snap.usage);
  const name = (id: string) => (id === "ceo" ? "CEO" : id === "system" ? "System" : (agents.find((a) => a.id === id)?.name ?? id));
  const recentTasks = [...tasks].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 6);
  const errors = snap.task_events.filter((e) => e.type === "error").sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 4);
  const comms = [...snap.messages].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 5);
  const delivs = [...snap.deliverables].sort((a, b) => b.created_at.localeCompare(a.created_at)).slice(0, 4);
  const pendingApprovals = approvals.filter((a) => a.status === "pending");
  const hasDemo = tasks.some((t) => t.is_demo);

  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader
        title="Company overview"
        subtitle={hasDemo ? "Numbers include records marked DEMO (seeded sample data). Clear them in Settings to see only real activity." : "All numbers come from stored company records."}
        action={
          <div className="flex gap-2">
            <Link href="/office" className="inline-flex items-center gap-2 rounded-lg border border-cyan-400/25 px-4 py-2 text-sm text-cyan-100 hover:bg-cyan-400/10">
              <Icon name="office" /> Enter office
            </Link>
            <Button onClick={() => setCreating(true)}>
              <Icon name="plus" /> New task
            </Button>
          </div>
        }
      />

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Employees" value={agents.length} sub={`${active.length} active · ${agents.length - active.length} idle`} />
        <Stat label="In progress" value={count((t) => t.status === "in_progress")} accent="#38bdf8" sub={`${count((t) => t.status === "queued")} queued`} />
        <Stat label="Pending" value={count((t) => t.status === "pending" || t.status === "waiting")} accent="#a78bfa" sub="pending or waiting" />
        <Stat label="Pending approvals" value={pendingApprovals.length} accent="#fbbf24" sub={<Link className="text-amber-200 hover:underline" href="/approvals">Open approval center</Link>} />
        <Stat label="Completed" value={count((t) => t.status === "completed" || t.status === "approved")} accent="#34d399" />
        <Stat label="Failed" value={count((t) => t.status === "failed")} accent="#f87171" />
        <Stat label="Spend today" value={usd(spend.today)} accent="#22d3ee" sub={<span>of ${settings.daily_limit_usd.toFixed(2)} · <EstimatedTag /></span>} />
        <Stat label="Spend this month" value={usd(spend.month)} accent="#22d3ee" sub={<span>of ${settings.monthly_limit_usd.toFixed(2)} · <EstimatedTag /></span>} />
      </div>

      <TodayCards snap={snap} />

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="Workforce" className="lg:col-span-2" action={<Link href="/employees" className="text-xs text-cyan-300 hover:underline">Directory</Link>} padded={false}>
          <ul className="divide-y divide-white/5">
            {agents.map((a) => {
              const t = a.current_task_id ? tasks.find((x) => x.id === a.current_task_id) : undefined;
              return (
                <li key={a.id}>
                  <Link href={`/employees/${a.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-white/[0.03]">
                    <Avatar agent={a} size={36} />
                    <div className="min-w-0 flex-1">
                      <div className="text-sm font-medium text-white">{a.name} <span className="font-normal text-slate-400">· {a.title}</span></div>
                      <div className="truncate text-xs text-slate-500">{t ? t.title : "No active assignment"}</div>
                    </div>
                    {snap.agent_status_source[a.id] === "demo" && <DemoTag />}
                    <AgentStatusPill status={a.status} />
                  </Link>
                </li>
              );
            })}
          </ul>
        </Card>
        <Card title="Workload (open tasks per employee)">
          <BarList rows={agents.map((a) => ({ label: a.name, value: tasks.filter((t) => t.assigned_agent_id === a.id && !["completed", "cancelled", "failed", "approved"].includes(t.status)).length }))} empty="No open tasks." />
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card title="Recent tasks" action={<Link href="/tasks" className="text-xs text-cyan-300 hover:underline">All tasks</Link>} padded={false}>
          <ul className="divide-y divide-white/5">
            {recentTasks.map((t) => (
              <li key={t.id}>
                <button onClick={() => setOpenTask(t.id)} className="flex w-full items-center gap-3 px-5 py-2.5 text-left hover:bg-white/[0.03]">
                  <span className="min-w-0 flex-1 truncate text-sm text-slate-200">{t.title}</span>
                  <DemoTag show={t.is_demo} />
                  <TaskStatusPill status={t.status} paused={t.paused} />
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Approval requests" action={<Link href="/approvals" className="text-xs text-cyan-300 hover:underline">Approval center</Link>}>
          {pendingApprovals.length === 0 ? <p className="text-sm text-slate-400">Nothing waiting for you.</p> : (
            <ul className="space-y-2">
              {pendingApprovals.map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-3 rounded-lg bg-amber-300/5 px-3 py-2 text-sm">
                  <span className="text-slate-200">{a.title}</span>
                  <DemoTag show={a.is_demo} />
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Agent communications" action={<Link href="/communications" className="text-xs text-cyan-300 hover:underline">Communication center</Link>}>
          <ul className="space-y-2.5">
            {comms.map((m) => (
              <li key={m.id} className="text-sm">
                <div className="text-[11px] text-slate-500">{name(m.from)} → {name(m.to)} · {timeAgo(m.created_at)} <DemoTag show={m.is_demo} /></div>
                <div className="truncate text-slate-200">{m.subject}</div>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Deliverables & errors">
          <ul className="space-y-2">
            {delivs.map((d) => (
              <li key={d.id} className="flex items-center justify-between gap-2 text-sm">
                <Link href="/deliverables" className="truncate text-slate-200 hover:text-cyan-200">{d.title}</Link>
                <span className="flex shrink-0 items-center gap-1.5 text-xs text-slate-400">{d.status} <DemoTag show={d.is_demo} /></span>
              </li>
            ))}
            {errors.map((e) => (
              <li key={e.id} className="flex items-start gap-2 text-sm text-red-200">
                <Icon name="alert" className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{name(e.actor)}: {e.message}</span>
                <DemoTag show={e.is_demo} />
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Modal open={creating} onClose={() => setCreating(false)} title="New task">
        <AssignTaskForm onDone={() => setCreating(false)} />
      </Modal>
      {openTask && <TaskDetail taskId={openTask} onClose={() => setOpenTask(null)} />}
    </div>
  );
}
