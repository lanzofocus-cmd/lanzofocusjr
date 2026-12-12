"use client";
/** Employee profile: identity, live status, current assignment, history, metrics, tools, actions. */
import Link from "next/link";
import { useState } from "react";
import { useHQ } from "@/lib/database/client";
import type { Agent, HQSnapshot } from "@/lib/database/schema";
import { AgentStatusPill, Button, DemoTag, EstimatedTag, Icon, Modal, TaskStatusPill } from "@/components/ui/primitives";
import { AssignTaskForm, InstructionForm } from "./forms";
import { TaskControls, TaskDetail } from "./TaskControls";
import { TOOLS } from "@/backend/permissions/policy";
import { timeAgo, usd } from "@/lib/utilities/status";

export function agentMetrics(snap: HQSnapshot, a: Agent) {
  const tasks = snap.tasks.filter((t) => t.assigned_agent_id === a.id);
  const done = tasks.filter((t) => t.status === "completed" || t.status === "approved");
  const failed = tasks.filter((t) => t.status === "failed");
  const reviewed = snap.deliverables.filter((d) => d.agent_id === a.id && (d.status === "approved" || d.status === "rejected"));
  const approvedFirst = reviewed.filter((d) => d.status === "approved");
  const cost = snap.usage.filter((u) => u.agent_id === a.id).reduce((s, u) => s + u.cost_usd, 0);
  const durations = done.filter((t) => t.started_at && t.completed_at).map((t) => Date.parse(t.completed_at!) - Date.parse(t.started_at!));
  return {
    tasks,
    done,
    failed,
    active: tasks.filter((t) => ["queued", "in_progress", "waiting", "under_review"].includes(t.status)),
    approvalRate: reviewed.length ? approvedFirst.length / reviewed.length : null,
    cost,
    avgMinutes: durations.length ? durations.reduce((s, d) => s + d, 0) / durations.length / 60000 : null,
  };
}

export function Avatar({ agent, size = 56 }: { agent: Agent; size?: number }) {
  return (
    <div className="relative shrink-0 overflow-hidden rounded-2xl" style={{ width: size, height: size, background: `radial-gradient(circle at 50% 35%, ${agent.color}55, #0b1222 70%)`, boxShadow: `0 0 24px -6px ${agent.color}, inset 0 0 0 1px ${agent.color}55` }}>
      <svg viewBox="0 0 64 64" className="h-full w-full">
        <circle cx="32" cy="26" r="11" fill="#c7d2fe" />
        <rect x="23" y="23" width="18" height="5" rx="2.5" fill={agent.color} />
        <path d="M14 60c2-12 9-18 18-18s16 6 18 18" fill="#1e293b" stroke={agent.color} strokeWidth="1.5" />
      </svg>
    </div>
  );
}

type Tab = "overview" | "tasks" | "activity" | "runs" | "tools";

