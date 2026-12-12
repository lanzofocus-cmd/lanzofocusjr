"use client";
import { useHQ } from "@/lib/database/client";
import { summarize, checkBudget } from "@/backend/execution/budget";
import { Card, DemoTag, EstimatedTag, PageHeader, Stat } from "@/components/ui/primitives";
import { BarList, Columns } from "@/components/dashboard/charts";
import { MODELS } from "@/lib/claude/models";
import { usd, timeAgo } from "@/lib/utilities/status";
import Link from "next/link";

export default function Costs() {
  const snap = useHQ((s) => s.snap);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const { settings, usage } = snap;
  const s = summarize(usage);
  const budget = checkBudget(settings, usage);
  const days = [...Array(14)].map((_, i) => {
    const d = new Date(Date.now() - (13 - i) * 86400000).toISOString().slice(0, 10);
    return { label: d.slice(5), value: usage.filter((u) => u.created_at.startsWith(d)).reduce((a, u) => a + u.cost_usd, 0) };
  });
  const tasksWithCost = Object.entries(s.byTask);
  const avgPerTask = tasksWithCost.length ? tasksWithCost.reduce((a, [, v]) => a + v, 0) / tasksWithCost.length : 0;
  const tokens = usage.reduce((a, u) => a + u.input_tokens + u.output_tokens, 0);
  const verified = usage.filter((u) => u.verified).reduce((a, u) => a + u.cost_usd, 0);
  const pct = (v: number, l: number) => (l > 0 ? Math.min(100, (v / l) * 100) : 100);

  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader title="API usage & costs" subtitle="Costs are estimated from recorded token counts and the published price list, until reconciled against the provider's cost report (verified). Limits are enforced by workers before every API call." action={<Link href="/settings" className="text-sm text-cyan-300 hover:underline">Edit limits →</Link>} />
      {!budget.allowed && <div className="mb-4 rounded-xl border border-red-400/30 bg-red-500/10 p-3 text-sm text-red-100">Spending blocked: {budget.reason}. Workers will not start new API calls.</div>}
      {budget.alerts.map((a) => <div key={a} className="mb-4 rounded-xl border border-amber-300/30 bg-amber-300/10 p-3 text-sm text-amber-100">Alert: {a}</div>)}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Today" value={usd(s.today)} sub={<><EstimatedTag /> limit ${settings.daily_limit_usd.toFixed(2)}</>} />
        <Stat label="This month" value={usd(s.month)} sub={<><EstimatedTag /> limit ${settings.monthly_limit_usd.toFixed(2)}</>} />
        <Stat label="Avg. cost per task" value={usd(avgPerTask)} sub={<><EstimatedTag /> limit ${settings.per_task_limit_usd.toFixed(2)}</>} accent="#a78bfa" />
        <Stat label="Verified spend" value={usd(verified)} sub={`${tokens.toLocaleString()} tokens logged`} accent="#34d399" />
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="Budget usage" className="lg:col-span-1">
          {[["Daily", s.today, settings.daily_limit_usd], ["Monthly", s.month, settings.monthly_limit_usd]].map(([k, v, l]) => (
            <div key={k as string} className="mb-4">
              <div className="mb-1 flex justify-between text-sm"><span className="text-slate-300">{k}</span><span className="tabular-nums text-slate-100">{usd(v as number)} / ${(l as number).toFixed(2)}</span></div>
              <div className="h-2 rounded bg-white/5"><div className="h-2 rounded bg-cyan-400/80" style={{ width: `${pct(v as number, l as number)}%` }} /></div>
            </div>
          ))}
          <p className="text-xs text-slate-500">Alert at {Math.round(settings.alert_threshold * 100)}% of a limit. Spending {settings.spending_suspended ? "is suspended" : "is allowed"}.</p>
        </Card>
        <Card title="Daily spend, last 14 days" className="lg:col-span-2">
          <Columns rows={days} format={(v) => usd(v)} />
        </Card>
        <Card title="Cost by employee">
          <BarList rows={snap.agents.map((a) => ({ label: a.name, value: s.byAgent[a.id] ?? 0 }))} format={usd} empty="No usage recorded." />
        </Card>
        <Card title="Cost by task">
          <BarList rows={tasksWithCost.map(([id, v]) => ({ label: snap.tasks.find((t) => t.id === id)?.title ?? id, value: v }))} format={usd} empty="No usage recorded." />
        </Card>
        <Card title="Model price list (USD / 1M tokens)">
          <ul className="space-y-2 text-sm">
            {Object.entries(MODELS).map(([tier, m]) => (
              <li key={tier} className="flex justify-between"><span><code className="text-cyan-200">{m.id}</code> <span className="text-xs text-slate-500">{tier}</span></span><span className="tabular-nums text-slate-300">${m.input} in / ${m.output} out</span></li>
            ))}
          </ul>
        </Card>
      </div>
      <Card title="Usage log" className="mt-6" padded={false}>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-sm">
            <thead><tr className="border-b border-white/5 text-left text-[10px] uppercase tracking-wider text-slate-500">{["When", "Employee", "Model", "Input", "Output", "Cost", ""].map((h) => <th key={h} className="px-4 py-2.5 font-semibold">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-white/5">
              {[...usage].sort((a, b) => b.created_at.localeCompare(a.created_at)).map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2 text-slate-400">{timeAgo(u.created_at)}</td>
                  <td className="px-4 py-2 text-slate-200">{snap.agents.find((a) => a.id === u.agent_id)?.name}</td>
                  <td className="px-4 py-2 font-mono text-xs text-slate-400">{u.model}</td>
                  <td className="px-4 py-2 tabular-nums">{u.input_tokens.toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{u.output_tokens.toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{usd(u.cost_usd)} {u.verified ? <span className="text-[10px] text-emerald-300">VERIFIED</span> : <EstimatedTag />}</td>
                  <td className="px-4 py-2"><DemoTag show={u.is_demo} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
