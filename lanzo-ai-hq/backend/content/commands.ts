/**
 * Content studio commands: the idea inbox, the video library / content calendar, manual
 * channel stats and the daily morning brief. Same rules as the CEO commands: validated input,
 * one atomic store mutation, nothing fabricated (stats are only what the CEO enters).
 */
import type { z } from "zod";
import type { StoredState } from "@/lib/database/seed";
import { localDay } from "@/lib/database/seed";
import type { ChannelStat, Video } from "@/lib/database/schema";
import { CommandError, createTask } from "@/backend/orchestration/commands";
import type { BriefSettingsInput, ChannelStatInput, IdeaInput, VideoInput, VideoPatch } from "@/backend/validation/inputs";
import type { Draft } from "@/backend/notifications/engine";
import { newId } from "@/lib/utilities/id";

const now = () => new Date().toISOString();

/** Idea inbox: the Manager gets a task to plan it, and the library gets an "idea" card. */
export function submitIdea(s: StoredState, input: z.infer<typeof IdeaInput>): { video: Video; duplicate: boolean } {
  const first = input.text.split("\n").find((l) => l.trim())!.trim();
  const title = first.length > 120 ? `${first.slice(0, 117)}…` : first;
  const { task, duplicate } = createTask(s, {
    title: `Video idea: ${title}`,
    description: `New video idea from the CEO's idea inbox. Plan it (research, hook, script outline) and suggest a release day.\n\n${input.text}`,
    delegate_via_manager: true,
    priority: "normal",
    dependencies: [],
    idempotency_key: `idea:${input.idempotency_key}`,
  });
  const existing = s.videos.find((v) => v.task_id === task.id);
  if (existing) return { video: existing, duplicate: true };
  const t = now();
  const video: Video = { id: newId("video"), number: null, title, status: "idea", platform: "both", scheduled_for: null, posted_at: null, url: null, thumbnail: null, notes: input.text, task_id: task.id, created_at: t, updated_at: t, is_demo: false };
  s.videos.push(video);
  return { video, duplicate };
}

function videoOrThrow(s: StoredState, id: string): Video {
  const v = s.videos.find((x) => x.id === id);
  if (!v) throw new CommandError(`Unknown video ${id}`, 404);
  return v;
}

export function createVideo(s: StoredState, input: z.infer<typeof VideoInput>): Video {
  if (s.videos.length >= 2000) throw new CommandError("The library is full (2000 videos)");
  const t = now();
  const video: Video = {
    id: newId("video"),
    number: input.number ?? null,
    title: input.title,
    status: input.status,
    platform: input.platform,
    scheduled_for: input.scheduled_for ?? null,
    posted_at: input.status === "posted" ? t : null,
    url: input.url ?? null,
    thumbnail: input.thumbnail ?? null,
    notes: input.notes,
    task_id: null,
    created_at: t,
    updated_at: t,
    is_demo: false,
  };
  s.videos.push(video);
  return video;
}

export function updateVideo(s: StoredState, id: string, patch: z.infer<typeof VideoPatch>): Video {
  const v = videoOrThrow(s, id);
  const wasPosted = v.status === "posted";
  Object.assign(v, patch, { updated_at: now() });
  if (v.status === "posted" && !wasPosted) v.posted_at = now();
  if (v.status !== "posted") v.posted_at = null;
  return v;
}

export function deleteVideo(s: StoredState, id: string) {
  videoOrThrow(s, id);
  s.videos = s.videos.filter((x) => x.id !== id);
  return { id };
}

export function addChannelStat(s: StoredState, input: z.infer<typeof ChannelStatInput>): ChannelStat {
  // One reading per platform per day: a second entry for the same day replaces the first.
  s.channel_stats = s.channel_stats.filter((x) => !(x.platform === input.platform && x.recorded_on === input.recorded_on));
  const stat: ChannelStat = { id: newId("stat"), ...input, created_at: now(), is_demo: false };
  s.channel_stats.push(stat);
  s.channel_stats.sort((a, b) => a.recorded_on.localeCompare(b.recorded_on));
  if (s.channel_stats.length > 1500) s.channel_stats.splice(0, s.channel_stats.length - 1500);
  return stat;
}

export function deleteChannelStat(s: StoredState, id: string) {
  if (!s.channel_stats.some((x) => x.id === id)) throw new CommandError(`Unknown reading ${id}`, 404);
  s.channel_stats = s.channel_stats.filter((x) => x.id !== id);
  return { id };
}

export function updateBriefSettings(s: StoredState, input: z.infer<typeof BriefSettingsInput>) {
  Object.assign(s.settings, input, { updated_at: now() });
  return { brief_time: s.settings.brief_time, timezone: s.settings.timezone };
}

/* ---------------- Morning brief ---------------- */

/** Local "HH:MM" of an instant in a time zone. */
export function localTime(d: Date, timeZone: string): string {
  return new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(d);
}

/** True when today's brief is due: the chosen time has passed and it has not gone out today. */
export function briefDue(s: StoredState, at = new Date()): boolean {
  const { brief_time, timezone, brief_last_sent } = s.settings;
  if (!brief_time) return false;
  return brief_last_sent !== localDay(at, timezone) && localTime(at, timezone) >= brief_time;
}

/** The brief's text, from real records only. */
export function briefSummary(s: StoredState, at = new Date()) {
  const today = localDay(at, s.settings.timezone);
  const since = at.getTime() - 86_400_000;
  const ready = s.videos.filter((v) => v.status === "ready").length;
  const todays = s.videos.filter((v) => v.scheduled_for === today && v.status !== "posted").length;
  const approvals = s.approvals.filter((a) => a.status === "pending").length;
  const done = s.tasks.filter((t) => t.status === "completed" && t.completed_at && Date.parse(t.completed_at) >= since).length;
  const ideas = s.videos.filter((v) => v.status === "idea").length;
  const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
  const parts = [`${plural(ready, "video")} ready`, `${plural(todays, "video")} scheduled today`, `${plural(approvals, "approval")} waiting`, `${plural(done, "task")} done since yesterday`, `${plural(ideas, "idea")} in the inbox`];
  return { today, title: "Good morning. Your HQ brief", body: `${parts.join(" · ")}.` };
}

/** Add today's brief notification (deduplicated per day) when it is due. */
export function sendBriefIfDue(s: StoredState, at = new Date()): Draft[] {
  if (!briefDue(s, at)) return [];
  const b = briefSummary(s, at);
  s.settings.brief_last_sent = b.today;
  return [{ category: "morning_brief", title: b.title, body: b.body, url: "/dashboard", dedupe_key: `brief:${b.today}`, task_id: null, approval_id: null, agent_id: null }];
}
