/**
 * CEO commands. These are the only code paths that change company state from the UI.
 * Each command validates input (Zod, in backend/validation), enforces the state machine and
 * permission policy, and records an audit event. Commands never fabricate agent work:
 * creating a task queues it; only a worker (Phase 2) moves it to in_progress and beyond.
 */
import type { StoredState } from "@/lib/database/seed";
import type { Agent, Approval, Task, TaskEvent, AgentMessage, Department } from "@/lib/database/schema";
import { canCancel, canPause, transition, dependenciesMet, isTerminal } from "@/backend/execution/task-state";
import { diffTools, ROLE_TOOL_CEILING } from "@/backend/permissions/policy";
import { newId } from "@/lib/utilities/id";
import type { z } from "zod";
import type { CreateTaskInput, TaskActionInput, InstructionInput, ApprovalDecisionInput, SettingsPatch, OfficePatch, AgentPatch, CreateAgentInput, CreateDepartmentInput } from "@/backend/validation/inputs";

export class CommandError extends Error {
  constructor(message: string, public status = 400) {
    super(message);
  }
}

const now = () => new Date().toISOString();

function event(s: StoredState, task: Task, type: TaskEvent["type"], message: string, actor = "ceo") {
  s.task_events.push({ id: newId("evt"), task_id: task.id, agent_id: task.assigned_agent_id, type, message, actor, created_at: now(), is_demo: false });
}

function agentOrThrow(s: StoredState, id: string): Agent {
  const a = s.agents.find((x) => x.id === id);
  if (!a) throw new CommandError(`Unknown employee ${id}`, 404);
  return a;
}

function taskOrThrow(s: StoredState, id: string): Task {
  const t = s.tasks.find((x) => x.id === id);
  if (!t) throw new CommandError(`Unknown task ${id}`, 404);
  return t;
}

/* ---------------- Tasks ---------------- */

export function createTask(s: StoredState, input: z.infer<typeof CreateTaskInput>): { task: Task; duplicate: boolean } {
  // Duplicate prevention: the same idempotency key always returns the original task.
  const existing = s.tasks.find((t) => t.idempotency_key === input.idempotency_key);
  if (existing) return { task: existing, duplicate: true };

  let assignee = input.assigned_agent_id;
  if (input.delegate_via_manager) {
    const mgr = s.agents.find((a) => a.role === "manager" && a.enabled);
    if (!mgr) throw new CommandError("No enabled Manager to delegate through");
    assignee = mgr.id;
  }
  if (assignee) {
    const a = agentOrThrow(s, assignee);
    if (!a.enabled) throw new CommandError(`${a.name} is disabled`);
  }
  for (const d of input.dependencies) taskOrThrow(s, d);

  const t: Task = {
    id: newId("task"),
    title: input.title,
    description: input.description,
    assigned_agent_id: assignee ?? null,
    delegated_via_manager: input.delegate_via_manager,
    parent_task_id: null,
    priority: input.priority,
    status: "pending",
    paused: false,
    dependencies: input.dependencies,
    deadline: input.deadline ?? null,
    created_at: now(),
    started_at: null,
    completed_at: null,
    result: null,
    budget_usd: input.budget_usd ?? null,
    idempotency_key: input.idempotency_key,
    is_demo: false,
  };
  s.tasks.push(t);
  event(s, t, "created", `Task created by CEO${t.delegated_via_manager ? " for delegation via the Manager" : ""}`);

  // Queue when it has an assignee and its dependencies are met; otherwise it stays pending.
  const statusOf = (id: string) => s.tasks.find((x) => x.id === id)?.status;
  if (t.assigned_agent_id && dependenciesMet(t.dependencies, statusOf)) {
    t.status = transition(t.status, "queued");
    event(s, t, "queued", "Queued for execution. It starts when a background worker is online.", "system");
  }
  if (t.assigned_agent_id) {
    s.messages.push({ id: newId("msg"), from: "ceo", to: t.assigned_agent_id, kind: "instruction", subject: t.title, body: t.description || t.title, task_id: t.id, created_at: now(), read: false, is_demo: false });
  }
  return { task: t, duplicate: false };
}

