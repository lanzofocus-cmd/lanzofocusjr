"use client";
import { useState } from "react";
import { api } from "@/lib/database/client";
import { Button, Field, Modal, inputCls } from "@/components/ui/primitives";
import { VIDEO_STATUSES, type Video } from "@/lib/database/schema";
import { PLATFORM_LABEL, VIDEO_STATUS_META, thumbnailFromFile } from "@/lib/utilities/content";

type Draft = { number: string; title: string; status: Video["status"]; platform: Video["platform"]; scheduled_for: string; url: string; thumbnail: string | null; notes: string };
const toDraft = (v?: Partial<Video>): Draft => ({ number: v?.number ? String(v.number) : "", title: v?.title ?? "", status: v?.status ?? "idea", platform: v?.platform ?? "both", scheduled_for: v?.scheduled_for ?? "", url: v?.url ?? "", thumbnail: v?.thumbnail ?? null, notes: v?.notes ?? "" });

/** Add or edit a video (also used by the calendar to schedule one). */
export function VideoForm({ video, defaults, open, onClose }: { video?: Video; defaults?: Partial<Video>; open: boolean; onClose: () => void }) {
  const [d, setD] = useState<Draft>(() => toDraft(video ?? defaults));
  const [err, setErr] = useState<string | null>(null);
  const set = <K extends keyof Draft>(k: K, v: Draft[K]) => setD((x) => ({ ...x, [k]: v }));
  const save = async () => {
    const body = { number: d.number ? Number(d.number) : null, title: d.title.trim(), status: d.status, platform: d.platform, scheduled_for: d.scheduled_for || null, url: d.url.trim() || null, thumbnail: d.thumbnail, notes: d.notes };
    const r = video ? await api(`/api/videos/${video.id}`, "PATCH", body, "Video saved") : await api("/api/videos", "POST", body, "Video added");
    if (r) onClose();
  };
  const remove = async () => {
    if (video && (await api(`/api/videos/${video.id}`, "DELETE", undefined, "Video deleted"))) onClose();
  };
  return (
    <Modal open={open} onClose={onClose} title={video ? "Edit video" : "Add video"}>
      <div className="grid gap-3 sm:grid-cols-[96px_1fr]">
        <Field label="No.">
          <input className={inputCls} inputMode="numeric" value={d.number} onChange={(e) => set("number", e.target.value.replace(/\D/g, "").slice(0, 6))} placeholder="331" aria-label="Video number" />
        </Field>
        <Field label="Title">
          <input className={inputCls} value={d.title} maxLength={160} onChange={(e) => set("title", e.target.value)} placeholder="You will miss this life" aria-label="Title" data-testid="video-title" />
        </Field>
      </div>
      <div className="mt-3 grid gap-3 sm:grid-cols-3">
        <Field label="Stage">
          <select className={inputCls} value={d.status} onChange={(e) => set("status", e.target.value as Draft["status"])} aria-label="Stage">
            {VIDEO_STATUSES.map((s) => <option key={s} value={s}>{VIDEO_STATUS_META[s].label}</option>)}
          </select>
        </Field>
        <Field label="Platform">
          <select className={inputCls} value={d.platform} onChange={(e) => set("platform", e.target.value as Draft["platform"])} aria-label="Platform">
            {Object.entries(PLATFORM_LABEL).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </Field>
        <Field label="Release day">
          <input type="date" className={inputCls} value={d.scheduled_for} onChange={(e) => set("scheduled_for", e.target.value)} aria-label="Release day" />
        </Field>
      </div>
      <div className="mt-3">
        <Field label="Link (after posting)">
          <input className={inputCls} type="url" value={d.url} onChange={(e) => set("url", e.target.value)} placeholder="https://www.tiktok.com/@lanzofocusjr/video/…" aria-label="Link" />
        </Field>
      </div>
      <div className="mt-3 flex items-center gap-3">
        <div className="flex aspect-video w-32 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-white/10 bg-slate-900 text-[11px] text-slate-500">
          {d.thumbnail ? <img src={d.thumbnail} alt="Thumbnail" className="h-full w-full object-cover" /> : "No thumbnail"}
        </div>
        <div className="space-y-2 text-xs">
          <label className="inline-flex cursor-pointer items-center rounded-lg border border-cyan-400/25 px-3 py-2 text-cyan-100 hover:bg-cyan-400/10">
            Choose image
            <input
              type="file"
              accept="image/*"
              className="sr-only"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (!f) return;
                try {
                  setErr(null);
                  set("thumbnail", await thumbnailFromFile(f));
                } catch (x) {
                  setErr(x instanceof Error ? x.message : "Could not read that image");
                }
              }}
            />
          </label>
          {d.thumbnail && <button className="block text-slate-400 hover:text-red-200" onClick={() => set("thumbnail", null)}>Remove</button>}
          {err && <p className="text-red-300">{err}</p>}
        </div>
      </div>
      <div className="mt-3">
        <Field label="Notes">
          <textarea rows={3} className={inputCls} maxLength={4000} value={d.notes} onChange={(e) => set("notes", e.target.value)} aria-label="Notes" />
        </Field>
      </div>
      <div className="mt-4 flex flex-wrap justify-end gap-2">
        {video && <Button variant="danger" className="mr-auto" onClick={remove}>Delete</Button>}
        <Button variant="ghost" onClick={onClose}>Cancel</Button>
        <Button onClick={save} disabled={!d.title.trim()} data-testid="video-save">Save</Button>
      </div>
    </Modal>
  );
}
