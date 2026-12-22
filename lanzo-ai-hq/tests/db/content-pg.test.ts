import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import pg from "pg";
import { createTestDb, TEST_PG_URL } from "./harness";
import { poolConfig } from "@/lib/database/pg";
import { createPgStore, type HQStore } from "@/lib/database/store";
import { addChannelStat, createVideo, submitIdea, updateBriefSettings } from "@/backend/content/commands";
import { ChannelStatInput, IdeaInput, VideoInput } from "@/backend/validation/inputs";

describe.skipIf(!TEST_PG_URL)("content studio in Postgres", () => {
  let db: Awaited<ReturnType<typeof createTestDb>>;
  let pool: pg.Pool;
  let store: HQStore;
  beforeAll(async () => {
    db = await createTestDb();
    pool = new pg.Pool(poolConfig(db.url));
    store = createPgStore(pool);
  }, 60_000);
  afterAll(async () => {
    await pool?.end();
    await db?.drop();
  });

  it("round-trips videos, channel readings and brief settings exactly", async () => {
    const thumb = "data:image/jpeg;base64,/9j/4AAQSkZJRg==";
    const v = await store.mutate((s) => createVideo(s, VideoInput.parse({ title: "PG video", number: 331, scheduled_for: "2026-12-24", thumbnail: thumb, url: "https://www.tiktok.com/@x/video/1" })));
    const idea = await store.mutate((s) => submitIdea(s, IdeaInput.parse({ text: "An idea", idempotency_key: "pg-idea-key-1" })));
    await store.mutate((s) => addChannelStat(s, ChannelStatInput.parse({ platform: "youtube", followers: 1234, views: 98765, recorded_on: "2026-12-22" })));
    await store.mutate((s) => updateBriefSettings(s, { brief_time: "07:30", timezone: "Asia/Manila" }));
    const s = await store.read();
    expect(s.videos.find((x) => x.id === v.id)).toEqual(v);
    expect(s.videos.find((x) => x.id === idea.video.id)?.task_id).toBe(idea.video.task_id);
    expect(s.channel_stats).toEqual([expect.objectContaining({ platform: "youtube", followers: 1234, views: 98765, recorded_on: "2026-12-22" })]);
    expect(s.settings).toMatchObject({ brief_time: "07:30", timezone: "Asia/Manila", brief_last_sent: null });
  });

  it("refuses a thumbnail that is not an image, at the database too", async () => {
    await expect(pool.query("insert into public.videos (id, title, thumbnail) values ('bad', 'x', 'data:text/html;base64,AA==')")).rejects.toThrow();
  });
});
