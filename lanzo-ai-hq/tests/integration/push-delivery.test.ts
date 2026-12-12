import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
const sent: { endpoint: string; payload: string; opts: Record<string, unknown> }[] = [];
let failWith: number | null = null;
vi.mock("web-push", () => ({
  default: {
    sendNotification: vi.fn(async (sub: { endpoint: string }, payload: string, opts: Record<string, unknown>) => {
      if (failWith) throw Object.assign(new Error("push failed"), { statusCode: failWith });
      sent.push({ endpoint: sub.endpoint, payload, opts });
      return { statusCode: 201 };
    }),
  },
}));
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { createFileStore } from "@/lib/database/store";
import { deliver } from "@/backend/notifications/dispatcher";
import { addSubscription, createDeliveryTest } from "@/backend/notifications/commands";
import { PushSubscribeInput } from "@/backend/validation/inputs";

const sub = (endpoint: string) => PushSubscribeInput.parse({ subscription: { endpoint, keys: { p256dh: "B".repeat(87), auth: "C".repeat(22) } }, device_label: "Test device" });
const fresh = () => createFileStore(path.join(mkdtempSync(path.join(tmpdir(), "hq-push-")), "hq.json"), deliver);

describe("push delivery through the store", () => {
  beforeEach(() => {
    sent.length = 0;
    failWith = null;
    process.env.VAPID_PUBLIC_KEY = "BPublicKeyForTests";
    process.env.VAPID_PRIVATE_KEY = "privateKeyForTests";
    process.env.VAPID_SUBJECT = "mailto:ops@example.com";
  });
  afterEach(() => {
    delete process.env.VAPID_PUBLIC_KEY;
    delete process.env.VAPID_PRIVATE_KEY;
    delete process.env.VAPID_SUBJECT;
  });

  it("pushes a new notification to every device once, with a click URL and badge", async () => {
    const store = fresh();
    await store.mutate((s) => addSubscription(s, sub("https://fcm.googleapis.com/fcm/send/a")));
    await store.mutate((s) => addSubscription(s, sub("https://web.push.apple.com/b")));
    const n = await store.mutate((s) => createDeliveryTest(s));
    expect(sent).toHaveLength(2);
    const payload = JSON.parse(sent[0].payload);
    expect(payload).toMatchObject({ id: n.id, url: `/notifications?nid=${n.id}`, badge: 1, category: "delivery_test" });
    expect(sent[0].opts).toMatchObject({ TTL: 86400 });
    const after = (await store.read()).notifications.find((x) => x.id === n.id)!;
    expect(after.push).toEqual({ attempted: 2, delivered: 2, skipped_reason: null });
    // Unrelated writes never re-send.
    await store.mutate((s) => (s.settings.company_name = "Renamed"));
    expect(sent).toHaveLength(2);
  });

  it("records why nothing was pushed: muted category or no keys", async () => {
    const store = fresh();
    await store.mutate((s) => addSubscription(s, sub("https://fcm.googleapis.com/fcm/send/a")));
    await store.mutate((s) => (s.settings.notification_prefs.delivery_test = false));
    const muted = await store.mutate((s) => createDeliveryTest(s));
    expect((await store.read()).notifications.find((x) => x.id === muted.id)!.push.skipped_reason).toBe("category muted");

    await store.mutate((s) => (s.settings.notification_prefs.delivery_test = true));
    delete process.env.VAPID_PRIVATE_KEY;
    const nokeys = await store.mutate((s) => createDeliveryTest(s));
    expect((await store.read()).notifications.find((x) => x.id === nokeys.id)!.push.skipped_reason).toBe("push not configured on server");
    expect(sent).toHaveLength(0);
  });

  it("removes subscriptions the push service reports as gone", async () => {
    const store = fresh();
    await store.mutate((s) => addSubscription(s, sub("https://fcm.googleapis.com/fcm/send/a")));
    failWith = 410;
    await store.mutate((s) => createDeliveryTest(s));
    expect((await store.read()).push_subscriptions).toHaveLength(0);
  });

  it("a failing push never fails the user's action", async () => {
    const store = fresh();
    await store.mutate((s) => addSubscription(s, sub("https://fcm.googleapis.com/fcm/send/a")));
    failWith = 500;
    await expect(store.mutate((s) => createDeliveryTest(s))).resolves.toBeTruthy();
    expect((await store.read()).push_subscriptions[0].failure_count).toBe(1);
  });
});
