"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, useHQ } from "@/lib/database/client";
import { Button, Card, Field, inputCls } from "@/components/ui/primitives";
import { EmployeeProfile } from "./EmployeeProfile";
import { ROLE_TOOL_CEILING, TOOLS } from "@/backend/permissions/policy";

export function EmployeePage({ id }: { id: string }) {
  const snap = useHQ((s) => s.snap);
  const a = snap?.agents.find((x) => x.id === id);
  const [form, setForm] = useState({ name: "", personality: "", model_tier: "balanced", department_id: "", enabled: true });
  const [tools, setTools] = useState<string[]>([]);
  useEffect(() => {
    if (a) {
      setForm({ name: a.name, personality: a.personality, model_tier: a.model_tier, department_id: a.department_id, enabled: a.enabled });
      setTools(a.tools);
    }
    // only when switching employee or after a save changes the stored record
  }, [a?.id, a?.updated_at]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  if (!a) return <div className="text-slate-400">Employee not found. <Link className="text-cyan-300" href="/employees">Back to directory</Link></div>;
  const pendingPerm = snap.approvals.find((p) => p.kind === "permission_change" && p.status === "pending" && p.payload.agent_id === a.id);

  return (
    <div className="mx-auto max-w-6xl">
      <Link href="/employees" className="mb-2 inline-block text-xs text-cyan-300 hover:underline">← Employee directory</Link>
      <h1 className="sr-only">{a.name}, {a.title}</h1>
      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <div className="glass rounded-2xl">
          <EmployeeProfile agentId={a.id} embedded />
        </div>
        <div className="space-y-6">
          <Card title="Configuration">
            <form
              className="space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                api(`/api/agents/${a.id}`, "PATCH", form, "Employee updated");
              }}
            >
              <Field label="Name"><input className={inputCls} value={form.name} maxLength={60} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
              <Field label="Personality"><textarea className={inputCls} rows={3} maxLength={500} value={form.personality} onChange={(e) => setForm({ ...form, personality: e.target.value })} /></Field>
              <Field label="Department">
                <select className={inputCls} value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
                  {snap.departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </Field>
              <Field label="Model tier" hint="The orchestrator still picks per task complexity, within your budget.">
                <select className={inputCls} value={form.model_tier} onChange={(e) => setForm({ ...form, model_tier: e.target.value })}>
                  <option value="fast">Fast (Haiku)</option>
                  <option value="balanced">Balanced (Sonnet)</option>
                  <option value="deep">Deep (Opus)</option>
                </select>
              </Field>
              <label className="flex items-center gap-2 text-sm text-slate-300">
                <input type="checkbox" checked={form.enabled} onChange={(e) => setForm({ ...form, enabled: e.target.checked })} /> Enabled (can receive tasks)
              </label>
              <Button className="w-full">Save configuration</Button>
            </form>
          </Card>
          <Card title="Tool permissions">
            <p className="mb-3 text-xs text-slate-400">Removing tools applies immediately. Granting a tool creates a request in the Approval Center.</p>
            <ul className="space-y-1.5">
              {ROLE_TOOL_CEILING[a.role].map((t) => (
                <li key={t}>
                  <label className="flex items-start gap-2 text-sm">
                    <input type="checkbox" className="mt-1" checked={tools.includes(t)} onChange={(e) => setTools(e.target.checked ? [...tools, t] : tools.filter((x) => x !== t))} />
                    <span>
                      <code className="text-cyan-200">{t}</code>
                      <span className="block text-xs text-slate-500">{TOOLS[t]?.description}</span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
            {pendingPerm && <p className="mt-3 rounded-lg bg-amber-300/10 p-2 text-xs text-amber-200">A permission request is waiting for approval: {pendingPerm.title}</p>}
            <Button
              className="mt-4 w-full"
              variant="ghost"
              onClick={async () => {
                const r = await api<{ approval: unknown }>(`/api/agents/${a.id}`, "PATCH", { tools });
                if (r) useHQ.getState().toast("ok", r.approval ? "Permission request sent to the Approval Center" : "Permissions updated");
              }}
            >
              Apply permissions
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}
