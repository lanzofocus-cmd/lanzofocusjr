"use client";
import { useMemo, useState } from "react";
import { useHQ } from "@/lib/database/client";
import { Button, Card, DemoTag, Empty, Icon, PageHeader } from "@/components/ui/primitives";
import { VideoForm } from "@/components/content/VideoForm";
import type { Video } from "@/lib/database/schema";
import { VIDEO_STATUS_META, addDays, dayIn, dayLabel, weekStart } from "@/lib/utilities/content";

export default function Calendar() {
  const snap = useHQ((s) => s.snap);
  const tz = snap?.settings.timezone ?? "Asia/Manila";
  const today = useMemo(() => dayIn(new Date(), tz), [tz]);
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState<{ video?: Video; day?: string } | null>(null);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const start = addDays(weekStart(today), offset * 7);
  const days = Array.from({ length: 7 }, (_, i) => addDays(start, i));
  const byDay = (d: string) => snap.videos.filter((v) => v.scheduled_for === d);
  const gaps = days.filter((d) => d >= today && byDay(d).length === 0).length;
  const unscheduled = snap.videos.filter((v) => !v.scheduled_for && v.status !== "posted");
  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader
        title="Content calendar"
        subtitle={`Which video goes out which day (${tz.replace("_", " ")} time). ${gaps ? `${gaps} open day${gaps === 1 ? "" : "s"} left this week.` : "No gaps this week."}`}
        action={
          <div className="flex items-center gap-2">
            <Button variant="subtle" onClick={() => setOffset((o) => o - 1)} aria-label="Previous week">‹</Button>
            <Button variant="subtle" onClick={() => setOffset(0)} disabled={offset === 0}>This week</Button>
            <Button variant="subtle" onClick={() => setOffset((o) => o + 1)} aria-label="Next week">›</Button>
          </div>
        }
      />
      <p className="mb-3 text-sm text-slate-300">
        {dayLabel(days[0], { month: "long", day: "numeric" })} – {dayLabel(days[6], { month: "long", day: "numeric", year: "numeric" })}
      </p>
      <div className="grid grid-cols-1 gap-2 md:grid-cols-7" data-testid="calendar-week">
        {days.map((d) => {
          const vids = byDay(d);
          const past = d < today;
          return (
            <div key={d} className={`flex min-h-[7rem] flex-col rounded-xl border p-2.5 ${d === today ? "border-cyan-300/60 bg-cyan-400/[0.06]" : "border-white/10 bg-white/[0.02]"} ${past ? "opacity-60" : ""}`}>
              <div className="mb-2 flex items-baseline justify-between">
                <span className={`text-xs font-semibold ${d === today ? "text-cyan-200" : "text-slate-300"}`}>{dayLabel(d, { weekday: "short" })}</span>
                <span className="text-xs text-slate-500">{dayLabel(d, { day: "numeric" })}</span>
              </div>
              <div className="flex flex-1 flex-col gap-1.5">
                {vids.map((v) => (
                  <button key={v.id} onClick={() => setEditing({ video: v })} className="rounded-lg border-l-4 bg-slate-900/80 px-2 py-1.5 text-left text-xs text-slate-100 hover:bg-slate-800" style={{ borderColor: VIDEO_STATUS_META[v.status].color }}>
                    <span className="block font-medium leading-snug">{v.number ? `#${v.number} ` : ""}{v.title}</span>
                    <span className="text-[10px] text-slate-400">{VIDEO_STATUS_META[v.status].label}</span> <DemoTag show={v.is_demo} />
                  </button>
                ))}
                {vids.length === 0 && !past && (
                  <button onClick={() => setEditing({ day: d })} className="flex flex-1 items-center justify-center gap-1 rounded-lg border border-dashed border-amber-300/30 py-3 text-[11px] text-amber-200/80 hover:bg-amber-300/5" aria-label={`Plan a video for ${d}`}>
                    <Icon name="plus" className="h-3.5 w-3.5" /> Gap
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
      <Card title={`Not scheduled yet (${unscheduled.length})`} className="mt-6">
        {unscheduled.length === 0 ? (
          <Empty>Everything has a day.</Empty>
        ) : (
          <ul className="divide-y divide-white/5">
            {unscheduled.map((v) => (
              <li key={v.id} className="flex items-center gap-3 py-2">
                <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: VIDEO_STATUS_META[v.status].color }} />
                <span className="min-w-0 flex-1 truncate text-sm text-slate-200">{v.number ? `#${v.number} ` : ""}{v.title}</span>
                <Button size="sm" variant="ghost" onClick={() => setEditing({ video: v })}>Pick a day</Button>
              </li>
            ))}
          </ul>
        )}
      </Card>
      {editing && <VideoForm open video={editing.video} defaults={{ scheduled_for: editing.day, status: "scripting" }} onClose={() => setEditing(null)} />}
    </div>
  );
}
