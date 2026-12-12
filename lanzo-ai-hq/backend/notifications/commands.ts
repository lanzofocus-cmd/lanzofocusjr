/** CEO commands for notifications and push subscriptions. */
import type { z } from "zod";
import type { StoredState } from "@/lib/database/seed";
import type { MarkReadInput, NotificationPrefsPatch, PushSubscribeInput } from "@/backend/validation/inputs";
import { CommandError } from "@/backend/orchestration/commands";
import { applyDrafts } from "./engine";
import { newId } from "@/lib/utilities/id";

export function markRead(s: StoredState, input: z.infer<typeof MarkReadInput>) {
  const now = new Date().toISOString();
  const ids = input.ids ? new Set(input.ids) : null;
  let changed = 0;
  for (const n of s.notifications) {
    if (ids && !ids.has(n.id)) continue;
    if (input.unread) {
      if (n.read_at) (n.read_at = null), changed++;
    } else if (!n.read_at) (n.read_at = now), changed++;
  }
  return { changed, unread: s.notifications.filter((n) => !n.read_at).length };
}

export function updatePrefs(s: StoredState, patch: z.infer<typeof NotificationPrefsPatch>) {
  s.settings.notification_prefs = { ...s.settings.notification_prefs, ...patch };
  s.settings.updated_at = new Date().toISOString();
  return s.settings.notification_prefs;
}

export function addSubscription(s: StoredState, input: z.infer<typeof PushSubscribeInput>) {
  const { endpoint, keys } = input.subscription;
  const existing = s.push_subscriptions.find((p) => p.endpoint === endpoint);
  if (existing) {
    // Same browser re-subscribing: refresh keys, never duplicate the device.
    existing.keys = keys;
    existing.device_label = input.device_label;
    return { id: existing.id, created: false };
  }
  if (s.push_subscriptions.length >= 20) throw new CommandError("Too many subscribed devices. Remove one first.");
  const rec = { id: newId("push"), endpoint, keys, device_label: input.device_label, created_at: new Date().toISOString(), last_success_at: null, failure_count: 0 };
  s.push_subscriptions.push(rec);
  return { id: rec.id, created: true };
}

export function removeSubscription(s: StoredState, by: { endpoint?: string; id?: string }) {
  const before = s.push_subscriptions.length;
  s.push_subscriptions = s.push_subscriptions.filter((p) => p.endpoint !== by.endpoint && p.id !== by.id);
  return { removed: before - s.push_subscriptions.length };
}

/** A delivery test the CEO explicitly requested. It is a real event (the request) and is
 *  clearly labelled as a test, so it cannot be mistaken for company activity. */
export function createDeliveryTest(s: StoredState) {
  const [n] = applyDrafts(s, [
    {
      category: "delivery_test",
      title: "Test notification",
      body: "You asked for a delivery test. Notifications from LANZO AI HQ reach this device.",
      url: "/notifications",
      dedupe_key: `test:${newId("t")}`,
      task_id: null,
      approval_id: null,
      agent_id: null,
    },
  ]);
  return n;
}
