"use client";
/** Lightweight 2D floor plan of the office: the default on phones and the fallback without WebGL. */
import { useEffect, useState } from "react";
import type { HQSnapshot, OfficeState } from "@/lib/database/schema";
import { AGENT_STATUS_META } from "@/lib/utilities/status";

export function FloorPlan({ snap, layout, selectedId, onSelect }: { snap: HQSnapshot; layout: OfficeState["workstations"]; selectedId: string | null; onSelect: (id: string) => void }) {
  // Portrait screens get the plan turned 90° so it fills the screen; labels stay upright.
  const [portrait, setPortrait] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(orientation: portrait)");
    const on = () => setPortrait(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  // World (x, z) -> plan (u, v). Portrait: u = -z, v = x.
  const P = (x: number, z: number) => (portrait ? { u: -z, v: x } : { u: x, v: z });
  const zs = snap.departments.map((d) => {
    const c = P(d.zone.x, d.zone.z);
    return portrait ? { x: c.u, z: c.v, w: d.zone.d, d: d.zone.w } : d.zone;
  });
  const minX = Math.min(...zs.map((z) => z.x - z.w / 2)) - 1;
  const maxX = Math.max(...zs.map((z) => z.x + z.w / 2)) + 1;
  const minZ = Math.min(...zs.map((z) => z.z - z.d / 2)) - 1;
  const maxZ = Math.max(...zs.map((z) => z.z + z.d / 2)) + 1;
  const W = maxX - minX;
  const D = maxZ - minZ;

  return (
    <div className="grid h-full w-full place-items-center overflow-auto p-3 pt-24 pb-28 sm:p-10" data-testid="floor-plan">
      <svg viewBox={`${minX} ${minZ} ${W} ${D}`} className="h-auto max-h-full w-full max-w-5xl" role="img" aria-label="Office floor plan">
        <defs>
          <pattern id="fp-grid" width="1" height="1" patternUnits="userSpaceOnUse">
            <path d="M1 0H0V1" fill="none" stroke="#22d3ee" strokeOpacity="0.06" strokeWidth="0.03" />
          </pattern>
        </defs>
        <rect x={minX} y={minZ} width={W} height={D} rx={0.6} fill="#050b18" stroke="#22d3ee" strokeOpacity="0.2" strokeWidth="0.08" />
        <rect x={minX} y={minZ} width={W} height={D} fill="url(#fp-grid)" />
        {snap.departments.map((d, i) => {
          const z = zs[i];
          return (
            <g key={d.id}>
              <rect x={z.x - z.w / 2} y={z.z - z.d / 2} width={z.w} height={z.d} rx={0.4} fill={d.color} fillOpacity="0.06" stroke={d.color} strokeOpacity="0.5" strokeWidth="0.06" />
              <text x={z.x - z.w / 2 + 0.4} y={z.z - z.d / 2 + 0.9} fill={d.color} fontSize="0.6" fontWeight="700" letterSpacing="0.06">
                {d.name.toUpperCase()}
              </text>
            </g>
          );
        })}
        {snap.agents.map((a) => {
          const w = layout[a.id];
          if (!w) return null;
          const m = AGENT_STATUS_META[a.status];
          const sel = selectedId === a.id;
          const c = P(w.x, w.z);
          const deg = (-w.rot * 180) / Math.PI + (portrait ? -90 : 0);
          return (
            <g key={a.id} transform={`translate(${c.u} ${c.v})`} onClick={() => onSelect(a.id)} className="cursor-pointer" data-plan-agent={a.id} role="button" aria-label={`${a.name}, ${m.label}`}>
              <rect x={-1.1} y={-0.45} width={2.2} height={0.9} rx={0.15} fill="#0b1628" stroke={sel ? "#67e8f9" : "#1e3a5f"} strokeWidth={sel ? 0.1 : 0.05} transform={`rotate(${deg})`} />
              <circle r={0.55} cy={1.05} fill={m.color} fillOpacity="0.18" stroke={m.color} strokeWidth="0.08" />
              <circle r={0.16} cy={1.05} fill={m.color} />
              <text y={2.25} textAnchor="middle" fill="#e2e8f0" fontSize="0.55" fontWeight="600">{a.name}</text>
              <text y={2.85} textAnchor="middle" fill={m.color} fontSize="0.42">{m.label}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
