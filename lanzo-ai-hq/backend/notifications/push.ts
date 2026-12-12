/**
 * Server-side Web Push delivery (VAPID). SERVER ONLY.
 *
 * Keys come from the server environment:
 *   VAPID_PUBLIC_KEY   public by design; served to browsers via /api/push/config
 *   VAPID_PRIVATE_KEY  secret; never leaves the server
 *   VAPID_SUBJECT      mailto: or https: contact for the push services
 *
 * Push is sent by this server (and, in Phase 2, by the worker) to the browser vendors' push
 * services (Apple, Google, Mozilla, Microsoft), which deliver it even when the app is closed.
 */
import "server-only";
import webpush from "web-push";
import type { Notification, PushSubscriptionRecord } from "@/lib/database/schema";

export function pushConfig() {
  const publicKey = process.env.VAPID_PUBLIC_KEY || "";
  const privateKey = process.env.VAPID_PRIVATE_KEY || "";
  const subject = process.env.VAPID_SUBJECT || "";
  return { configured: Boolean(publicKey && privateKey && /^(mailto:|https:)/.test(subject)), publicKey, privateKey, subject };
}

/** Only real push services are accepted as subscription endpoints (prevents the server being
 *  used to send requests to arbitrary hosts). */
const PUSH_HOSTS = [/^fcm\.googleapis\.com$/, /^android\.googleapis\.com$/, /(^|\.)push\.apple\.com$/, /^updates\.push\.services\.mozilla\.com$/, /(^|\.)notify\.windows\.com$/, /^push\.services\.mozilla\.com$/];

export function isAllowedEndpoint(endpoint: string): boolean {
  try {
    const u = new URL(endpoint);
    return u.protocol === "https:" && PUSH_HOSTS.some((r) => r.test(u.hostname));
  } catch {
    return false;
  }
}

export type DeliveryResult = { subscriptionId: string; ok: boolean; gone: boolean; status?: number };

export async function sendPush(subs: PushSubscriptionRecord[], n: Notification, badgeCount: number): Promise<DeliveryResult[]> {
  const cfg = pushConfig();
  if (!cfg.configured) return [];
  const payload = JSON.stringify({ id: n.id, title: n.title, body: n.body, url: withNotificationId(n.url, n.id), category: n.category, badge: badgeCount });
  const urgent = n.category === "approval_required" || n.category === "employee_error" || n.category === "manager_attention";
  return Promise.all(
    subs.map(async (sub) => {
      try {
        await webpush.sendNotification({ endpoint: sub.endpoint, keys: sub.keys }, payload, {
          vapidDetails: { subject: cfg.subject, publicKey: cfg.publicKey, privateKey: cfg.privateKey },
          TTL: 60 * 60 * 24,
          urgency: urgent ? "high" : "normal",
          topic: n.id.replace(/[^A-Za-z0-9_-]/g, "").slice(0, 32), // a resend replaces, never duplicates
          timeout: 10_000,
        });
        return { subscriptionId: sub.id, ok: true, gone: false };
      } catch (e) {
        const status = (e as { statusCode?: number }).statusCode;
        // 404/410: the browser unsubscribed or the subscription expired. Remove it.
        return { subscriptionId: sub.id, ok: false, gone: status === 404 || status === 410, status };
      }
    }),
  );
}

export function withNotificationId(url: string, id: string): string {
  return `${url}${url.includes("?") ? "&" : "?"}nid=${encodeURIComponent(id)}`;
}
