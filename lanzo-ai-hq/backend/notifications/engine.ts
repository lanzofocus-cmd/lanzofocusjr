/**
 * Notification engine.
 *
 * Notifications are DERIVED from real state changes: the store takes a fingerprint of the
 * company state before a write and compares it with the state after. Any writer (CEO API
 * commands today, background workers in Phase 2) therefore produces notifications through
 * the same rules, and nothing can create a notification without a matching stored event.
 *
 * Rules
 *   task_completed     a non-demo task moved to "completed"
 *   approval_required  a new pending approval requested by an employee (not by the CEO)
 *   employee_error     a new "error" task event, or an employee whose status became "error"
 *   manager_attention  a new message from the Manager to the CEO asking for something
 *   spending           daily or monthly spend (non-demo usage) reached 80% / 100% of its limit
 *
 * Duplicate prevention: every notification has a dedupe_key derived from the event identity
 * (task id, approval id, event id, month + threshold...). A key that already exists is never
 * inserted again. Demo records never produce notifications.
 */
import type { Notification, NotificationCategory } from "@/lib/database/schema";
import type { StoredState } from "@/lib/database/seed";
import { summarize } from "@/backend/execution/budget";
import { newId } from "@/lib/utilities/id";
import { CATEGORY_META } from "@/lib/notifications/categories";

export type Fingerprint = {
  taskStatus: Map<string, string>;
  approvalIds: Set<string>;
  agentStatus: Map<string, string>;
  eventIds: Set<string>;
  messageIds: Set<string>;
};

export function fingerprint(s: StoredState): Fingerprint {
  return {
    taskStatus: new Map(s.tasks.map((t) => [t.id, t.status])),
    approvalIds: new Set(s.approvals.map((a) => a.id)),
    agentStatus: new Map(s.agents.map((a) => [a.id, a.status])),
    eventIds: new Set(s.task_events.map((e) => e.id)),
    messageIds: new Set(s.messages.map((m) => m.id)),
  };
}

export type Draft = Omit<Notification, "id" | "created_at" | "read_at" | "push">;

const ATTENTION_KINDS = new Set(["clarification_request", "problem_report", "assistance_request", "deliverable"]);
export const SPEND_THRESHOLDS = [0.8, 1] as const;

