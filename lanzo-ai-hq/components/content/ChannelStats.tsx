"use client";
import { useMemo, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Empty, Field, Icon, inputCls } from "@/components/ui/primitives";
import type { ChannelStat } from "@/lib/database/schema";
import { dayIn, dayLabel } from "@/lib/utilities/content";

const PLAT = { tiktok: { label: "TikTok", color: "#22d3ee" }, youtube: { label: "YouTube", color: "#f87171" } } as const;
const fmt = (n: number) => new Intl.NumberFormat("en-US", { notation: n >= 10_000 ? "compact" : "standard", maximumFractionDigits: 1 }).format(n);

/** Latest reading per platform with its change since the previous one. */
export function latestStats(stats: ChannelStat[]) {
  return (["tiktok", "youtube"] as const).map((p) => {
    const rows = stats.filter((s) => s.platform === p).sort((a, b) => a.recorded_on.localeCompare(b.recorded_on));
    const last = rows.at(-1);
    const prev = rows.at(-2);
    return { platform: p, last, followerChange: last && prev ? last.followers - prev.followers : null, viewChange: last && prev ? last.views - prev.views : null, rows };
  });
}

/** Channel numbers, typed in by hand until TikTok / YouTube accounts are connected. */
export function ChannelStats() {
  const snap = useHQ((s) => s.snap)!;
  const tz = snap.settings.timezone;
  const [form, setForm] = useState({ platform: "tiktok" as ChannelStat["platform"], followers: "", views: "", recorded_on: dayIn(new Date(), tz) });
  const latest = useMemo(() => latestStats(snap.channel_stats), [snap.channel_stats]);
  const save = async () => {
    const r = await api("/api/channel-stats", "POST", { platform: form.platform, followers: Number(form.followers), views: Number(form.views), recorded_on: form.recorded_on }, "Numbers saved");
    if (r) setForm((f) => ({ ...f, followers: "", views: "" }));
  };
  const num = (v: string) => v.replace(/[^\d]/g, "").slice(0, 13);
  return (
    <Card title="Channel stats" action={<span className="text-[11px] text-slate-500">Typed in by you · automatic import needs your accounts connected (later)</span>}>
      <div className="grid gap-4 sm:grid-cols-2">
        {latest.map(({ platform, last, followerChange, viewChange, rows }) => (
          <div key={platform} className="rounded-xl border border-white/10 bg-white/[0.02] p-4" data-testid={`stats-${platform}`}>
            <div className="flex items-baseline justify-between">
              <span className="text-sm font-semibold" style={{ color: PLAT[platform].color }}>{PLAT[platform].label}</span>
              <span className="text-[11px] text-slate-500">{last ? `as of ${dayLabel(last.recorded_on, { month: "short", day: "numeric" })}` : "no numbers yet"}</span>
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2">
              <div>
                <div className="text-2xl font-bold text-white">{last ? fmt(last.followers) : "—"}</div>
                <div className="text-[11px] text-slate-400">followers {followerChange !== null && <Change v={followerChange} />}</div>
              </div>
              <div>
                <div className="text-2xl font-bold text-white">{last ? fmt(last.views) : "—"}</div>
                <div className="text-[11px] text-slate-400">total views {viewChange !== null && <Change v={viewChange} />}</div>
              </div>
            </div>
            <Spark rows={rows} color={PLAT[platform].color} />
          </div>
        ))}
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-[1fr_1fr_1fr_1fr_auto] sm:items-end">
        <Field label="Platform">
          <select className={inputCls} value={form.platform} onChange={(e) => setForm({ ...form, platform: e.target.value as ChannelStat["platform"] })} aria-label="Platform">
            <option value="tiktok">TikTok</option>
            <option value="youtube">YouTube</option>
          </select>
        </Field>
        <Field label="Day">
          <input type="date" className={inputCls} value={form.recorded_on} max={dayIn(new Date(), tz)} onChange={(e) => setForm({ ...form, recorded_on: e.target.value })} aria-label="Day" />
        </Field>
        <Field label="Followers">
          <input className={inputCls} inputMode="numeric" value={form.followers} onChange={(e) => setForm({ ...form, followers: num(e.target.value) })} placeholder="12500" aria-label="Followers" data-testid="stat-followers" />
        </Field>
        <Field label="Total views">
          <input className={inputCls} inputMode="numeric" value={form.views} onChange={(e) => setForm({ ...form, views: num(e.target.value) })} placeholder="840000" aria-label="Total views" data-testid="stat-views" />
        </Field>
        <Button className="col-span-2 sm:col-span-1" onClick={save} disabled={!form.followers || !form.views || !form.recorded_on} data-testid="stat-save">
          <Icon name="plus" /> Save
        </Button>
      </div>
      {snap.channel_stats.length === 0 && <div className="mt-3"><Empty>Type today&apos;s numbers from your TikTok or YouTube app to start the chart.</Empty></div>}
    </Card>
  );
}

function Change({ v }: { v: number }) {
  if (v === 0) return <span className="text-slate-500">±0</span>;
  return <span className={v > 0 ? "text-emerald-300" : "text-red-300"}>{v > 0 ? "+" : "−"}{fmt(Math.abs(v))}</span>;
}

/** Followers over time as a small line. */
function Spark({ rows, color }: { rows: ChannelStat[]; color: string }) {
  if (rows.length < 2) return null;
  const pts = rows.slice(-30);
  const min = Math.min(...pts.map((r) => r.followers));
  const max = Math.max(...pts.map((r) => r.followers));
  const y = (v: number) => (max === min ? 20 : 36 - ((v - min) / (max - min)) * 32);
  const d = pts.map((r, i) => `${i ? "L" : "M"}${((i / (pts.length - 1)) * 100).toFixed(2)},${y(r.followers).toFixed(2)}`).join(" ");
  return (
    <svg viewBox="0 0 100 40" preserveAspectRatio="none" className="mt-3 h-10 w-full" aria-label="Followers over time">
      <path d={d} fill="none" stroke={color} strokeWidth="1.6" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
