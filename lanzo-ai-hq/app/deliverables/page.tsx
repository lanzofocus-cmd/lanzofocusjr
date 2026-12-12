"use client";
import { useState } from "react";
import { useHQ } from "@/lib/database/client";
import { DemoTag, Empty, Modal, PageHeader, Pill } from "@/components/ui/primitives";
import { timeAgo } from "@/lib/utilities/status";

const STATUS_COLOR: Record<string, string> = { draft: "#94a3b8", submitted: "#38bdf8", under_review: "#818cf8", approved: "#34d399", rejected: "#f87171", revision_requested: "#fbbf24" };

export default function Deliverables() {
  const snap = useHQ((s) => s.snap);
  const [open, setOpen] = useState<string | null>(null);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const list = [...snap.deliverables].sort((a, b) => b.created_at.localeCompare(a.created_at));
  const d = list.find((x) => x.id === open);
  const name = (id: string) => snap.agents.find((a) => a.id === id)?.name ?? id;
  return (
    <div className="mx-auto max-w-6xl">
      <PageHeader title="Deliverables" subtitle="Research reports, scripts, plans and reports submitted by employees, with version and review status." />
      {list.length === 0 ? <Empty>No deliverables yet. Deliverables appear when AI workers submit work (Phase 2).</Empty> : (
        <div className="grid gap-4 md:grid-cols-2">
          {list.map((x) => (
            <button key={x.id} onClick={() => setOpen(x.id)} className="glass rounded-2xl p-5 text-left transition hover:border-cyan-300/40">
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <Pill color={STATUS_COLOR[x.status]}>{x.status.replace("_", " ")}</Pill>
                <span>{x.type.replace("_", " ")} · v{x.version}</span>
                <DemoTag show={x.is_demo} />
              </div>
              <div className="mt-2 font-medium text-white">{x.title}</div>
              <div className="mt-1 text-xs text-slate-500">by {name(x.agent_id)} · {timeAgo(x.created_at)}</div>
              {x.review_notes && <div className="mt-2 text-xs text-amber-200/90">QC: {x.review_notes}</div>}
            </button>
          ))}
        </div>
      )}
      {d && (
        <Modal open onClose={() => setOpen(null)} title={`${d.title} (v${d.version})`} wide>
          <div className="mb-3 flex items-center gap-2 text-xs text-slate-400">
            <Pill color={STATUS_COLOR[d.status]}>{d.status.replace("_", " ")}</Pill> by {name(d.agent_id)} <DemoTag show={d.is_demo} />
          </div>
          {d.review_notes && <p className="mb-3 rounded-lg bg-amber-300/10 p-3 text-sm text-amber-100">Review notes: {d.review_notes}</p>}
          <pre className="whitespace-pre-wrap rounded-xl bg-slate-950/70 p-4 font-sans text-sm leading-relaxed text-slate-200">{d.content}</pre>
        </Modal>
      )}
    </div>
  );
}
