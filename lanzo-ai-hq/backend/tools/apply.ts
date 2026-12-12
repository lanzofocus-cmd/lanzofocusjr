/**
 * Executes one AI employee tool call against company state. Runs inside a store mutation.
 * Order of checks: tool is internal → role ceiling + employee's own tool list (checkTool) →
 * input validates (Zod) → task still active → action. Sensitive tools only open approvals.
 * Nothing here talks to the outside world.
 */
import type { StoredState } from "@/lib/database/seed";
import type { Agent, Deliverable, Task, TaskEvent } from "@/lib/database/schema";
import { checkTool } from "@/backend/permissions/policy";
import { dependenciesMet, transition } from "@/backend/execution/task-state";
import { newId } from "@/lib/utilities/id";
import { DELIVERABLE_TOOLS, TOOL_INPUTS, type InternalTool } from "./definitions";

export const LIMITS = {
  /** Sub-tasks one Manager task may create. */
  maxSubtasks: 12,
  /** Revision rounds before a task fails and goes back to the Manager. */
  maxRevisions: 3,
};

export type ToolCtx = { agentId: string; taskId: string; now: string };
export type ToolResult = { ok: boolean; content: string };

const fail = (content: string): ToolResult => ({ ok: false, content });

export function logEvent(s: StoredState, task: Task, type: TaskEvent["type"], message: string, actor: string, now: string) {
  s.task_events.push({ id: newId("evt"), task_id: task.id, agent_id: task.assigned_agent_id, type, message: message.slice(0, 4000), actor, created_at: now, is_demo: false });
}

function agentByRole(s: StoredState, role: string): Agent | undefined {
  return s.agents.find((a) => a.role === role && a.enabled && !a.is_demo) ?? s.agents.find((a) => a.role === role && a.enabled);
}

/** Queue every pending task whose assignee is set and whose dependencies are now met. */
export function promoteReady(s: StoredState, now: string) {
  const statusOf = (id: string) => s.tasks.find((x) => x.id === id)?.status;
  for (const t of s.tasks) {
    if (t.status === "pending" && !t.paused && t.assigned_agent_id && dependenciesMet(t.dependencies, statusOf)) {
      t.status = transition(t.status, "queued");
      logEvent(s, t, "queued", "Dependencies finished: queued for execution", "system", now);
    }
  }
}

export function applyToolCall(s: StoredState, ctx: ToolCtx, name: string, rawInput: unknown): ToolResult {
  const agent = s.agents.find((a) => a.id === ctx.agentId);
  const task = s.tasks.find((t) => t.id === ctx.taskId);
  if (!agent || !task) return fail("Employee or task no longer exists");
  if (!(name in TOOL_INPUTS)) return fail(`Tool "${name}" is not available`);
  const perm = checkTool(agent.role, agent.tools, name);
  if (!perm.allowed) return fail(perm.reason);
  if (task.status !== "in_progress" || task.paused) return fail(`Task is ${task.paused ? "paused" : task.status}; stop working on it`);
  const parsed = TOOL_INPUTS[name as InternalTool].safeParse(rawInput);
  if (!parsed.success) return fail(`Invalid input: ${parsed.error.issues.map((i) => `${i.path.join(".")} ${i.message}`).join("; ")}`);
  const input = parsed.data as Record<string, unknown>;
  const tool = name as InternalTool;
  const out = run(s, agent, task, tool, input, ctx.now, perm.needsApproval);
  logEvent(s, task, "tool_call", `${agent.name} used ${tool}: ${out.ok ? "ok" : "refused"}: ${out.content.slice(0, 300)}`, agent.id, ctx.now);
  return out;
}

