"use client";
/**
 * Minimal single-series charts. One hue (magnitude), values in text ink, hover tooltip on
 * each mark, and every chart has an equivalent table/list reading so colour is never the only cue.
 */
import { useState } from "react";

export function BarList({ rows, format = (v) => String(v), empty = "No data yet." }: { rows: { label: string; value: number; sub?: string }[]; format?: (v: number) => string; empty?: string }) {
  const max = Math.max(0, ...rows.map((r) => r.value));
  if (!rows.length || max === 0) return <p className="text-sm text-slate-400">{empty}</p>;
  return (
    <ul className="space-y-2.5">
      {rows.map((r) => (
        <li key={r.label} title={`${r.label}: ${format(r.value)}`}>
          <div className="mb-1 flex items-baseline justify-between gap-3 text-sm">
            <span className="truncate text-slate-300">
              {r.label} {r.sub && <span className="text-xs text-slate-500">{r.sub}</span>}
            </span>
            <span className="tabular-nums text-slate-100">{format(r.value)}</span>
          </div>
          <div className="h-2 rounded bg-white/[0.04]">
            <div className="h-2 rounded bg-cyan-400/80" style={{ width: `${(r.value / max) * 100}%`, minWidth: r.value > 0 ? 4 : 0 }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

export function Columns({ rows, format = (v) => String(v), height = 140 }: { rows: { label: string; value: number }[]; format?: (v: number) => string; height?: number }) {
  const [hover, setHover] = useState<number | null>(null);
  const max = Math.max(0, ...rows.map((r) => r.value));
  return (
    <div>
      <div className="relative flex items-end gap-[2px] border-b border-white/10" style={{ height }} onMouseLeave={() => setHover(null)}>
        {rows.map((r, i) => (
          <div key={r.label} className="group relative flex h-full flex-1 items-end" onMouseEnter={() => setHover(i)} aria-label={`${r.label}: ${format(r.value)}`}>
            <div className={`w-full rounded-t-[4px] transition ${hover === i ? "bg-cyan-300" : "bg-cyan-400/70"}`} style={{ height: max ? `${(r.value / max) * 100}%` : 0, minHeight: r.value > 0 ? 3 : 0 }} />
          </div>
        ))}
        {hover != null && (
          <div className="pointer-events-none absolute -top-2 z-10 -translate-y-full rounded-lg border border-white/10 bg-slate-950/95 px-2.5 py-1.5 text-xs shadow-xl" style={{ left: `${((hover + 0.5) / rows.length) * 100}%`, transform: "translate(-50%, -100%)" }}>
            <div className="text-slate-400">{rows[hover].label}</div>
            <div className="font-semibold tabular-nums text-white">{format(rows[hover].value)}</div>
          </div>
        )}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-500">
        <span>{rows[0]?.label}</span>
        <span>{rows[rows.length - 1]?.label}</span>
      </div>
    </div>
  );
}
