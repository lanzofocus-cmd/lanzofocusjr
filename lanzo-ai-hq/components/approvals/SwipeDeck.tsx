"use client";
import { useEffect, useRef, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { DemoTag, Icon } from "@/components/ui/primitives";
import type { Approval } from "@/lib/database/schema";

const THRESHOLD = 110;

/** Pending approvals as a card stack: swipe right to approve, left to reject. */
export function SwipeDeck({ approvals }: { approvals: Approval[] }) {
  const snap = useHQ((s) => s.snap)!;
  const [dx, setDx] = useState(0);
  const [leaving, setLeaving] = useState<0 | 1 | -1>(0);
  const start = useRef<{ x: number; id: number } | null>(null);
  const top = approvals[0];
  const decide = async (dir: 1 | -1 | 0) => {
    if (!top || leaving) return;
    const decision = dir === 1 ? "approved" : dir === -1 ? "rejected" : "revision_requested";
    setLeaving(dir === 0 ? -1 : dir);
    setDx(dir === 0 ? 0 : dir * 600);
    await api(`/api/approvals/${top.id}`, "PATCH", { decision }, dir === 1 ? "Approved" : dir === -1 ? "Rejected" : "Revision requested");
    setLeaving(0);
    setDx(0);
  };
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest("input,textarea,select")) return;
      if (e.key === "ArrowRight") decide(1);
      if (e.key === "ArrowLeft") decide(-1);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  if (!top) return null;
  const who = top.requested_by === "ceo" ? "CEO" : (snap.agents.find((a) => a.id === top.requested_by)?.name ?? top.requested_by);
  const tilt = Math.max(-1, Math.min(1, dx / THRESHOLD));
  return (
    <div className="mb-8" data-testid="swipe-deck">
      <div className="relative mx-auto h-[19rem] max-w-md select-none">
        {approvals.slice(1, 3).map((a, i) => (
          <div key={a.id} className="glass absolute inset-0 rounded-3xl" style={{ transform: `translateY(${(i + 1) * 10}px) scale(${1 - (i + 1) * 0.04})`, opacity: 0.6 - i * 0.25, zIndex: 1 - i }} />
        ))}
        <div
          className="glass-strong absolute inset-0 z-10 flex cursor-grab touch-pan-y flex-col rounded-3xl p-6 active:cursor-grabbing"
          style={{ transform: `translateX(${dx}px) rotate(${tilt * 8}deg)`, transition: start.current ? "none" : "transform .3s ease", opacity: leaving ? 0 : 1 }}
          onPointerDown={(e) => {
            start.current = { x: e.clientX, id: e.pointerId };
            e.currentTarget.setPointerCapture(e.pointerId);
          }}
          onPointerMove={(e) => start.current && setDx(e.clientX - start.current.x)}
          onPointerUp={() => {
            const d = dx;
            start.current = null;
            if (Math.abs(d) > THRESHOLD) decide(d > 0 ? 1 : -1);
            else setDx(0);
          }}
          onPointerCancel={() => {
            start.current = null;
            setDx(0);
          }}
          data-testid="swipe-card"
        >
          <span className="pointer-events-none absolute left-5 top-5 rounded-lg border-2 border-emerald-400 px-2 py-0.5 text-sm font-black text-emerald-300" style={{ opacity: Math.max(0, tilt) }}>APPROVE</span>
          <span className="pointer-events-none absolute right-5 top-5 rounded-lg border-2 border-red-400 px-2 py-0.5 text-sm font-black text-red-300" style={{ opacity: Math.max(0, -tilt) }}>REJECT</span>
          <p className="mt-8 text-xs text-slate-400">
            Requested by {who} · {approvals.length} waiting <DemoTag show={top.is_demo} />
          </p>
          <h3 className="mt-2 text-lg font-semibold leading-snug text-white">{top.title}</h3>
          <p className="mt-2 line-clamp-6 whitespace-pre-wrap text-sm text-slate-300">{top.details}</p>
          <p className="mt-auto text-center text-[11px] text-slate-500">Swipe right to approve, left to reject</p>
        </div>
      </div>
      <div className="mt-5 flex items-center justify-center gap-5">
        <button onClick={() => decide(-1)} className="flex h-14 w-14 items-center justify-center rounded-full border border-red-400/40 bg-red-500/10 text-red-200 hover:bg-red-500/20" aria-label="Reject" data-testid="swipe-reject">
          <Icon name="x" className="h-6 w-6" />
        </button>
        <button onClick={() => decide(0)} className="flex h-11 w-11 items-center justify-center rounded-full border border-orange-300/40 bg-orange-400/10 text-orange-200 hover:bg-orange-400/20" aria-label="Request revision" title="Request revision">
          <Icon name="retry" className="h-5 w-5" />
        </button>
        <button onClick={() => decide(1)} className="flex h-14 w-14 items-center justify-center rounded-full border border-emerald-400/40 bg-emerald-500/10 text-emerald-200 hover:bg-emerald-500/20" aria-label="Approve" data-testid="swipe-approve">
          <Icon name="check" className="h-6 w-6" />
        </button>
      </div>
    </div>
  );
}