function run(s: StoredState, agent: Agent, task: Task, tool: InternalTool, input: Record<string, unknown>, now: string, needsApproval: boolean): ToolResult {
  if (needsApproval) {
    const ap = { id: newId("apr"), kind: tool === "delete_files" ? "delete_files" as const : "external_publish" as const, title: `${agent.name} requests: ${tool.replace("_", " ")}`, details: JSON.stringify(input).slice(0, 8000), requested_by: agent.id, task_id: task.id, payload: { tool, input }, status: "pending" as const, decision_note: null, created_at: now, decided_at: null, is_demo: false };
    s.approvals.push(ap);
    return { ok: true, content: `Approval request ${ap.id} opened for the CEO. The action has NOT been performed.` };
  }

  const deliverableType = DELIVERABLE_TOOLS[tool];
  if (deliverableType) return submitDeliverable(s, agent, task, deliverableType, String(input.title), String(input.content), now);

  switch (tool) {
    case "delegate_task": {
      if (s.tasks.filter((t) => t.parent_task_id === task.id).length >= LIMITS.maxSubtasks) return fail(`At most ${LIMITS.maxSubtasks} sub-tasks per task`);
      const assignee = agentByRole(s, String(input.role));
      if (!assignee) return fail(`No enabled ${input.role} employee`);
      const deps = (input.depends_on_task_ids as string[]).filter(Boolean);
      for (const d of deps) {
        const dt = s.tasks.find((t) => t.id === d);
        if (!dt || dt.parent_task_id !== task.id) return fail(`Dependency ${d} is not a sub-task of this task`);
      }
      const child: Task = {
        id: newId("task"), title: String(input.title), description: String(input.description), assigned_agent_id: assignee.id,
        delegated_via_manager: true, parent_task_id: task.id, priority: input.priority as Task["priority"], status: "pending", paused: false,
        dependencies: deps, deadline: task.deadline, created_at: now, started_at: null, completed_at: null, result: null,
        budget_usd: null, idempotency_key: `sub:${task.id}:${s.tasks.length}:${now}`, is_demo: false,
      };
      s.tasks.push(child);
      logEvent(s, child, "created", `Delegated by ${agent.name} (parent task ${task.id})`, agent.id, now);
      s.messages.push({ id: newId("msg"), from: agent.id, to: assignee.id, kind: "instruction", subject: child.title, body: child.description, task_id: child.id, created_at: now, read: false, is_demo: false });
      logEvent(s, task, "handoff", `Delegated "${child.title}" to ${assignee.name}`, agent.id, now);
      promoteReady(s, now);
      return { ok: true, content: JSON.stringify({ task_id: child.id, assigned_to: assignee.name, status: child.status }) };
    }
    case "send_message": {
      const to = input.to === "ceo" ? "ceo" : agentByRole(s, String(input.to))?.id;
      if (!to) return fail(`No enabled ${input.to} employee`);
      s.messages.push({ id: newId("msg"), from: agent.id, to, kind: input.kind as never, subject: String(input.subject), body: String(input.body), task_id: task.id, created_at: now, read: false, is_demo: false });
      return { ok: true, content: "Message delivered" };
    }
    case "read_task_board": {
      const root = task.parent_task_id ? s.tasks.find((t) => t.id === task.parent_task_id) ?? task : task;
      const rows = s.tasks.filter((t) => t.id === root.id || t.parent_task_id === root.id).map((t) => ({
        id: t.id, title: t.title, status: t.status, paused: t.paused, assignee: s.agents.find((a) => a.id === t.assigned_agent_id)?.role ?? null,
        depends_on: t.dependencies, result: t.result?.slice(0, 500) ?? null,
      }));
      return { ok: true, content: JSON.stringify(rows) };
    }
    case "request_ceo_approval": {
      const ap = { id: newId("apr"), kind: input.kind as never, title: String(input.title), details: String(input.details), requested_by: agent.id, task_id: task.id, payload: {}, status: "pending" as const, decision_note: null, created_at: now, decided_at: null, is_demo: false };
      s.approvals.push(ap);
      return { ok: true, content: `Approval request ${ap.id} opened. Wait for the CEO's decision.` };
    }
    case "review_deliverable": {
      const d = s.deliverables.find((x) => x.id === input.deliverable_id);
      if (!d) return fail("Unknown deliverable");
      if (d.task_id !== task.parent_task_id) return fail("This review task does not cover that deliverable");
      if (d.agent_id === agent.id) return fail("You cannot review your own work");
      if (d.status !== "under_review" && d.status !== "submitted") return fail(`Deliverable is already ${d.status}`);
      const work = s.tasks.find((t) => t.id === d.task_id);
      if (!work || work.status !== "under_review") return fail("The work task is not under review");
      d.review_notes = String(input.notes);
      if (input.decision === "approve") {
        d.status = "approved";
        work.status = transition(work.status, "approved");
        work.status = transition(work.status, "completed");
        work.completed_at = now;
        work.result = `Approved deliverable "${d.title}" (v${d.version}, ${d.id})`;
        logEvent(s, work, "review", `Quality Control approved "${d.title}": ${d.review_notes}`, agent.id, now);
        logEvent(s, work, "status_changed", "Completed after Quality Control approval", "system", now);
      } else {
        d.status = "revision_requested";
        work.status = transition(work.status, "rejected");
        const rounds = s.deliverables.filter((x) => x.task_id === work.id && x.status === "revision_requested").length;
        logEvent(s, work, "review", `Quality Control requested a revision: ${d.review_notes}`, agent.id, now);
        if (work.assigned_agent_id) s.messages.push({ id: newId("msg"), from: agent.id, to: work.assigned_agent_id, kind: "feedback", subject: `Revision needed: ${d.title}`, body: d.review_notes, task_id: work.id, created_at: now, read: false, is_demo: false });
        if (rounds >= LIMITS.maxRevisions) {
          work.status = transition(work.status, "cancelled");
          logEvent(s, work, "error", `Stopped after ${rounds} revision rounds. The Manager must re-plan this work.`, "system", now);
          const mgr = agentByRole(s, "manager");
          if (mgr) s.messages.push({ id: newId("msg"), from: agent.id, to: mgr.id, kind: "problem_report", subject: `Stuck: ${work.title}`, body: `Rejected ${rounds} times. Last notes: ${d.review_notes}`, task_id: work.id, created_at: now, read: false, is_demo: false });
        } else {
          work.status = transition(work.status, "queued");
          logEvent(s, work, "queued", "Queued for revision", "system", now);
        }
      }
      task.result = `${input.decision === "approve" ? "Approved" : "Revision requested"}: ${d.title}`;
      return { ok: true, content: `Review recorded (${input.decision})` };
    }
    case "save_memory": {
      // One note per key per employee (unique in the database): saving again replaces it.
      const importance = Math.min(1, Math.max(0, Number(input.importance) || 0));
      const existing = s.memory.find((m) => m.agent_id === agent.id && m.key === String(input.key));
      if (existing) Object.assign(existing, { content: String(input.content), importance, created_at: now, is_demo: false });
      else s.memory.push({ id: newId("mem"), agent_id: agent.id, key: String(input.key), content: String(input.content), importance, created_at: now, is_demo: false });
      return { ok: true, content: existing ? "Updated" : "Saved" };
    }
    default:
      return fail(`Tool "${tool}" is not implemented`);
  }
}

