import { describe, expect, it } from "vitest";
import { buildSeed, localDay } from "@/lib/database/seed";
import { addChannelStat, briefDue, briefSummary, createVideo, deleteVideo, sendBriefIfDue, submitIdea, updateVideo } from "@/backend/content/commands";
import { clearDemoData } from "@/backend/orchestration/commands";
import { ChannelStatInput, IdeaInput, VideoInput, VideoPatch, BriefSettingsInput } from "@/backend/validation/inputs";
import { HQSnapshot } from "@/lib/database/schema";

describe("content studio", () => {
  it("turns an idea into a Manager task and an idea card, once per key", () => {
    const s = buildSeed();
    const input = IdeaInput.parse({ text: "Why rest is productive\nangle: athletes", idempotency_key: "idea-key-123" });
    const a = submitIdea(s, input);
    const task = s.tasks.find((t) => t.id === a.video.task_id)!;
    expect(task.assigned_agent_id).toBe("agent-manager");
    expect(task.title).toBe("Video idea: Why rest is productive");
    expect(a.video.status).toBe("idea");
    const b = submitIdea(s, input);
    expect(b.duplicate).toBe(true);
    expect(s.videos.filter((v) => v.task_id === task.id)).toHaveLength(1);
  });

  it("stamps posted_at when a video is marked posted and clears it when un-posted", () => {
    const s = buildSeed();
    const v = createVideo(s, VideoInput.parse({ title: "Test", number: 400 }));
    updateVideo(s, v.id, VideoPatch.parse({ status: "posted" }));
    expect(v.posted_at).not.toBeNull();
    updateVideo(s, v.id, VideoPatch.parse({ status: "ready" }));
    expect(v.posted_at).toBeNull();
    deleteVideo(s, v.id);
    expect(s.videos.some((x) => x.id === v.id)).toBe(false);
  });

  it("rejects unsafe links and non-image thumbnails", () => {
    expect(() => VideoInput.parse({ title: "x", url: "javascript:alert(1)" })).toThrow();
    expect(() => VideoInput.parse({ title: "x", url: "http://example.com" })).toThrow();
    expect(() => VideoInput.parse({ title: "x", thumbnail: "data:text/html;base64,PGI+" })).toThrow();
    expect(() => BriefSettingsInput.parse({ timezone: "Mars/Olympus" })).toThrow();
  });

  it("keeps one channel reading per platform per day", () => {
    const s = buildSeed();
    addChannelStat(s, ChannelStatInput.parse({ platform: "tiktok", followers: 10, views: 100, recorded_on: "2026-12-20" }));
    addChannelStat(s, ChannelStatInput.parse({ platform: "tiktok", followers: 12, views: 120, recorded_on: "2026-12-20" }));
    expect(s.channel_stats).toHaveLength(1);
    expect(s.channel_stats[0].followers).toBe(12);
  });

  it("removes demo videos with the rest of the demo data", () => {
    const s = buildSeed();
    expect(s.videos.length).toBeGreaterThan(0);
    clearDemoData(s);
    expect(s.videos).toHaveLength(0);
    expect(() => HQSnapshot.parse({ ...s, mode: "demo", worker_online: false, push_devices: [], push_subscriptions: undefined })).not.toThrow();
  });

  it("sends the morning brief once, after the chosen local time", () => {
    const s = buildSeed();
    s.settings.brief_time = "08:00";
    s.settings.timezone = "Asia/Manila";
    const before = new Date("2026-12-23T07:59:00+08:00");
    const after = new Date("2026-12-23T08:01:00+08:00");
    expect(briefDue(s, before)).toBe(false);
    expect(briefDue(s, after)).toBe(true);
    const drafts = sendBriefIfDue(s, after);
    expect(drafts).toHaveLength(1);
    expect(drafts[0].category).toBe("morning_brief");
    expect(s.settings.brief_last_sent).toBe("2026-12-23");
    expect(sendBriefIfDue(s, new Date("2026-12-23T11:00:00+08:00"))).toHaveLength(0);
    expect(briefDue(s, new Date("2026-12-24T08:30:00+08:00"))).toBe(true);
    expect(localDay(new Date("2026-12-23T23:30:00Z"), "Asia/Manila")).toBe("2026-12-24");
    expect(briefSummary(s, after).body).toMatch(/video.* ready/);
  });

  it("never sends a brief when it is off", () => {
    const s = buildSeed();
    expect(sendBriefIfDue(s, new Date())).toHaveLength(0);
  });
});
