"use client";
import { useMemo, useState } from "react";
import { useHQ } from "@/lib/database/client";
import { Card, DemoTag, Empty, PageHeader, Pill } from "@/components/ui/primitives";
import { InstructionForm } from "@/components/employee-panels/forms";
import { timeAgo } from "@/lib/utilities/status";

const KIND_COLOR: Record<string, string> = { instruction: "#38bdf8", handoff: "#a78bfa", deliverable: "#34d399", feedback: "#f472b6", problem_report: "#f87171", clarification_request: "#fbbf24", assistance_request: "#fb923c", status_update: "#94a3b8" };

export default function Communications() {
  const snap = useHQ((s) => s.snap);
  const [who, setWho] = useState("all");
  const [to, setTo] = useState("agent-manager");
  const msgs = useMemo(() => (snap ? [...snap.messages].filter((m) => who === "all" || m.from === who || m.to === who).sort((a, b) => b.created_at.localeCompare(a.created_at)) : []), [snap, who]);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const name = (id: string) => (id === "ceo" ? "CEO" : (snap.agents.find((a) => a.id === id)?.name ?? id));
  const task = (id: string | null) => (id ? snap.tasks.find((t) => t.id === id)?.title : null);

  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Communication center" subtitle="Every structured message between the CEO and employees, and between employees. Agents only message each other through recorded handoffs; nothing here is generated for show." />
      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <div>
          <div className="mb-3 flex flex-wrap gap-1.5">
            {["all", "ceo", ...snap.agents.map((a) => a.id)].map((id) => (
              <button key={id} onClick={() => setWho(id)} className={`rounded-lg px-2.5 py-1 text-xs ${who === id ? "bg-cyan-400/15 text-cyan-100 ring-1 ring-cyan-400/40" : "bg-white/[0.03] text-slate-400 hover:text-slate-200"}`}>
                {id === "all" ? "Everyone" : name(id)}
              </button>
            ))}
          </div>
          {msgs.length === 0 ? <Empty>No messages yet.</Empty> : (
            <ul className="space-y-3">
              {msgs.map((m) => (
                <li key={m.id} className="glass rounded-2xl p-4">
                  <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
                    <span className="font-semibold text-white">{name(m.from)}</span> → <span className="font-semibold text-white">{name(m.to)}</span>
                    <Pill color={KIND_COLOR[m.kind] ?? "#94a3b8"}>{m.kind.replace("_", " ")}</Pill>
                    <span>{timeAgo(m.created_at)}</span>
                    <DemoTag show={m.is_demo} />
                  </div>
                  <div className="mt-2 text-sm font-medium text-slate-100">{m.subject}</div>
                  <p className="mt-1 whitespace-pre-wrap text-sm text-slate-300">{m.body}</p>
                  {task(m.task_id) && <div className="mt-2 text-xs text-slate-500">Task: {task(m.task_id)}</div>}
                </li>
              ))}
            </ul>
          )}
        </div>
        <Card title="Message an employee" className="h-fit">
          <select className="mb-3 w-full rounded-lg border border-white/10 bg-slate-950/60 px-3 py-2 text-sm" value={to} onChange={(e) => setTo(e.target.value)} aria-label="Recipient">
            {snap.agents.map((a) => <option key={a.id} value={a.id}>{a.name} · {a.title}</option>)}
          </select>
          <InstructionForm agentId={to} />
          <p className="mt-3 text-xs text-slate-500">Messages are stored and delivered to the employee&apos;s inbox. Replies come from AI workers (Phase 2).</p>
        </Card>
      </div>
    </div>
  );
}
