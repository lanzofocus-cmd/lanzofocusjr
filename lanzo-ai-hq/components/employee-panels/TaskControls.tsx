"use client";
/** Task action buttons. Only actions valid for the task's current status are offered,
 *  and the server enforces the same rules (backend/execution/task-state.ts). */
import { useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { canCancel, canPause } from "@/backend/execution/task-state";
import type { Task } from "@/lib/database/schema";
import { Button, DemoTag, Icon, Modal, PriorityPill, TaskStatusPill } from "@/components/ui/primitives";
import { timeAgo } from "@/lib/utilities/status";

export function TaskControls({ task, compact }: { task: Task; compact?: boolean }) {
  const act = (action: string, ok: string, extra: Record<string, unknown> = {}) => api(`/api/tasks/${task.id}`, "PATCH", { action, ...extra }, ok);
  const size = compact ? "sm" : "md";
  return (
    <div className="flex flex-wrap gap-2">
      {!task.paused && canPause(task.status) && (
        <Button size={size} variant="ghost" onClick={() => act("pause", "Task paused")}>
          <Icon name="pause" className="h-3 w-3" /> Pause
        </Button>
      )}
      {task.paused && (
        <Button size={size} variant="ghost" onClick={() => act("resume", "Task resumed")}>
          <Icon name="play" className="h-3 w-3" /> Resume
        </Button>
      )}
      {task.status === "under_review" && (
        <>
          <Button size={size} onClick={() => act("approve", "Approved")}>Approve</Button>
          <Button size={size} variant="danger" onClick={() => act("reject", "Rejected")}>Reject</Button>
        </>
      )}
      {task.status === "failed" && (
        <Button size={size} variant="ghost" onClick={() => act("retry", "Re-queued")}>
          <Icon name="retry" className="h-3 w-3" /> Retry
        </Button>
      )}
      {canCancel(task.status) && (
        <Button
          size={size}
          variant="danger"
          onClick={() => {
            if (confirm(`Cancel "${task.title}"? This cannot be undone.`)) act("cancel", "Task cancelled");
          }}
        >
          <Icon name="stop" className="h-3 w-3" /> Cancel
        </Button>
      )}
    </div>
  );
}

export function TaskDetail({ taskId, onClose }: { taskId: string | null; onClose: () => void }) {
  const snap = useHQ((s) => s.snap);
  const [reassign, setReassign] = useState("");
  const task = snap?.tasks.find((t) => t.id === taskId);
  if (!snap || !task) return null;
  const agent = snap.agents.find((a) => a.id === task.assigned_agent_id);
  const events = snap.task_events.filter((e) => e.task_id === task.id).sort((a, b) => a.created_at.localeCompare(b.created_at));
  const deps = task.dependencies.map((d) => snap.tasks.find((t) => t.id === d)).filter(Boolean) as Task[];
  const subs = snap.tasks.filter((t) => t.parent_task_id === task.id);
  const deliverables = snap.deliverables.filter((d) => d.task_id === task.id);
  const name = (id: string) => (id === "ceo" ? "CEO" : id === "system" ? "System" : (snap.agents.find((a) => a.id === id)?.name ?? id));

  return (
    <Modal open onClose={onClose} title={task.title} wide>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
          <TaskStatusPill status={task.status} paused={task.paused} />
          <PriorityPill p={task.priority} />
          <DemoTag show={task.is_demo} />
          <span className="font-mono text-slate-500">{task.id}</span>
        </div>
        {task.description && <p className="whitespace-pre-wrap text-sm text-slate-300">{task.description}</p>}
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          {[
            ["Assigned", agent ? agent.name : "Unassigned"],
            ["Created", new Date(task.created_at).toLocaleString()],
            ["Started", task.started_at ? new Date(task.started_at).toLocaleString() : "—"],
            ["Completed", task.completed_at ? new Date(task.completed_at).toLocaleString() : "—"],
            ["Deadline", task.deadline ? new Date(task.deadline).toLocaleString() : "—"],
            ["Budget", task.budget_usd != null ? `$${task.budget_usd.toFixed(2)}` : `Default ($${snap.settings.per_task_limit_usd.toFixed(2)})`],
            ["Via Manager", task.delegated_via_manager ? "Yes" : "No"],
          ].map(([k, v]) => (
            <div key={k}>
              <dt className="text-[10px] uppercase tracking-wider text-slate-500">{k}</dt>
              <dd className="text-slate-200">{v}</dd>
            </div>
          ))}
        </dl>
        <TaskControls task={task} />
        {!["completed", "cancelled", "in_progress", "approved"].includes(task.status) && (
          <div className="flex gap-2">
            <select aria-label="Reassign to" className="rounded-lg border border-white/10 bg-slate-950/60 px-3 py-1.5 text-sm" value={reassign} onChange={(e) => setReassign(e.target.value)}>
              <option value="">Reassign to…</option>
              {snap.agents.filter((a) => a.enabled && a.id !== task.assigned_agent_id).map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
            <Button size="sm" variant="subtle" disabled={!reassign} onClick={() => api(`/api/tasks/${task.id}`, "PATCH", { action: "assign", agent_id: reassign }, "Reassigned").then(() => setReassign(""))}>
              Reassign
            </Button>
          </div>
        )}
        {deps.length > 0 && (
          <section>
            <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Dependencies</h4>
            <ul className="space-y-1 text-sm">{deps.map((d) => <li key={d.id} className="flex items-center gap-2"><TaskStatusPill status={d.status} /> {d.title}</li>)}</ul>
          </section>
        )}
        {subs.length > 0 && (
          <section>
            <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Sub-tasks</h4>
            <ul className="space-y-1 text-sm">{subs.map((d) => <li key={d.id} className="flex items-center gap-2"><TaskStatusPill status={d.status} /> {d.title} <span className="text-slate-500">· {name(d.assigned_agent_id ?? "")}</span></li>)}</ul>
          </section>
        )}
        {task.result && (
          <section>
            <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Result</h4>
            <p className="whitespace-pre-wrap rounded-lg bg-white/5 p-3 text-sm text-slate-200">{task.result}</p>
          </section>
        )}
        {deliverables.length > 0 && (
          <section>
            <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Deliverables</h4>
            <ul className="space-y-1 text-sm">{deliverables.map((d) => <li key={d.id}>{d.title} <span className="text-slate-500">v{d.version} · {d.status}</span></li>)}</ul>
          </section>
        )}
        <section>
          <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Execution log</h4>
          <ol className="space-y-1.5 border-l border-cyan-400/20 pl-4 text-sm">
            {events.map((e) => (
              <li key={e.id} className="relative">
                <span className={`absolute -left-[21px] top-1.5 h-2 w-2 rounded-full ${e.type === "error" ? "bg-red-400" : "bg-cyan-400"}`} />
                <span className="text-slate-500">{timeAgo(e.created_at)} · {name(e.actor)} · {e.type}</span>
                <div className="text-slate-200">{e.message} <DemoTag show={e.is_demo} /></div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </Modal>
  );
}
