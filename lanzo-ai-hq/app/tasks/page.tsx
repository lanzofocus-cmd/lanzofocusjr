"use client";
import { useMemo, useState } from "react";
import { useHQ } from "@/lib/database/client";
import { TASK_STATUSES, type TaskStatus } from "@/lib/database/schema";
import { Button, DemoTag, Empty, Icon, Modal, PageHeader, PriorityPill, TaskStatusPill, inputCls } from "@/components/ui/primitives";
import { AssignTaskForm } from "@/components/employee-panels/forms";
import { TaskControls, TaskDetail } from "@/components/employee-panels/TaskControls";
import { TASK_STATUS_META, timeAgo } from "@/lib/utilities/status";

export default function Tasks() {
  const snap = useHQ((s) => s.snap);
  const [status, setStatus] = useState<TaskStatus | "all" | "open">("open");
  const [agent, setAgent] = useState("all");
  const [q, setQ] = useState("");
  const [creating, setCreating] = useState(false);
  const [openTask, setOpenTask] = useState<string | null>(null);

  const rows = useMemo(() => {
    if (!snap) return [];
    return snap.tasks
      .filter((t) => (status === "all" ? true : status === "open" ? !["completed", "cancelled", "approved"].includes(t.status) : t.status === status))
      .filter((t) => agent === "all" || t.assigned_agent_id === agent)
      .filter((t) => !q || `${t.title} ${t.description}`.toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => b.created_at.localeCompare(a.created_at));
  }, [snap, status, agent, q]);

  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const name = (id: string | null) => (id ? (snap.agents.find((a) => a.id === id)?.name ?? id) : "Unassigned");
  const counts = Object.fromEntries(TASK_STATUSES.map((s) => [s, snap.tasks.filter((t) => t.status === s).length]));

  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader title="Task management" subtitle="Create, assign, prioritise and control work. Status changes follow a strict state machine; only workers move tasks into progress." action={<Button onClick={() => setCreating(true)}><Icon name="plus" /> New task</Button>} />

      <div className="mb-4 flex flex-wrap gap-1.5">
        {(["open", "all", ...TASK_STATUSES] as const).map((s) => (
          <button key={s} onClick={() => setStatus(s)} className={`rounded-lg px-2.5 py-1 text-xs transition ${status === s ? "bg-cyan-400/15 text-cyan-100 ring-1 ring-cyan-400/40" : "bg-white/[0.03] text-slate-400 hover:text-slate-200"}`}>
            {s === "open" ? "Open" : s === "all" ? "All" : TASK_STATUS_META[s].label} {s !== "open" && s !== "all" && <span className="text-slate-500">{counts[s]}</span>}
          </button>
        ))}
      </div>
      <div className="mb-4 flex flex-wrap gap-2">
        <input className={`${inputCls} max-w-xs`} placeholder="Search tasks…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search tasks" />
        <select className={`${inputCls} max-w-[200px]`} value={agent} onChange={(e) => setAgent(e.target.value)} aria-label="Filter by employee">
          <option value="all">All employees</option>
          {snap.agents.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}
        </select>
      </div>

      {rows.length === 0 ? <Empty>No tasks match these filters.</Empty> : (
        <div className="glass overflow-x-auto rounded-2xl">
          <table className="w-full min-w-[860px] text-sm">
            <thead>
              <tr className="border-b border-white/5 text-left text-[10px] uppercase tracking-wider text-slate-500">
                <th className="px-4 py-3 font-semibold">Task</th>
                <th className="px-4 py-3 font-semibold">Assigned</th>
                <th className="px-4 py-3 font-semibold">Priority</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Depends on</th>
                <th className="px-4 py-3 font-semibold">Created</th>
                <th className="px-4 py-3 font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {rows.map((t) => (
                <tr key={t.id} className="hover:bg-white/[0.02]" data-task-row={t.id}>
                  <td className="max-w-[280px] px-4 py-3">
                    <button onClick={() => setOpenTask(t.id)} className="block truncate text-left font-medium text-slate-100 hover:text-cyan-200">{t.title}</button>
                    <span className="flex items-center gap-1.5 text-[11px] text-slate-500"><span className="font-mono">{t.id}</span> <DemoTag show={t.is_demo} /></span>
                  </td>
                  <td className="px-4 py-3 text-slate-300">{name(t.assigned_agent_id)}{t.delegated_via_manager && <span className="text-xs text-slate-500"> (delegate)</span>}</td>
                  <td className="px-4 py-3"><PriorityPill p={t.priority} /></td>
                  <td className="px-4 py-3"><TaskStatusPill status={t.status} paused={t.paused} /></td>
                  <td className="px-4 py-3 text-xs text-slate-400">{t.dependencies.length ? t.dependencies.map((d) => snap.tasks.find((x) => x.id === d)?.title ?? d).join(", ") : "—"}</td>
                  <td className="px-4 py-3 text-xs text-slate-400">{timeAgo(t.created_at)}</td>
                  <td className="px-4 py-3"><TaskControls task={t} compact /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={creating} onClose={() => setCreating(false)} title="New task">
        <AssignTaskForm onDone={() => setCreating(false)} />
      </Modal>
      {openTask && <TaskDetail taskId={openTask} onClose={() => setOpenTask(null)} />}
    </div>
  );
}
