import type { AgentStatus, TaskStatus } from "@/lib/database/schema";

export const AGENT_STATUS_META: Record<AgentStatus, { label: string; color: string }> = {
  idle: { label: "Idle", color: "#64748b" },
  thinking: { label: "Thinking", color: "#a78bfa" },
  working: { label: "Working", color: "#22d3ee" },
  communicating: { label: "Communicating", color: "#38bdf8" },
  waiting: { label: "Waiting", color: "#fbbf24" },
  reviewing: { label: "Reviewing", color: "#818cf8" },
  completed: { label: "Completed", color: "#34d399" },
  error: { label: "Error", color: "#f87171" },
};

export const TASK_STATUS_META: Record<TaskStatus, { label: string; color: string }> = {
  pending: { label: "Pending", color: "#94a3b8" },
  queued: { label: "Queued", color: "#38bdf8" },
  in_progress: { label: "In progress", color: "#22d3ee" },
  waiting: { label: "Waiting", color: "#fbbf24" },
  under_review: { label: "Under review", color: "#818cf8" },
  approved: { label: "Approved", color: "#34d399" },
  rejected: { label: "Rejected", color: "#fb923c" },
  completed: { label: "Completed", color: "#10b981" },
  failed: { label: "Failed", color: "#f87171" },
  cancelled: { label: "Cancelled", color: "#64748b" },
};

export const PRIORITY_COLOR = { low: "#64748b", normal: "#38bdf8", high: "#fbbf24", urgent: "#f87171" } as const;

export function timeAgo(iso: string, now = Date.now()): string {
  const s = Math.max(0, Math.round((now - Date.parse(iso)) / 1000));
  if (s < 60) return `${s}s ago`;
  const m = Math.round(s / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.round(m / 60);
  if (h < 48) return `${h}h ago`;
  return `${Math.round(h / 24)}d ago`;
}

export const usd = (n: number) => `$${n < 1 ? n.toFixed(4) : n.toFixed(2)}`;
