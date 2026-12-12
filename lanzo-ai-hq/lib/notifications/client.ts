"use client";
/**
 * Browser side of notifications. Permission is requested ONLY from enableNotifications(), which the UI calls
 * from an explicit click. Push credentials never live here: the browser gets the VAPID public key from
 * /api/push/config and hands its subscription to the server.
 */
import type { Notification as HQNotification } from "@/lib/database/schema";
import { useHQ } from "@/lib/database/client";

const MODE_KEY = "hq.notify.mode"; // "push" | "local" | absent (off)
const DEVICE_KEY = "hq.notify.device"; // id of this browser's push subscription record
const SEEN_KEY = "hq.notify.seen"; // notification ids already shown locally (dedupe across tabs/reloads)
const SINCE_KEY = "hq.notify.since"; // only notifications created after enabling are shown; history is never replayed

export type NotifyMode = "push" | "local" | "off";

export type Support = {
  notifications: boolean;
  serviceWorker: boolean;
  push: boolean;
  ios: boolean;
  standalone: boolean;
  /** iPhone/iPad Safari tab: web push only works after Add to Home Screen. */
  needsInstall: boolean;
  permission: NotificationPermission | "unsupported";
};

export function isIOS() {
  if (typeof navigator === "undefined") return false;
  return /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
}

export function isStandalone() {
  if (typeof window === "undefined") return false;
  return window.matchMedia("(display-mode: standalone)").matches || (navigator as Navigator & { standalone?: boolean }).standalone === true;
}

export function support(): Support {
  const has = typeof window !== "undefined";
  const notifications = has && "Notification" in window;
  const serviceWorker = has && "serviceWorker" in navigator;
  const push = serviceWorker && "PushManager" in window;
  const ios = isIOS();
  const standalone = isStandalone();
  return {
    notifications,
    serviceWorker,
    push,
    ios,
    standalone,
    needsInstall: ios && !standalone,
    permission: notifications ? Notification.permission : "unsupported",
  };
}

export function currentMode(): NotifyMode {
  if (typeof localStorage === "undefined") return "off";
  const m = localStorage.getItem(MODE_KEY);
  if ((m === "push" || m === "local") && support().permission === "granted") return m;
  return "off";
}

export function thisDeviceId() {
  return typeof localStorage === "undefined" ? null : localStorage.getItem(DEVICE_KEY);
}

export function deviceLabel() {
  const ua = navigator.userAgent;
  const device = /iPhone/.test(ua) ? "iPhone" : isIOS() ? "iPad" : /Android/.test(ua) ? "Android" : /Mac/.test(ua) ? "Mac" : /Windows/.test(ua) ? "Windows PC" : /Linux/.test(ua) ? "Linux" : "Device";
  const browser = /Edg\//.test(ua) ? "Edge" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "Browser";
  return `${device} · ${isStandalone() ? "Installed app" : browser}`;
}

async function registration(): Promise<ServiceWorkerRegistration | null> {
  if (!("serviceWorker" in navigator)) return null;
  const existing = await navigator.serviceWorker.getRegistration();
  if (existing) return existing;
  // In development the SW is not auto-registered; enabling notifications registers it on demand.
  return navigator.serviceWorker.register("/sw.js", { scope: "/" });
}

