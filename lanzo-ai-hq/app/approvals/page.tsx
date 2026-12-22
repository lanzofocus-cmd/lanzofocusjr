"use client";
import { useEffect, useState } from "react";
import { QueryParam } from "@/components/ui/QueryParam";
import { api, useHQ } from "@/lib/database/client";
import { Button, DemoTag, Empty, PageHeader, Pill, inputCls } from "@/components/ui/primitives";
import type { Approval } from "@/lib/database/schema";
import { timeAgo } from "@/lib/utilities/status";
import { SwipeDeck } from "@/components/approvals/SwipeDeck";

const KIND_LABEL: Record<Approval["kind"], string> = { external_publish: "External publishing", external_spend: "External spending", delete_files: "Delete files", permission_change: "Permission change", deliverable_signoff: "Deliverable sign-off", other: "Other" };
const STATUS_COLOR = { pending: "#fbbf24", approved: "#34d399", rejected: "#f87171", revision_requested: "#fb923c" } as const;

export default function Approvals() {
  const snap = useHQ((s) => s.snap);
  const [target, setTarget] = useState<string | null>(null);
  // Swipe cards by default on touch screens (phones, iPads); the full list on desktop.
  const [swipe, setSwipe] = useState(false);
  useEffect(() => setSwipe(window.matchMedia("(pointer: coarse)").matches), []);
  const loaded = !!snap;
  useEffect(() => {
    if (!target || !loaded) return;
    document.querySelector(`[data-approval="${CSS.escape(target)}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [target, loaded]);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const pending = snap.approvals.filter((a) => a.status === "pending");
  const decided = snap.approvals.filter((a) => a.status !== "pending").sort((a, b) => (b.decided_at ?? "").localeCompare(a.decided_at ?? ""));
  return (
    <div className="mx-auto max-w-5xl">
      {/* Deep link from a notification: /approvals?approval=<id> scrolls to and highlights it. */}
      <QueryParam name="approval" onValue={setTarget} />
      <PageHeader title="Approval center" subtitle="Sensitive or irreversible actions wait here for you: external publishing, external spending, deleting files and permission changes. Nothing in this list runs without your decision." />
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-200">Waiting for you ({pending.length})</h2>
        {pending.length > 0 && (
          <button onClick={() => setSwipe((v) => !v)} className="min-h-9 rounded-full border border-white/10 px-3 text-xs text-slate-300 hover:bg-white/5" data-testid="swipe-toggle">
            {swipe ? "Show as list" : "Swipe mode"}
          </button>
        )}
      </div>
      {pending.length === 0 ? <Empty>No pending requests.</Empty> : swipe && !target ? <SwipeDeck approvals={pending} /> : <div className="space-y-4">{pending.map((a) => <ApprovalCard key={a.id} a={a} highlight={a.id === target} />)}</div>}
      <h2 className="mb-3 mt-10 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Decided</h2>
      {decided.length === 0 ? <Empty>No decisions yet.</Empty> : <div className="space-y-3">{decided.map((a) => <ApprovalCard key={a.id} a={a} highlight={a.id === target} />)}</div>}
    </div>
  );
}

function ApprovalCard({ a, highlight }: { a: Approval; highlight?: boolean }) {
  const snap = useHQ((s) => s.snap)!;
  const [note, setNote] = useState("");
  const who = a.requested_by === "ceo" ? "CEO" : (snap.agents.find((x) => x.id === a.requested_by)?.name ?? a.requested_by);
  const decide = (decision: string, msg: string) => api(`/api/approvals/${a.id}`, "PATCH", { decision, note: note || undefined }, msg);
  return (
    <div className={`glass scroll-mt-24 rounded-2xl p-5 ${highlight ? "ring-2 ring-cyan-400/70 shadow-[0_0_40px_-10px_rgba(34,211,238,.8)]" : ""}`} data-approval={a.id} data-highlight={highlight ? "true" : undefined}>
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">
        <Pill color={STATUS_COLOR[a.status]}>{a.status.replace("_", " ")}</Pill>
        <span>{KIND_LABEL[a.kind]}</span> · <span>requested by {who}</span> · <span>{timeAgo(a.created_at)}</span>
        <DemoTag show={a.is_demo} />
      </div>
      <h3 className="mt-2 font-medium text-white">{a.title}</h3>
      <p className="mt-1 whitespace-pre-wrap text-sm text-slate-300">{a.details}</p>
      {Object.keys(a.payload).length > 0 && <pre className="mt-3 overflow-x-auto rounded-lg bg-slate-950/70 p-3 text-xs text-slate-400">{JSON.stringify(a.payload, null, 2)}</pre>}
      {a.status === "pending" ? (
        <div className="mt-4 space-y-3">
          <input className={inputCls} placeholder="Note (optional, sent with your decision)" value={note} onChange={(e) => setNote(e.target.value)} aria-label="Decision note" />
          <div className="grid grid-cols-1 gap-2 sm:flex sm:flex-wrap">
            <Button onClick={() => decide("approved", "Approved")}>Approve</Button>
            <Button variant="ghost" onClick={() => decide("revision_requested", "Revision requested")}>Request revision</Button>
            <Button variant="danger" onClick={() => decide("rejected", "Rejected")}>Reject</Button>
          </div>
        </div>
      ) : (
        <p className="mt-3 text-xs text-slate-500">Decided {a.decided_at ? timeAgo(a.decided_at) : ""}{a.decision_note ? ` · "${a.decision_note}"` : ""}</p>
      )}
    </div>
  );
}
