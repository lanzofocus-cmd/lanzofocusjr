"use client";
import { useEffect, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Icon } from "@/components/ui/primitives";
import { NOTIFICATION_CATEGORIES } from "@/lib/database/schema";
import { CATEGORY_META } from "@/lib/notifications/categories";
import { currentMode, disableNotifications, enableNotifications, support, thisDeviceId, type NotifyMode, type Support } from "@/lib/notifications/client";
import { timeAgo } from "@/lib/utilities/status";

/** "Enable on this device": the only control that asks the browser for notification permission. */
export function DeviceNotifications() {
  const snap = useHQ((s) => s.snap);
  const toast = useHQ((s) => s.toast);
  const [sup, setSup] = useState<Support | null>(null);
  const [mode, setMode] = useState<NotifyMode>("off");
  const [pushReady, setPushReady] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [me, setMe] = useState<string | null>(null);

  useEffect(() => {
    setSup(support());
    setMode(currentMode());
    setMe(thisDeviceId());
    fetch("/api/push/config").then((r) => r.json()).then((j) => setPushReady(!!j.ok && j.data.configured)).catch(() => setPushReady(false));
  }, []);

  const enable = async () => {
    setBusy(true);
    const r = await enableNotifications();
    setBusy(false);
    setMsg(r.message);
    setSup(support());
    setMode(currentMode());
    setMe(thisDeviceId());
    toast(r.status === "push" || r.status === "local" ? "ok" : "error", r.status === "push" ? "Push notifications enabled" : r.status === "local" ? "Browser notifications enabled" : r.message);
    useHQ.getState().refresh();
  };
  const disable = async () => {
    setBusy(true);
    await disableNotifications();
    setBusy(false);
    setMode("off");
    setMe(null);
    setMsg("Notifications are off on this device. History is still kept in the notification center.");
    useHQ.getState().refresh();
  };
  const test = async () => {
    setBusy(true);
    const r = await fetch("/api/push/test", { method: "POST" }).then((x) => x.json());
    setBusy(false);
    if (!r.ok) return toast("error", r.error);
    const p = r.data.push;
    setMsg(p.delivered > 0 ? `Test sent to ${p.delivered} device${p.delivered === 1 ? "" : "s"}.` : `Test stored in the notification center. Push not delivered: ${p.skipped_reason ?? "no device accepted it"}.`);
    useHQ.getState().refresh();
  };

  if (!sup) return null;
  const devices = snap?.push_devices ?? [];

  return (
    <Card title="Notifications on this device">
      <div className="space-y-4 text-sm" data-testid="device-notifications">
        <div className="flex flex-wrap items-center gap-3">
          <span className={`inline-flex items-center gap-2 rounded-lg px-2.5 py-1 text-xs font-semibold ${mode === "off" ? "bg-white/5 text-slate-300" : "bg-emerald-400/10 text-emerald-200"}`}>
            <span className={`h-2 w-2 rounded-full ${mode === "off" ? "bg-slate-500" : "bg-emerald-400"}`} />
            {mode === "push" ? "Push on (works when the app is closed)" : mode === "local" ? "On while the app is open" : sup.permission === "denied" ? "Blocked in browser settings" : "Off"}
          </span>
          {mode === "off" ? (
            <Button onClick={enable} disabled={busy || !sup.notifications && !sup.needsInstall} data-testid="enable-notifications">
              <Icon name="bell" /> Enable notifications
            </Button>
          ) : (
            <>
              <Button variant="ghost" onClick={disable} disabled={busy}>Turn off on this device</Button>
              {mode === "local" && pushReady && <Button variant="subtle" onClick={enable} disabled={busy}>Upgrade to push</Button>}
            </>
          )}
          <Button variant="subtle" onClick={test} disabled={busy} title="Creates a real, clearly labelled test notification and pushes it to every subscribed device">
            Send test
          </Button>
        </div>

        {sup.needsInstall && (
          <div className="rounded-xl border border-cyan-400/20 bg-cyan-400/5 p-3 text-slate-200" data-testid="ios-install-hint">
            <p className="font-medium text-white">Install the app to get notifications on iPhone and iPad</p>
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-slate-300">
              <li>Tap the <Icon name="share" className="inline h-4 w-4" /> Share button in Safari.</li>
              <li>Choose <b>Add to Home Screen</b>, then <b>Add</b>.</li>
              <li>Open LANZO AI HQ from your Home Screen and tap <b>Enable notifications</b> here.</li>
            </ol>
            <p className="mt-2 text-xs text-slate-400">Requires iOS / iPadOS 16.4 or later. Apple only allows web push for installed web apps.</p>
          </div>
        )}
        {sup.permission === "denied" && <p className="text-amber-200">Notifications are blocked for this site. Allow them in your browser or system settings, then press Enable again.</p>}
        {pushReady === false && (
          <p className="text-xs text-slate-400">
            Background push is not configured on the server (VAPID keys missing), so notifications on this device only appear while the app is open. See <code className="text-cyan-200">docs/setup.md</code> → Push notifications.
          </p>
        )}
        {msg && <p className="text-slate-300" role="status">{msg}</p>}

        <div>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">Devices receiving push ({devices.length})</h3>
          {devices.length === 0 ? (
            <p className="text-xs text-slate-500">No devices are subscribed to push yet.</p>
          ) : (
            <ul className="divide-y divide-white/5 rounded-xl border border-white/5">
              {devices.map((d) => (
                <li key={d.id} className="flex items-center gap-3 px-3 py-2">
                  <Icon name="phone" className="h-4 w-4 text-slate-400" />
                  <div className="min-w-0 flex-1">
                    <div className="truncate text-slate-200">
                      {d.device_label} {d.id === me && <span className="ml-1 rounded bg-cyan-400/15 px-1.5 text-[10px] font-bold text-cyan-200">THIS DEVICE</span>}
                    </div>
                    <div className="text-[11px] text-slate-500">Added {timeAgo(d.created_at)} · {d.last_success_at ? `last delivered ${timeAgo(d.last_success_at)}` : "nothing delivered yet"}</div>
                  </div>
                  <Button size="sm" variant="danger" onClick={() => api(`/api/push/devices/${d.id}`, "DELETE", undefined, "Device removed")}>Remove</Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </Card>
  );
}

/** Per-category on/off. Stored on the company account, so it applies to every device. */
export function NotificationPreferences() {
  const prefs = useHQ((s) => s.snap?.settings.notification_prefs);
  if (!prefs) return null;
  const set = (k: string, v: boolean) => api("/api/notifications/preferences", "PATCH", { [k]: v });
  return (
    <Card title="What to notify me about">
      <p className="mb-3 text-xs text-slate-400">Applies to every device on this company account. Turned-off categories are still recorded in the notification center but never pushed.</p>
      <ul className="space-y-1" data-testid="notification-prefs">
        {NOTIFICATION_CATEGORIES.map((c) => {
          const meta = CATEGORY_META[c];
          const on = prefs[c] !== false;
          return (
            <li key={c} className="flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-white/[0.03]">
              <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg" style={{ background: meta.color + "1f", color: meta.color }}>
                <Icon name={meta.icon} />
              </span>
              <div className="min-w-0 flex-1">
                <div className="text-sm text-slate-100">{meta.label}</div>
                <div className="text-xs text-slate-500">{meta.hint}</div>
              </div>
              <button
                role="switch"
                aria-checked={on}
                aria-label={meta.label}
                onClick={() => set(c, !on)}
                className={`relative h-6 w-11 shrink-0 rounded-full transition ${on ? "bg-cyan-500" : "bg-slate-700"}`}
              >
                <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all ${on ? "left-[22px]" : "left-0.5"}`} />
              </button>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
