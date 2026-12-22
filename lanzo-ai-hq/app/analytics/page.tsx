"use client";
import { useHQ } from "@/lib/database/client";
import { Card, PageHeader, Stat } from "@/components/ui/primitives";
import { BarList } from "@/components/dashboard/charts";
import { agentMetrics } from "@/components/employee-panels/EmployeeProfile";
import { TASK_STATUSES } from "@/lib/database/schema";
import { TASK_STATUS_META } from "@/lib/utilities/status";
import { ChannelStats, latestStats } from "@/components/content/ChannelStats";

export default function Analytics() {
  const snap = useHQ((s) => s.snap);
  if (!snap) return <div className="text-slate-400">Loading…</div>;
  const finished = snap.tasks.filter((t) => ["completed", "approved", "failed"].includes(t.status));
  const success = finished.filter((t) => t.status !== "failed").length;
  const reviewed = snap.deliverables.filter((d) => d.status === "approved" || d.status === "rejected");
  const qcPass = reviewed.filter((d) => d.status === "approved").length;
  const followers = latestStats(snap.channel_stats).reduce((n, p) => n + (p.last?.followers ?? 0), 0);
  return (
    <div className="mx-auto max-w-7xl">
      <PageHeader title="Analytics" subtitle="Company performance from stored task, deliverable and review records, plus the channel numbers you type in. Automatic TikTok / YouTube import needs your accounts connected, which is not set up yet." />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Tasks finished" value={finished.length} />
        <Stat label="Success rate" value={finished.length ? `${Math.round((success / finished.length) * 100)}%` : "—"} accent="#34d399" />
        <Stat label="QC pass rate" value={reviewed.length ? `${Math.round((qcPass / reviewed.length) * 100)}%` : "—"} accent="#a78bfa" sub={`${reviewed.length} reviewed deliverables`} />
        <Stat label="Followers" value={snap.channel_stats.length ? new Intl.NumberFormat("en-US", { notation: "compact" }).format(followers) : "—"} accent="#22d3ee" sub="TikTok + YouTube, typed in" />
      </div>
      <div className="mt-6">
        <ChannelStats />
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        <Card title="Tasks by status">
          <BarList rows={TASK_STATUSES.map((s) => ({ label: TASK_STATUS_META[s].label, value: snap.tasks.filter((t) => t.status === s).length })).filter((r) => r.value > 0)} />
        </Card>
        <Card title="Completed tasks by employee">
          <BarList rows={snap.agents.map((a) => ({ label: a.name, value: agentMetrics(snap, a).done.length }))} empty="No completed tasks yet." />
        </Card>
        <Card title="Department performance (completed / total tasks)">
          <BarList
            rows={snap.departments.map((d) => {
              const ids = snap.agents.filter((a) => a.department_id === d.id).map((a) => a.id);
              const ts = snap.tasks.filter((t) => t.assigned_agent_id && ids.includes(t.assigned_agent_id));
              const done = ts.filter((t) => t.status === "completed" || t.status === "approved").length;
              return { label: d.name, value: ts.length ? Math.round((done / ts.length) * 100) : 0, sub: `${done}/${ts.length}` };
            })}
            format={(v) => `${v}%`}
          />
        </Card>
        <Card title="Failures by employee">
          <BarList rows={snap.agents.map((a) => ({ label: a.name, value: agentMetrics(snap, a).failed.length }))} empty="No failures recorded." />
        </Card>
      </div>
    </div>
  );
}
