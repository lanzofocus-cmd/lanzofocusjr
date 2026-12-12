/**
 * Delivers newly created notifications by Web Push to every subscribed device, honouring the
 * CEO's per-category preferences, then records the outcome on the notification and prunes
 * subscriptions the push service reports as gone. SERVER ONLY.
 */
import "server-only";
import type { Notification } from "@/lib/database/schema";
import type { HQStore } from "@/lib/database/store";
import { pushConfig, sendPush } from "./push";

const MAX_FAILURES = 15;

export async function deliver(store: HQStore, created: Notification[]): Promise<void> {
  if (!created.length) return;
  const state = await store.read();
  const cfg = pushConfig();
  const unread = state.notifications.filter((n) => !n.read_at).length;
  const results = new Map<string, { attempted: number; delivered: number; skipped: string | null; gone: string[]; ok: string[]; failed: string[] }>();

  for (const n of created) {
    let skipped: string | null = null;
    if (!state.settings.notification_prefs[n.category]) skipped = "category muted";
    else if (!cfg.configured) skipped = "push not configured on server";
    else if (!state.push_subscriptions.length) skipped = "no subscribed devices";
    if (skipped) {
      results.set(n.id, { attempted: 0, delivered: 0, skipped, gone: [], ok: [], failed: [] });
      continue;
    }
    const r = await sendPush(state.push_subscriptions, n, unread);
    results.set(n.id, {
      attempted: r.length,
      delivered: r.filter((x) => x.ok).length,
      skipped: null,
      gone: r.filter((x) => x.gone).map((x) => x.subscriptionId),
      ok: r.filter((x) => x.ok).map((x) => x.subscriptionId),
      failed: r.filter((x) => !x.ok && !x.gone).map((x) => x.subscriptionId),
    });
  }

  await store.mutate((s) => {
    const now = new Date().toISOString();
    for (const [id, r] of results) {
      const n = s.notifications.find((x) => x.id === id);
      if (n) n.push = { attempted: r.attempted, delivered: r.delivered, skipped_reason: r.skipped };
      for (const sid of r.ok) {
        const sub = s.push_subscriptions.find((x) => x.id === sid);
        if (sub) {
          sub.last_success_at = now;
          sub.failure_count = 0;
        }
      }
      for (const sid of r.failed) {
        const sub = s.push_subscriptions.find((x) => x.id === sid);
        if (sub) sub.failure_count += 1;
      }
      // Gone (404/410) or failing for a long time: stop sending to it.
      s.push_subscriptions = s.push_subscriptions.filter((x) => !r.gone.includes(x.id) && x.failure_count < MAX_FAILURES);
    }
  });
}