export function deriveNotifications(before: Fingerprint, s: StoredState, now = new Date()): Draft[] {
  const out: Draft[] = [];
  const agentName = (id: string | null | undefined) => (id ? (s.agents.find((a) => a.id === id)?.name ?? "An employee") : "An employee");
  const taskUrl = (id: string) => `/tasks?task=${encodeURIComponent(id)}`;

  // 1. Task completed
  for (const t of s.tasks) {
    if (t.is_demo || t.status !== "completed" || before.taskStatus.get(t.id) === "completed") continue;
    out.push({
      category: "task_completed",
      title: `${agentName(t.assigned_agent_id)} completed a task`,
      body: t.title,
      url: taskUrl(t.id),
      dedupe_key: `task-completed:${t.id}`,
      task_id: t.id,
      approval_id: null,
      agent_id: t.assigned_agent_id,
    });
  }

  // 2. Approval required (requests the CEO made themselves are not alerted back to them)
  for (const a of s.approvals) {
    if (a.is_demo || before.approvalIds.has(a.id) || a.status !== "pending" || a.requested_by === "ceo") continue;
    out.push({
      category: "approval_required",
      title: "Approval required",
      body: `${agentName(a.requested_by)}: ${a.title}`,
      url: `/approvals?approval=${encodeURIComponent(a.id)}`,
      dedupe_key: `approval:${a.id}`,
      task_id: a.task_id,
      approval_id: a.id,
      agent_id: a.requested_by,
    });
  }

  // 3. Employee errors: new error events first, then status changes without an event.
  const erroredAgents = new Set<string>();
  for (const e of s.task_events) {
    if (e.is_demo || e.type !== "error" || before.eventIds.has(e.id)) continue;
    const agent = e.agent_id ?? (e.actor.startsWith("agent-") ? e.actor : null);
    if (agent) erroredAgents.add(agent);
    out.push({
      category: "employee_error",
      title: `${agentName(agent)} hit an error`,
      body: e.message,
      url: taskUrl(e.task_id),
      dedupe_key: `error-event:${e.id}`,
      task_id: e.task_id,
      approval_id: null,
      agent_id: agent,
    });
  }
  for (const a of s.agents) {
    if (a.status !== "error" || before.agentStatus.get(a.id) === "error" || erroredAgents.has(a.id)) continue;
    if (s.agent_status_source[a.id] === "demo") continue;
    out.push({
      category: "employee_error",
      title: `${a.name} is in an error state`,
      body: a.current_task_id ? (s.tasks.find((t) => t.id === a.current_task_id)?.title ?? "") : "No task attached",
      url: a.current_task_id ? taskUrl(a.current_task_id) : `/employees/${a.id}`,
      dedupe_key: `agent-error:${a.id}:${a.updated_at}`,
      task_id: a.current_task_id,
      approval_id: null,
      agent_id: a.id,
    });
  }

  // 4. Manager needs the CEO's attention
  const managers = new Set(s.agents.filter((a) => a.role === "manager").map((a) => a.id));
  for (const m of s.messages) {
    if (m.is_demo || before.messageIds.has(m.id) || m.to !== "ceo" || !managers.has(m.from) || !ATTENTION_KINDS.has(m.kind)) continue;
    out.push({
      category: "manager_attention",
      title: `${agentName(m.from)} needs your attention`,
      body: m.subject || m.body.slice(0, 200),
      url: m.task_id ? taskUrl(m.task_id) : "/communications",
      dedupe_key: `message:${m.id}`,
      task_id: m.task_id,
      approval_id: null,
      agent_id: m.from,
    });
  }

  // 5. Monthly spending thresholds (real usage only; one notification per threshold per month)
  const real = s.usage.filter((u) => !u.is_demo);
  const month = now.toISOString().slice(0, 7);
  const spent = summarize(real, now).month;
  const limit = s.settings.monthly_limit_usd;
  for (const th of SPEND_THRESHOLDS) {
    if (limit <= 0 || spent < limit * th) continue;
    const pct = Math.round(th * 100);
    out.push({
      category: "spending",
      title: pct >= 100 ? "Monthly API limit reached" : `Monthly API spend at ${pct}%`,
      body: `$${spent.toFixed(2)} of $${limit.toFixed(2)} this month (estimated).${pct >= 100 ? " New AI work is blocked until the limit is raised or the month ends." : ""}`,
      url: "/costs",
      dedupe_key: `spend:${month}:${pct}`,
      task_id: null,
      approval_id: null,
      agent_id: null,
    });
  }

  // 6. Daily spending thresholds (one notification per threshold per UTC day)
  const day = now.toISOString().slice(0, 10);
  const today = summarize(real, now).today;
  const dayLimit = s.settings.daily_limit_usd;
  for (const th of SPEND_THRESHOLDS) {
    if (dayLimit <= 0 || today < dayLimit * th) continue;
    const pct = Math.round(th * 100);
    out.push({
      category: "spending",
      title: pct >= 100 ? "Daily API limit reached" : `Daily API spend at ${pct}%`,
      body: `$${today.toFixed(2)} of $${dayLimit.toFixed(2)} today (estimated).${pct >= 100 ? " New AI work is blocked until tomorrow (UTC) or until you raise the limit." : ""}`,
      url: "/costs",
      dedupe_key: `spend-day:${day}:${pct}`,
      task_id: null,
      approval_id: null,
      agent_id: null,
    });
  }

  return out;
}

const MAX_HISTORY = 1000;

/** Insert drafts whose dedupe_key is new. Returns the notifications actually created. */
export function applyDrafts(s: StoredState, drafts: Draft[], now = new Date()): Notification[] {
  const seen = new Set(s.notifications.map((n) => n.dedupe_key));
  const created: Notification[] = [];
  for (const d of drafts) {
    if (seen.has(d.dedupe_key)) continue;
    seen.add(d.dedupe_key);
    const n: Notification = { ...d, id: newId("ntf"), created_at: now.toISOString(), read_at: null, push: { attempted: 0, delivered: 0, skipped_reason: null } };
    s.notifications.push(n);
    created.push(n);
  }
  if (s.notifications.length > MAX_HISTORY) s.notifications.splice(0, s.notifications.length - MAX_HISTORY);
  return created;
}

export function categoryLabel(c: NotificationCategory): string {
  return CATEGORY_META[c].label;
}