export function taskAction(s: StoredState, id: string, input: z.infer<typeof TaskActionInput>): Task {
  const t = taskOrThrow(s, id);
  switch (input.action) {
    case "pause":
      if (t.paused) throw new CommandError("Task is already paused");
      if (!canPause(t.status)) throw new CommandError(`A ${t.status} task cannot be paused`);
      t.paused = true;
      event(s, t, "paused", "Paused by CEO. Workers skip paused tasks and stop at the next safe checkpoint.");
      break;
    case "resume":
      if (!t.paused) throw new CommandError("Task is not paused");
      t.paused = false;
      event(s, t, "resumed", "Resumed by CEO");
      break;
    case "cancel":
      if (!canCancel(t.status)) throw new CommandError(`A ${t.status} task cannot be cancelled`);
      t.status = transition(t.status, "cancelled");
      t.paused = false;
      t.completed_at = now();
      event(s, t, "cancelled", input.note ? `Cancelled by CEO: ${input.note}` : "Cancelled by CEO");
      for (const a of s.agents) if (a.current_task_id === t.id) releaseAgent(s, a);
      break;
    case "approve":
    case "reject": {
      if (t.status !== "under_review") throw new CommandError("Only tasks under review can be approved or rejected");
      t.status = transition(t.status, input.action === "approve" ? "approved" : "rejected");
      event(s, t, "review", `${input.action === "approve" ? "Approved" : "Rejected"} by CEO${input.note ? `: ${input.note}` : ""}`);
      break;
    }
    case "retry":
      if (t.status !== "failed") throw new CommandError("Only failed tasks can be retried");
      t.status = transition(t.status, "queued");
      t.completed_at = null;
      event(s, t, "queued", "Re-queued by CEO for retry");
      break;
    case "assign": {
      if (isTerminal(t.status)) throw new CommandError("Finished tasks cannot be reassigned");
      if (t.status === "in_progress") throw new CommandError("Pause and cancel a running task before reassigning it");
      const a = agentOrThrow(s, input.agent_id!);
      t.assigned_agent_id = a.id;
      event(s, t, "handoff", `Assigned to ${a.name} by CEO`);
      const statusOf = (x: string) => s.tasks.find((y) => y.id === x)?.status;
      if (t.status === "pending" && dependenciesMet(t.dependencies, statusOf)) {
        t.status = transition(t.status, "queued");
        event(s, t, "queued", "Queued for execution. It starts when a background worker is online.", "system");
      }
      break;
    }
  }
  return t;
}

function releaseAgent(s: StoredState, a: Agent) {
  a.current_task_id = null;
  a.status = "idle";
  a.updated_at = now();
  s.agent_status_source[a.id] = "system";
}

/* ---------------- Communication ---------------- */

export function sendInstruction(s: StoredState, input: z.infer<typeof InstructionInput>): AgentMessage {
  const a = agentOrThrow(s, input.agent_id);
  if (input.task_id) taskOrThrow(s, input.task_id);
  const m: AgentMessage = { id: newId("msg"), from: "ceo", to: a.id, kind: "instruction", subject: input.subject || "Instruction from the CEO", body: input.body, task_id: input.task_id ?? null, created_at: now(), read: false, is_demo: false };
  s.messages.push(m);
  if (input.task_id) {
    const t = taskOrThrow(s, input.task_id);
    event(s, t, "log", `CEO instruction to ${a.name}: ${input.body.slice(0, 200)}`);
  }
  return m;
}

/* ---------------- Approvals ---------------- */

export function decideApproval(s: StoredState, id: string, input: z.infer<typeof ApprovalDecisionInput>): Approval {
  const ap = s.approvals.find((x) => x.id === id);
  if (!ap) throw new CommandError("Unknown approval", 404);
  if (ap.status !== "pending") throw new CommandError(`This request was already ${ap.status.replace("_", " ")}`);
  ap.status = input.decision;
  ap.decision_note = input.note ?? null;
  ap.decided_at = now();

  // Execute the approved action where it is internal and implemented.
  if (input.decision === "approved" && ap.kind === "permission_change") {
    const agentId = String(ap.payload.agent_id ?? "");
    const tools = ap.payload.tools;
    const a = agentOrThrow(s, agentId);
    if (!Array.isArray(tools)) throw new CommandError("Malformed permission request");
    a.tools = (tools as string[]).filter((t) => ROLE_TOOL_CEILING[a.role].includes(t));
    a.updated_at = now();
  }
  return ap;
}

/* ---------------- Employees, departments, office, settings ---------------- */

