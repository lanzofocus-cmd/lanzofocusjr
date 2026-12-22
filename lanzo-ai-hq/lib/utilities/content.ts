/** Content studio helpers shared by the pages and the 3D office (browser-safe). */
import type { HQSnapshot, VideoStatus } from "@/lib/database/schema";

export const VIDEO_STATUS_META: Record<VideoStatus, { label: string; color: string }> = {
  idea: { label: "Idea", color: "#a78bfa" },
  scripting: { label: "Scripting", color: "#38bdf8" },
  editing: { label: "Editing", color: "#fbbf24" },
  ready: { label: "Ready", color: "#34d399" },
  posted: { label: "Posted", color: "#94a3b8" },
};
export const PLATFORM_LABEL = { tiktok: "TikTok", youtube: "YouTube", both: "TikTok + YouTube" } as const;

/** Local calendar date (YYYY-MM-DD) in a time zone. */
export function dayIn(d: Date, timeZone: string): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(d);
}

/** Add days to a YYYY-MM-DD date (calendar arithmetic, no time zone involved). */
export function addDays(day: string, n: number): string {
  const d = new Date(`${day}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** Monday of the week containing `day`. */
export function weekStart(day: string): string {
  const dow = new Date(`${day}T12:00:00Z`).getUTCDay(); // 0 = Sunday
  return addDays(day, -((dow + 6) % 7));
}

export const dayLabel = (day: string, opts: Intl.DateTimeFormatOptions) => new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", { timeZone: "UTC", ...opts });

/**
 * Employee of the week: whoever completed the most (non-demo first, then any) tasks in the last
 * 7 days. Null when nobody finished anything, so no trophy is ever made up.
 */
export function employeeOfWeek(snap: HQSnapshot, now = Date.now()): { agentId: string; count: number } | null {
  const since = now - 7 * 86_400_000;
  const counts = new Map<string, number>();
  for (const t of snap.tasks) {
    if (!t.assigned_agent_id || !t.completed_at || !["completed", "approved"].includes(t.status)) continue;
    if (Date.parse(t.completed_at) < since) continue;
    counts.set(t.assigned_agent_id, (counts.get(t.assigned_agent_id) ?? 0) + 1);
  }
  let best: { agentId: string; count: number } | null = null;
  for (const [agentId, count] of counts) if (!best || count > best.count) best = { agentId, count };
  return best;
}

/** Resize an image file to a small JPEG data URL (max 480x270), for video thumbnails. */
export async function thumbnailFromFile(file: File): Promise<string> {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((ok, bad) => {
      const i = new Image();
      i.onload = () => ok(i);
      i.onerror = () => bad(new Error("That file is not an image"));
      i.src = url;
    });
    const scale = Math.min(1, 480 / img.width, 270 / img.height);
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(img.width * scale));
    c.height = Math.max(1, Math.round(img.height * scale));
    c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
    for (const q of [0.8, 0.65, 0.5, 0.35]) {
      const out = c.toDataURL("image/jpeg", q);
      if (out.length < 78_000) return out;
    }
    throw new Error("Image is too detailed; try a smaller one");
  } finally {
    URL.revokeObjectURL(url);
  }
}
