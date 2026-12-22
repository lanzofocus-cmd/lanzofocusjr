"use client";
import { useEffect, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Field, inputCls } from "@/components/ui/primitives";

const ZONES = ["Asia/Manila", "Asia/Singapore", "Asia/Tokyo", "Australia/Sydney", "Europe/London", "America/New_York", "America/Los_Angeles", "UTC"];

/** Daily morning brief: time and time zone (the zone also drives the office's day and night). */
export function BriefSettings() {
  const settings = useHQ((s) => s.snap?.settings);
  const [on, setOn] = useState(false);
  const [time, setTime] = useState("08:00");
  const [tz, setTz] = useState("Asia/Manila");
  useEffect(() => {
    if (!settings) return;
    setOn(!!settings.brief_time);
    if (settings.brief_time) setTime(settings.brief_time);
    setTz(settings.timezone);
  }, [settings]);
  if (!settings) return null;
  const save = () => api("/api/brief", "PATCH", { brief_time: on ? time : null, timezone: tz }, on ? `Morning brief set for ${time}` : "Morning brief turned off");
  return (
    <Card title="Morning brief">
      <p className="text-sm text-slate-300">A notification at the time you choose: videos ready, videos planned today, approvals waiting, tasks done since yesterday.</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-3 sm:items-end">
        <label className="flex min-h-11 items-center gap-2 text-sm text-slate-200">
          <input type="checkbox" className="h-5 w-5 accent-cyan-400" checked={on} onChange={(e) => setOn(e.target.checked)} data-testid="brief-on" />
          Send it every day
        </label>
        <Field label="Time">
          <input type="time" className={inputCls} value={time} onChange={(e) => setTime(e.target.value)} disabled={!on} aria-label="Brief time" data-testid="brief-time" />
        </Field>
        <Field label="Time zone">
          <select className={inputCls} value={tz} onChange={(e) => setTz(e.target.value)} aria-label="Time zone">
            {[...new Set([settings.timezone, ...ZONES])].map((z) => <option key={z} value={z}>{z.replace("_", " ")}</option>)}
          </select>
        </Field>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-3">
        <Button onClick={save} data-testid="brief-save">Save</Button>
        <p className="text-[11px] text-slate-500">It arrives when the app is next used after that time. To get it with the app closed too, the host needs a free wake-up timer (set up with the hosting).</p>
      </div>
    </Card>
  );
}