export function EmployeeProfile({ agentId, onClose, embedded }: { agentId: string; onClose?: () => void; embedded?: boolean }) {
  const snap = useHQ((s) => s.snap);
  const [tab, setTab] = useState<Tab>("overview");
  const [assign, setAssign] = useState(false);
  const [openTask, setOpenTask] = useState<string | null>(null);
  if (!snap) return null;
  const a = snap.agents.find((x) => x.id === agentId);
  if (!a) return <div className="p-6 text-sm text-slate-400">Employee not found.</div>;
  const dept = snap.departments.find((d) => d.id === a.department_id);
  const m = agentMetrics(snap, a);
  const current = a.current_task_id ? snap.tasks.find((t) => t.id === a.current_task_id) : undefined;
  const demoStatus = snap.agent_status_source[a.id] === "demo";
  const events = snap.task_events.filter((e) => e.agent_id === a.id || e.actor === a.id).sort((x, y) => y.created_at.localeCompare(x.created_at)).slice(0, 20);
  const msgs = snap.messages.filter((x) => x.from === a.id || x.to === a.id).sort((x, y) => y.created_at.localeCompare(x.created_at)).slice(0, 10);
  const runs = (snap.agent_runs ?? []).filter((r) => r.agent_id === a.id).sort((x, y) => y.started_at.localeCompare(x.started_at)).slice(0, 20);
  const name = (id: string) => (id === "ceo" ? "CEO" : (snap.agents.find((x) => x.id === id)?.name ?? id));

  return (
    <div className={embedded ? "" : "flex h-full flex-col"} data-testid="employee-profile">
      <div className="flex items-start gap-4 p-5">
        <Avatar agent={a} size={64} />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <h2 className="truncate text-xl font-semibold text-white">{a.name}</h2>
            {!a.enabled && <span className="text-xs text-red-300">disabled</span>}
          </div>
          <div className="text-sm text-slate-300">{a.title}</div>
          <div className="mt-0.5 text-xs" style={{ color: dept?.color }}>{dept?.name}</div>
          <div className="mt-2 flex items-center gap-2">
            <AgentStatusPill status={a.status} />
            {demoStatus && <DemoTag />}
          </div>
        </div>
        {onClose && (
          <button onClick={onClose} aria-label="Close profile" className="rounded p-1 text-slate-400 hover:bg-white/10 hover:text-white">
            <Icon name="x" />
          </button>
        )}
      </div>

      <div className="flex gap-1 border-b border-white/5 px-5" role="tablist">
        {(["overview", "tasks", "activity", "runs", "tools"] as Tab[]).map((t) => (
          <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)} className={`border-b-2 px-3 py-2 text-xs font-semibold uppercase tracking-wider transition ${tab === t ? "border-cyan-400 text-cyan-100" : "border-transparent text-slate-500 hover:text-slate-200"}`}>
            {t}
          </button>
        ))}
      </div>

      <div className={embedded ? "space-y-5 p-5" : "flex-1 space-y-5 overflow-y-auto p-5"}>
        {tab === "overview" && (
          <>
            <section>
              <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Current assignment</h3>
              {current ? (
                <div className="rounded-xl border border-white/5 bg-white/[0.03] p-3">
                  <button className="text-left text-sm font-medium text-white hover:text-cyan-200" onClick={() => setOpenTask(current.id)}>
                    {current.title}
                  </button>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <TaskStatusPill status={current.status} paused={current.paused} />
                    <DemoTag show={current.is_demo} />
                  </div>
                  <TaskProgress snap={snap} taskId={current.id} />
                  <div className="mt-3">
                    <TaskControls task={current} compact />
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-400">No active assignment.</p>
              )}
            </section>
            <section className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {[
                ["Completed", m.done.length],
                ["Failed", m.failed.length],
                ["Active", m.active.length],
                ["QC pass rate", m.approvalRate == null ? "—" : `${Math.round(m.approvalRate * 100)}%`],
                ["Avg. time", m.avgMinutes == null ? "—" : `${Math.round(m.avgMinutes)} min`],
                ["API cost", usd(m.cost)],
              ].map(([k, v]) => (
                <div key={k as string} className="rounded-xl bg-white/[0.03] p-3">
                  <div className="text-[10px] uppercase tracking-wider text-slate-500">
                    {k} {k === "API cost" && <EstimatedTag />}
                  </div>
                  <div className="text-lg font-semibold tabular-nums text-white">{v}</div>
                </div>
              ))}
            </section>
            <section>
              <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Personality</h3>
              <p className="text-sm text-slate-300">{a.personality || "—"}</p>
            </section>
            <section>
              <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Responsibilities</h3>
              <ul className="list-inside list-disc space-y-0.5 text-sm text-slate-300">
                {a.responsibilities.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            </section>
            <section>
              <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">Send instruction</h3>
              <InstructionForm agentId={a.id} taskId={current?.id ?? null} />
            </section>
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => setAssign(true)}>
                <Icon name="plus" className="h-3.5 w-3.5" /> Assign task
              </Button>
              {!embedded && (
                <Link href={`/employees/${a.id}`} className="inline-flex items-center rounded-lg border border-cyan-400/25 px-4 py-2 text-sm text-cyan-100 hover:bg-cyan-400/10">
                  Full profile
                </Link>
              )}
            </div>
          </>
        )}

        {tab === "tasks" && (
          <ul className="space-y-2">
            {m.tasks.length === 0 && <li className="text-sm text-slate-400">No tasks yet.</li>}
            {[...m.tasks].sort((x, y) => y.created_at.localeCompare(x.created_at)).map((t) => (
              <li key={t.id}>
                <button onClick={() => setOpenTask(t.id)} className="flex w-full items-center justify-between gap-3 rounded-lg bg-white/[0.03] px-3 py-2 text-left hover:bg-white/[0.06]">
                  <span className="min-w-0 truncate text-sm text-slate-200">{t.title}</span>
                  <span className="flex shrink-0 items-center gap-1.5">
                    <DemoTag show={t.is_demo} />
                    <TaskStatusPill status={t.status} paused={t.paused} />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}

        {tab === "activity" && (
          <>
            <ol className="space-y-2 border-l border-cyan-400/20 pl-4">
              {events.length === 0 && <li className="text-sm text-slate-400">No recorded activity.</li>}
              {events.map((e) => (
                <li key={e.id} className="text-sm">
                  <div className="text-[11px] text-slate-500">{timeAgo(e.created_at)} · {e.type}</div>
                  <div className="text-slate-200">{e.message} <DemoTag show={e.is_demo} /></div>
                </li>
              ))}
            </ol>
            <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Messages</h3>
            <ul className="space-y-2">
              {msgs.length === 0 && <li className="text-sm text-slate-400">No messages.</li>}
              {msgs.map((x) => (
                <li key={x.id} className="rounded-lg bg-white/[0.03] p-2.5 text-sm">
                  <div className="text-[11px] text-slate-500">{name(x.from)} → {name(x.to)} · {x.kind.replace("_", " ")} · {timeAgo(x.created_at)} <DemoTag show={x.is_demo} /></div>
                  <div className="text-slate-200">{x.body}</div>
                </li>
              ))}
            </ul>
          </>
        )}

        {tab === "runs" && (
          <div data-testid="execution-log">
            <p className="mb-2 text-xs text-slate-400">Execution log: every AI run of {a.name}, with the model, tokens, cost and each tool call. Written only by the background worker.</p>
            {runs.length === 0 ? (
              <div className="rounded-lg border border-white/10 bg-white/[0.03] p-3 text-sm text-slate-300">
                No AI runs yet. {snap.worker_online ? "The worker is online; runs appear here as tasks are processed." : "Paid AI execution is off: no background worker is running, so nothing is billed and no work is simulated."}
              </div>
            ) : (
              <ul className="space-y-2">
                {runs.map((r) => (
                  <li key={r.id} className="rounded-lg bg-white/[0.03] px-3 py-2 text-sm">
                    <div className="flex items-center justify-between gap-2">
                      <span className={`text-xs font-semibold uppercase ${r.status === "succeeded" ? "text-emerald-300" : r.status === "running" ? "text-cyan-300" : r.status === "blocked" ? "text-amber-300" : "text-red-300"}`}>{r.status}</span>
                      <span className="text-[11px] text-slate-500">{timeAgo(r.started_at)} · {r.model || "no model call"} · ${r.cost_usd.toFixed(4)} · {r.input_tokens + r.output_tokens} tokens</span>
                    </div>
                    <div className="text-xs text-slate-300">{snap.tasks.find((t) => t.id === r.task_id)?.title ?? r.task_id}</div>
                    {r.tool_calls.length > 0 && <div className="mt-1 text-[11px] text-slate-400">Tools: {r.tool_calls.map((c) => `${c.name}${c.ok ? "" : " (refused)"}`).join(", ")}</div>}
                    {r.error && <div className="mt-1 text-[11px] text-red-300">{r.error}</div>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {tab === "tools" && (
          <ul className="space-y-2">
            {a.tools.map((t) => (
              <li key={t} className="rounded-lg bg-white/[0.03] px-3 py-2 text-sm">
                <div className="flex items-center justify-between">
                  <code className="text-cyan-200">{t}</code>
                  <span className="flex gap-1.5">
                    {TOOLS[t]?.requiresApproval && <span className="rounded bg-amber-300/15 px-1.5 text-[10px] font-semibold text-amber-200">CEO APPROVAL</span>}
                    {!TOOLS[t]?.implemented && <span className="rounded bg-white/5 px-1.5 text-[10px] font-semibold text-slate-400">NOT BUILT</span>}
                  </span>
                </div>
                <div className="text-xs text-slate-400">{TOOLS[t]?.description}</div>
              </li>
            ))}
            <li className="text-xs text-slate-500">
              Change permissions on the <Link className="text-cyan-300 underline" href={`/employees/${a.id}`}>full profile</Link>. Granting new tools requires approval.
            </li>
          </ul>
        )}
      </div>

      <Modal open={assign} onClose={() => setAssign(false)} title={`Assign a task to ${a.name}`}>
        <AssignTaskForm agentId={a.id} onDone={() => setAssign(false)} />
      </Modal>
      {openTask && <TaskDetail taskId={openTask} onClose={() => setOpenTask(null)} />}
    </div>
  );
}

/** Progress of a project = share of its sub-tasks that are done. Single tasks show their stage. */
export function TaskProgress({ snap, taskId }: { snap: HQSnapshot; taskId: string }) {
  const subs = snap.tasks.filter((t) => t.parent_task_id === taskId);
  if (!subs.length) return null;
  const done = subs.filter((t) => t.status === "completed" || t.status === "approved").length;
  const pct = Math.round((done / subs.length) * 100);
  return (
    <div className="mt-3">
      <div className="mb-1 flex justify-between text-[11px] text-slate-400">
        <span>{done}/{subs.length} sub-tasks done</span>
        <span>{pct}%</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-white/5">
        <div className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-blue-500" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
