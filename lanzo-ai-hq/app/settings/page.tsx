"use client";
import { useEffect, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Field, PageHeader, inputCls } from "@/components/ui/primitives";
import type { CompanySettings } from "@/lib/database/schema";
import { DeviceNotifications, NotificationPreferences } from "@/components/notifications/NotificationSettings";
import { BriefSettings } from "@/components/content/BriefSettings";
import { SecurityCard } from "@/components/security/SecurityCard";
import { wideningChanges } from "@/backend/execution/budget-guard";

type Sys = {
  supabase: boolean;
  supabase_secret: boolean;
  anthropic: boolean;
  push: boolean;
  store: "local" | "supabase";
  supabase_env: { url_valid: boolean; url_set: boolean; publishable_key_set: boolean; publishable_key_valid: boolean; secret_key_set: boolean; secret_key_valid: boolean };
  phase: number;
};

export default function Settings() {
  const snap = useHQ((s) => s.snap);
  const [f, setF] = useState<CompanySettings | null>(null);
  const [sys, setSys] = useState<Sys | null>(null);
  const [confirmPw, setConfirmPw] = useState("");
  useEffect(() => { if (snap && !f) setF(snap.settings); }, [snap, f]);
  useEffect(() => { fetch("/api/system").then((r) => r.json()).then((j) => j.ok && setSys(j.data)); }, []);
  if (!snap || !f) return <div className="text-slate-400">Loading…</div>;
  const widening = wideningChanges(snap.settings, f);
  const num = (k: keyof CompanySettings) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value === "" ? 0 : Number(e.target.value) });

  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="Settings" subtitle="Spending limits, safety switches, graphics and data." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Spending controls">
          <form className="space-y-4" onSubmit={async (e) => {
            e.preventDefault();
            const { company_name, daily_limit_usd, monthly_limit_usd, per_task_limit_usd, alert_threshold, spending_suspended, graphics_quality } = f;
            const r = await api("/api/settings", "PATCH", { company_name, daily_limit_usd, monthly_limit_usd, per_task_limit_usd, alert_threshold, spending_suspended, graphics_quality, ...(widening.length ? { confirm_password: confirmPw } : {}) }, "Settings saved");
            if (r) setConfirmPw("");
          }}>
            <Field label="Company name"><input className={inputCls} value={f.company_name} maxLength={80} onChange={(e) => setF({ ...f, company_name: e.target.value })} /></Field>
            <div className="grid grid-cols-3 gap-3">
              <Field label="Daily limit $"><input type="number" min={0} step={0.5} className={inputCls} value={f.daily_limit_usd} onChange={num("daily_limit_usd")} /></Field>
              <Field label="Monthly limit $"><input type="number" min={0} step={1} className={inputCls} value={f.monthly_limit_usd} onChange={num("monthly_limit_usd")} /></Field>
              <Field label="Per task $"><input type="number" min={0} step={0.05} className={inputCls} value={f.per_task_limit_usd} onChange={num("per_task_limit_usd")} /></Field>
            </div>
            <Field label={`Alert threshold: ${Math.round(f.alert_threshold * 100)}%`}><input type="range" min={0.1} max={1} step={0.05} className="w-full accent-cyan-400" value={f.alert_threshold} onChange={num("alert_threshold")} /></Field>
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input type="checkbox" checked={f.spending_suspended} onChange={(e) => setF({ ...f, spending_suspended: e.target.checked })} /> Suspend all API spending (emergency stop)
            </label>
            <p className="text-xs text-slate-500">External publishing always requires CEO approval; this cannot be turned off.</p>
            <Field label="Office graphics quality">
              <select className={inputCls} value={f.graphics_quality} onChange={(e) => setF({ ...f, graphics_quality: e.target.value as CompanySettings["graphics_quality"] })}>
                <option value="high">High (bloom, full lighting)</option>
                <option value="medium">Medium</option>
                <option value="low">Low (mobile / older GPUs)</option>
              </select>
            </Field>
            {widening.length > 0 && (
              <div className="rounded-xl border border-amber-300/30 bg-amber-300/5 p-3">
                <p className="mb-2 text-xs text-amber-100">Raising spending power ({widening.join(", ")}) needs your password. Limits are never raised automatically.</p>
                <input type="password" className={inputCls} placeholder="Your password" autoComplete="current-password" value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)} aria-label="Confirm password to raise limits" />
              </div>
            )}
            <Button disabled={widening.length > 0 && !confirmPw}>Save settings</Button>
          </form>
        </Card>
        <div className="space-y-6">
          <Card title="Integrations">
            <ul className="space-y-2 text-sm">
              {[
                ["Supabase URL", sys?.supabase_env.url_valid, "NEXT_PUBLIC_SUPABASE_URL"],
                ["Supabase publishable key", sys?.supabase_env.publishable_key_valid, "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"],
                ["Supabase secret key (server/workers)", sys?.supabase_env.secret_key_valid, "SUPABASE_SECRET_KEY"],
                ["Claude API", sys?.anthropic, "ANTHROPIC_API_KEY"],
                ["Web push (VAPID)", sys?.push, "VAPID_PUBLIC_KEY · VAPID_PRIVATE_KEY · VAPID_SUBJECT"],
                ["Video production tools", false, "Not built yet (Phase 4)"],
                ["Social publishing", false, "Not built yet (Phase 4)"],
              ].map(([k, v, env]) => (
                <li key={k as string} className="flex items-start justify-between gap-3 rounded-lg bg-white/[0.03] px-3 py-2">
                  <span className="text-slate-200">{k}<span className="block font-mono text-[11px] text-slate-500">{env}</span></span>
                  <span className={`shrink-0 text-xs font-semibold ${v ? "text-emerald-300" : "text-slate-500"}`}>{v ? "Configured" : "Not configured"}</span>
                </li>
              ))}
            </ul>
            {sys && (sys.supabase_env.url_set && !sys.supabase_env.url_valid || sys.supabase_env.publishable_key_set && !sys.supabase_env.publishable_key_valid || sys.supabase_env.secret_key_set && !sys.supabase_env.secret_key_valid) && (
              <p className="mt-3 rounded-lg bg-amber-300/10 p-2 text-xs text-amber-200">A Supabase variable is set but does not look right (expected https://&lt;ref&gt;.supabase.co, sb_publishable_…, sb_secret_…).</p>
            )}
            <p className="mt-3 text-xs text-slate-500">
              Active data store: <b>{sys?.store === "supabase" ? "Supabase" : "local file (.data/hq.json)"}</b>. Only set/not-set is shown here; key values are never sent to the browser.
            </p>
          </Card>
          <SecurityCard />
          <DeviceNotifications />
          <NotificationPreferences />
          <BriefSettings />
          <Card title="Demo data">
            <p className="text-sm text-slate-400">Records marked DEMO are seeded samples so the office has something to show before AI workers exist.</p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button variant="ghost" onClick={() => confirm("Delete all DEMO records? Your own tasks and settings are kept.") && api("/api/demo", "POST", { action: "clear" }, "Demo data removed")}>Clear demo data</Button>
              <Button variant="danger" onClick={() => confirm("Reset the whole HQ to its initial state? This deletes everything you created.") && api("/api/demo", "POST", { action: "reset" }, "HQ reset").then(() => setF(null))}>Reset everything</Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