function urlBase64ToUint8Array(base64: string) {
  const padding = "=".repeat((4 - (base64.length % 4)) % 4);
  const raw = atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

export type EnableResult =
  | { status: "push"; message: string }
  | { status: "local"; message: string }
  | { status: "needs-install" | "denied" | "unsupported" | "error"; message: string };

/** Must be called from a user gesture (click). This is the ONLY place permission is requested. */
export async function enableNotifications(): Promise<EnableResult> {
  const s = support();
  if (s.needsInstall)
    return { status: "needs-install", message: "On iPhone and iPad, add LANZO AI HQ to your Home Screen first (Share → Add to Home Screen), then open it from there and enable notifications." };
  if (!s.notifications) return { status: "unsupported", message: "This browser does not support notifications." };

  const permission = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
  if (permission !== "granted") return { status: "denied", message: "Notification permission was not granted. You can change it in your browser's site settings." };

  try {
    const cfg = await fetch("/api/push/config", { cache: "no-store" }).then((r) => r.json());
    const reg = await registration();
    if (cfg.ok && cfg.data.configured && reg && s.push) {
      await navigator.serviceWorker.ready;
      const key = urlBase64ToUint8Array(cfg.data.publicKey);
      let sub = await reg.pushManager.getSubscription();
      // A subscription made with a different server key cannot receive our pushes: replace it.
      if (sub && sub.options.applicationServerKey) {
        const current = new Uint8Array(sub.options.applicationServerKey);
        if (current.length !== key.length || current.some((b, i) => b !== key[i])) {
          await sub.unsubscribe();
          sub = null;
        }
      }
      sub ??= await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: key });
      const r = await fetch("/api/push/subscribe", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ subscription: sub.toJSON(), device_label: deviceLabel() }),
      }).then((x) => x.json());
      if (!r.ok) throw new Error(r.error);
      localStorage.setItem(DEVICE_KEY, r.data.id);
      localStorage.setItem(MODE_KEY, "push");
      return { status: "push", message: "Push notifications are on for this device, including when the app is closed." };
    }
    localStorage.setItem(MODE_KEY, "local");
    // Baseline on the server's clock: the newest notification that already exists.
    if (!localStorage.getItem(SINCE_KEY)) {
      const latest = useHQ.getState().snap?.notifications.reduce((m, n) => (n.created_at > m ? n.created_at : m), "") ?? "";
      localStorage.setItem(SINCE_KEY, latest || "0");
    }
    return {
      status: "local",
      message: cfg.ok && !cfg.data.configured
        ? "Browser notifications are on while LANZO AI HQ is open. Background push needs VAPID keys on the server (see Settings → Notifications)."
        : "Browser notifications are on while LANZO AI HQ is open.",
    };
  } catch (e) {
    return { status: "error", message: e instanceof Error ? e.message : "Could not enable notifications" };
  }
}

export async function disableNotifications() {
  localStorage.removeItem(MODE_KEY);
  localStorage.removeItem(DEVICE_KEY);
  localStorage.removeItem(SINCE_KEY);
  const reg = "serviceWorker" in navigator ? await navigator.serviceWorker.getRegistration() : undefined;
  const sub = await reg?.pushManager.getSubscription();
  if (sub) {
    await fetch("/api/push/subscribe", { method: "DELETE", headers: { "content-type": "application/json" }, body: JSON.stringify({ endpoint: sub.endpoint }) }).catch(() => {});
    await sub.unsubscribe().catch(() => {});
  }
}

function loadSeen(): Set<string> {
  try {
    return new Set(JSON.parse(localStorage.getItem(SEEN_KEY) ?? "[]"));
  } catch {
    return new Set();
  }
}

/**
 * Local (non-push) delivery: while the app is open and this device has no push subscription, show a system
 * notification for each new stored notification. Every one shown is a real stored notification; ids already
 * shown are remembered so reloads and other tabs never repeat them. Returns how many were shown.
 */
export async function showLocal(list: HQNotification[], prefs: Record<string, boolean>): Promise<number> {
  if (currentMode() !== "local") return 0;
  const since = localStorage.getItem(SINCE_KEY);
  if (since === null) return 0;
  const seen = loadSeen();
  const fresh = list.filter((n) => !n.read_at && n.created_at > since && !seen.has(n.id) && prefs[n.category] !== false);
  if (!fresh.length) return 0;
  for (const n of fresh) seen.add(n.id);
  localStorage.setItem(SEEN_KEY, JSON.stringify([...seen].slice(-500)));
  const reg = await registration().catch(() => null);
  for (const n of fresh.slice(0, 5)) {
    const url = n.url + (n.url.includes("?") ? "&" : "?") + "nid=" + encodeURIComponent(n.id);
    const opts: NotificationOptions = { body: n.body, tag: n.id, icon: "/icons/icon-192.png", badge: "/icons/badge-96.png", data: { url, id: n.id } };
    if (reg) await reg.showNotification(n.title, opts);
    else {
      const w = new Notification(n.title, opts);
      w.onclick = () => {
        window.focus();
        location.assign(url);
      };
    }
  }
  return Math.min(fresh.length, 5);
}

/** Home-screen / dock badge with the unread count, where supported (installed PWAs on iOS 16.4+, desktop). */
export function setBadge(count: number) {
  const nav = navigator as Navigator & { setAppBadge?: (n?: number) => Promise<void>; clearAppBadge?: () => Promise<void> };
  if (!nav.setAppBadge) return;
  (count > 0 ? nav.setAppBadge(count) : nav.clearAppBadge?.())?.catch(() => {});
}