/**
 * A deliverable is never self-approved: the work task moves to under_review and a review task
 * is queued for Quality Control.
 */
export function submitDeliverable(s: StoredState, agent: Agent, task: Task, type: Deliverable["type"], title: string, content: string, now: string): ToolResult {
  if (s.deliverables.some((d) => d.task_id === task.id && (d.status === "submitted" || d.status === "under_review"))) return fail("A deliverable for this task is already waiting for review");
  const version = s.deliverables.filter((d) => d.task_id === task.id).length + 1;
  const d: Deliverable = { id: newId("dlv"), task_id: task.id, agent_id: agent.id, type, title, content, version, status: "under_review", review_notes: null, created_at: now, is_demo: false };
  s.deliverables.push(d);
  task.status = transition(task.status, "under_review");
  logEvent(s, task, "deliverable_submitted", `${agent.name} submitted "${title}" (v${version}) for Quality Control`, agent.id, now);
  const qc = agentByRole(s, "quality_control");
  if (!qc) {
    logEvent(s, task, "error", "No enabled Quality Control employee to review this deliverable", "system", now);
    return { ok: true, content: `Submitted ${d.id}, but no Quality Control employee is enabled to review it` };
  }
  const review: Task = {
    id: newId("task"), title: `Review: ${title}`.slice(0, 160),
    description: `Review deliverable ${d.id} (${type}, v${version}) for task "${task.title}".\n\nTask brief:\n${task.description}`.slice(0, 8000),
    assigned_agent_id: qc.id, delegated_via_manager: false, parent_task_id: task.id, priority: task.priority, status: "queued", paused: false,
    dependencies: [], deadline: task.deadline, created_at: now, started_at: null, completed_at: null, result: null, budget_usd: null,
    idempotency_key: `review:${d.id}`, is_demo: false,
  };
  s.tasks.push(review);
  logEvent(s, review, "queued", `Review of ${d.id} queued for ${qc.name}`, "system", now);
  return { ok: true, content: `Submitted ${d.id} (v${version}). Quality Control will review it. Stop working on this task now.` };
}
