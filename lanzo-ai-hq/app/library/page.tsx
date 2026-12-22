"use client";
import { useEffect, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, DemoTag, Empty, Icon, PageHeader, Pill } from "@/components/ui/primitives";
import { VideoForm } from "@/components/content/VideoForm";
import { VIDEO_STATUSES, type Video, type VideoStatus } from "@/lib/database/schema";
import { PLATFORM_LABEL, VIDEO_STATUS_META, dayLabel } from "@/lib/utilities/content";

export default function Library() {
  const snap = useHQ((s) => s.snap);
  const [filter, setFilter] = useState<VideoStatus | "all">("all");
  const [q, setQ] = useState("");
  const [editing, setEditing] = useState<Video | "new" | null>(null);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const needle = q.trim().toLowerCase();
  const videos = snap.videos
    .filter((v) => (filter === "all" || v.status === filter) && (!needle || v.title.toLowerCase().includes(needle) || String(v.number ?? "").includes(needle)))
    .sort((a, b) => (b.number ?? 0) - (a.number ?? 0) || b.created_at.localeCompare(a.created_at));
  const posted = snap.videos.filter((v) => v.status === "posted").length;
  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader
        title="Video library"
        subtitle={`${snap.videos.length} videos · ${posted} posted. Tick a video as posted when it goes live.`}
        action={<Button onClick={() => setEditing("new")} data-testid="add-video"><Icon name="plus" /> Add video</Button>}
      />
      <div className="mb-5 flex flex-wrap items-center gap-2">
        {(["all", ...VIDEO_STATUSES] as const).map((s) => (
          <button key={s} onClick={() => setFilter(s)} className={`min-h-9 rounded-full border px-3 text-xs font-medium ${filter === s ? "border-cyan-300 bg-cyan-400/15 text-cyan-100" : "border-white/10 text-slate-300 hover:bg-white/5"}`}>
            {s === "all" ? "All" : VIDEO_STATUS_META[s].label} <span className="text-slate-500">{s === "all" ? snap.videos.length : snap.videos.filter((v) => v.status === s).length}</span>
          </button>
        ))}
        <input className="ml-auto h-9 w-full rounded-lg border border-white/10 bg-slate-950/60 px-3 text-base text-white outline-none focus:border-cyan-400/60 sm:w-56 sm:text-sm" placeholder="Search title or number" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search videos" />
      </div>
      {videos.length === 0 ? (
        <Empty>{snap.videos.length ? "No videos match." : "No videos yet. Add one, or send an idea from the Idea button."}</Empty>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {videos.map((v) => <VideoCard key={v.id} v={v} onEdit={() => setEditing(v)} />)}
        </div>
      )}
      {editing && <VideoForm open video={editing === "new" ? undefined : editing} onClose={() => setEditing(null)} />}
    </div>
  );
}

function VideoCard({ v, onEdit }: { v: Video; onEdit: () => void }) {
  const meta = VIDEO_STATUS_META[v.status];
  // Ticks at once; the server's answer then confirms it (or puts it back on an error).
  const [isPosted, setPosted] = useState(v.status === "posted");
  useEffect(() => setPosted(v.status === "posted"), [v.status]);
  return (
    <div className="glass flex flex-col overflow-hidden rounded-2xl" data-video={v.id}>
      <button onClick={onEdit} className="relative aspect-video w-full overflow-hidden bg-gradient-to-br from-slate-800 to-slate-950 text-left" aria-label={`Edit ${v.title}`}>
        {v.thumbnail ? (
          <img src={v.thumbnail} alt="" className="h-full w-full object-cover" />
        ) : (
          <span className="absolute inset-0 flex items-center justify-center text-4xl font-black text-white/10">{v.number ?? "▶"}</span>
        )}
        {v.number && <span className="absolute left-2 top-2 rounded-md bg-black/70 px-2 py-0.5 text-xs font-bold text-white">#{v.number}</span>}
      </button>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex flex-wrap items-center gap-1.5">
          <Pill color={meta.color}>{meta.label}</Pill>
          <span className="text-[11px] text-slate-400">{PLATFORM_LABEL[v.platform]}</span>
          <DemoTag show={v.is_demo} />
        </div>
        <h3 className="line-clamp-2 font-medium text-white">{v.title}</h3>
        <p className="text-xs text-slate-400">
          {isPosted && v.posted_at ? `Posted ${new Date(v.posted_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}` : v.scheduled_for ? `Planned for ${dayLabel(v.scheduled_for, { weekday: "short", month: "short", day: "numeric" })}` : "Not scheduled"}
          {v.url && (
            <>
              {" · "}
              <a href={v.url} target="_blank" rel="noopener noreferrer" className="text-cyan-300 hover:underline">Open</a>
            </>
          )}
        </p>
        <label className="mt-auto flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-white/10 px-3 text-sm text-slate-200 hover:bg-white/5">
          <input
            type="checkbox"
            className="h-5 w-5 accent-emerald-400"
            checked={isPosted}
            onChange={async (e) => {
              const on = e.target.checked;
              setPosted(on);
              if (!(await api(`/api/videos/${v.id}`, "PATCH", { status: on ? "posted" : "ready" }, on ? "Marked as posted" : "Marked as not posted"))) setPosted(!on);
            }}
            data-testid="posted-tick"
          />
          Posted
        </label>
      </div>
    </div>
  );
}
