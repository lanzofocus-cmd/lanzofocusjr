"use client";
import Link from "next/link";
import { useHQ } from "@/lib/database/client";
import { AgentStatusPill, DemoTag, PageHeader } from "@/components/ui/primitives";
import { Avatar, agentMetrics } from "@/components/employee-panels/EmployeeProfile";

export default function Employees() {
  const snap = useHQ((s) => s.snap);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader title="Employee directory" subtitle="Every AI employee, their department, live status and track record. Add employees on the Company page." />
      {snap.departments.map((d) => {
        const staff = snap.agents.filter((a) => a.department_id === d.id);
        if (!staff.length) return null;
        return (
          <section key={d.id} className="mb-8">
            <h2 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em]" style={{ color: d.color }}>
              <span className="h-2 w-2 rounded-full" style={{ background: d.color }} /> {d.name}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {staff.map((a) => {
                const m = agentMetrics(snap, a);
                const t = a.current_task_id ? snap.tasks.find((x) => x.id === a.current_task_id) : undefined;
                return (
                  <Link key={a.id} href={`/employees/${a.id}`} className="glass group rounded-2xl p-5 transition hover:border-cyan-300/40">
                    <div className="flex items-start gap-4">
                      <Avatar agent={a} />
                      <div className="min-w-0 flex-1">
                        <div className="font-semibold text-white group-hover:text-cyan-100">{a.name}</div>
                        <div className="text-sm text-slate-400">{a.title}</div>
                        <div className="mt-2 flex items-center gap-2">
                          <AgentStatusPill status={a.status} />
                          {snap.agent_status_source[a.id] === "demo" && <DemoTag />}
                        </div>
                      </div>
                    </div>
                    <div className="mt-4 truncate text-xs text-slate-500">{t ? `Working on: ${t.title}` : "No active assignment"}</div>
                    <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                      {[["Done", m.done.length], ["Active", m.active.length], ["Failed", m.failed.length]].map(([k, v]) => (
                        <div key={k} className="rounded-lg bg-white/[0.03] py-1.5">
                          <div className="text-base font-semibold tabular-nums text-white">{v}</div>
                          <div className="text-[10px] uppercase tracking-wider text-slate-500">{k}</div>
                        </div>
                      ))}
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>
        );
      })}
    </div>
  );
}