export function updateAgent(s: StoredState, id: string, patch: z.infer<typeof AgentPatch>): { agent: Agent; approval: Approval | null } {
  const a = agentOrThrow(s, id);
  if (patch.name !== undefined) a.name = patch.name;
  if (patch.personality !== undefined) a.personality = patch.personality;
  if (patch.model_tier !== undefined) a.model_tier = patch.model_tier;
  if (patch.enabled !== undefined) a.enabled = patch.enabled;
  if (patch.department_id !== undefined) {
    if (!s.departments.some((d) => d.id === patch.department_id)) throw new CommandError("Unknown department");
    a.department_id = patch.department_id;
  }
  let approval: Approval | null = null;
  if (patch.tools !== undefined) {
    const outside = patch.tools.filter((t) => !ROLE_TOOL_CEILING[a.role].includes(t));
    if (outside.length) throw new CommandError(`Not allowed for this role: ${outside.join(", ")}`);
    const d = diffTools(a.tools, patch.tools);
    if (d.widens) {
      // Widening permissions is sensitive: route it through the Approval Center.
      approval = {
        id: newId("apr"),
        kind: "permission_change",
        title: `Grant ${d.added.join(", ")} to ${a.name}`,
        details: `Requested tool list for ${a.name}: ${patch.tools.join(", ")}.${d.removed.length ? ` Removes: ${d.removed.join(", ")}.` : ""}`,
        requested_by: "ceo",
        task_id: null,
        payload: { agent_id: a.id, tools: patch.tools },
        status: "pending",
        decision_note: null,
        created_at: now(),
        decided_at: null,
        is_demo: false,
      };
      s.approvals.push(approval);
    } else {
      a.tools = patch.tools;
    }
  }
  a.updated_at = now();
  return { agent: a, approval };
}

export function createAgent(s: StoredState, input: z.infer<typeof CreateAgentInput>): Agent {
  if (!s.departments.some((d) => d.id === input.department_id)) throw new CommandError("Unknown department");
  const t = now();
  const a: Agent = {
    id: newId("agent"),
    name: input.name,
    role: "custom",
    title: input.title,
    department_id: input.department_id,
    personality: input.personality,
    responsibilities: input.responsibilities,
    tools: ROLE_TOOL_CEILING.custom,
    status: "idle",
    current_task_id: null,
    color: input.color,
    model_tier: "balanced",
    enabled: true,
    is_demo: false,
    created_at: t,
    updated_at: t,
  };
  s.agents.push(a);
  s.agent_status_source[a.id] = "system";
  const dep = s.departments.find((d) => d.id === a.department_id)!;
  const n = s.agents.filter((x) => x.department_id === dep.id).length;
  s.office.workstations[a.id] = { x: dep.zone.x - dep.zone.w / 2 + 2 + ((n * 3) % (dep.zone.w - 2)), z: dep.zone.z + 2.5, rot: 0 };
  return a;
}

export function createDepartment(s: StoredState, input: z.infer<typeof CreateDepartmentInput>): Department {
  const id = input.name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40) || newId("dept");
  if (s.departments.some((d) => d.id === id)) throw new CommandError("A department with that name exists");
  // Place new departments in a row behind the existing floor.
  const maxZ = Math.max(...s.departments.map((d) => d.zone.z + d.zone.d / 2));
  const d: Department = { id, name: input.name, description: input.description, color: input.color, zone: { x: 0, z: maxZ + 5, w: 14, d: 7 }, is_demo: false, created_at: now() };
  s.departments.push(d);
  return d;
}

export function updateOffice(s: StoredState, patch: z.infer<typeof OfficePatch>) {
  for (const [id, pos] of Object.entries(patch.workstations)) {
    agentOrThrow(s, id);
    s.office.workstations[id] = pos;
  }
  s.office.updated_at = now();
  return s.office;
}

export function updateSettings(s: StoredState, patch: z.infer<typeof SettingsPatch>) {
  Object.assign(s.settings, patch, { updated_at: now() });
  return s.settings;
}

/** Remove every record marked is_demo and reset demo-driven statuses. */
export function clearDemoData(s: StoredState) {
  s.tasks = s.tasks.filter((x) => !x.is_demo);
  s.task_events = s.task_events.filter((x) => !x.is_demo);
  s.messages = s.messages.filter((x) => !x.is_demo);
  s.deliverables = s.deliverables.filter((x) => !x.is_demo);
  s.approvals = s.approvals.filter((x) => !x.is_demo);
  s.memory = s.memory.filter((x) => !x.is_demo);
  s.usage = s.usage.filter((x) => !x.is_demo);
  s.videos = s.videos.filter((x) => !x.is_demo);
  for (const a of s.agents) if (s.agent_status_source[a.id] === "demo") releaseAgent(s, a);
}
