/**
 * Domain model for LANZO AI HQ.
 *
 * These Zod schemas are the single source of truth for record shapes. They mirror the
 * Postgres tables in supabase/migrations and are used by the API routes (input validation),
 * the local store, and (Phase 2) the background workers.
 *
 * Every record carries `is_demo`. Demo records are seeded sample data and are always
 * labelled as such in the UI. Records created through the app have `is_demo: false`.
 */
import { z } from "zod";

export const ID = z.string().min(1).max(64);
const ISO = z.string().datetime({ offset: true });

/* ---------- Agents ---------- */

export const AGENT_STATUSES = [
  "idle",
  "thinking",
  "working",
  "communicating",
  "waiting",
  "reviewing",
  "completed",
  "error",
] as const;
export const AgentStatus = z.enum(AGENT_STATUSES);
export type AgentStatus = z.infer<typeof AgentStatus>;

export const AgentRole = z.enum([
  "manager",
  "researcher",
  "scriptwriter",
  "producer",
  "quality_control",
  "publishing",
  "analyst",
  "custom",
]);
export type AgentRole = z.infer<typeof AgentRole>;

export const Vec2 = z.object({ x: z.number().finite(), z: z.number().finite() });
export type Vec2 = z.infer<typeof Vec2>;

export const Agent = z.object({
  id: ID,
  name: z.string().min(1).max(60),
  role: AgentRole,
  title: z.string().min(1).max(80),
  department_id: ID,
  personality: z.string().max(500),
  responsibilities: z.array(z.string().max(200)).max(30),
  tools: z.array(z.string().max(60)).max(40),
  status: AgentStatus,
  current_task_id: ID.nullable(),
  /** Colour used for the character's accent lights (hex). */
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/),
  /** Model tier preference; the orchestrator picks a model per task complexity. */
  model_tier: z.enum(["fast", "balanced", "deep"]),
  enabled: z.boolean(),
  is_demo: z.boolean(),
  created_at: ISO,
  updated_at: ISO,
});
export type Agent = z.infer<typeof Agent>;

/* ---------- Departments ---------- */

export const Department = z.object({
  id: ID,
  name: z.string().min(1).max(60),
  description: z.string().max(300),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/),
  /** Centre of the department zone on the office floor (metres). */
  zone: z.object({ x: z.number(), z: z.number(), w: z.number().positive(), d: z.number().positive() }),
  is_demo: z.boolean(),
  created_at: ISO,
});
export type Department = z.infer<typeof Department>;

/* ---------- Tasks ---------- */

export const TASK_STATUSES = [
  "pending",
  "queued",
  "in_progress",
  "waiting",
  "under_review",
  "approved",
  "rejected",
  "completed",
  "failed",
  "cancelled",
] as const;
export const TaskStatus = z.enum(TASK_STATUSES);
export type TaskStatus = z.infer<typeof TaskStatus>;

export const TaskPriority = z.enum(["low", "normal", "high", "urgent"]);
export type TaskPriority = z.infer<typeof TaskPriority>;

export const Task = z.object({
  id: ID,
  title: z.string().min(1).max(160),
  description: z.string().max(8000),
  assigned_agent_id: ID.nullable(),
  /** True when the CEO asked the Manager to delegate rather than assigning directly. */
  delegated_via_manager: z.boolean(),
  parent_task_id: ID.nullable(),
  priority: TaskPriority,
  status: TaskStatus,
  /** Status to restore on resume (set while paused). */
  paused: z.boolean(),
  dependencies: z.array(ID).max(50),
  deadline: ISO.nullable(),
  created_at: ISO,
  started_at: ISO.nullable(),
  completed_at: ISO.nullable(),
  result: z.string().max(50000).nullable(),
  /** Per-task spending cap in USD (null = company default). */
  budget_usd: z.number().nonnegative().nullable(),
  /** Idempotency key: the queue refuses a second job with the same key. */
  idempotency_key: z.string().max(120),
  is_demo: z.boolean(),
});
export type Task = z.infer<typeof Task>;

export const TaskEventType = z.enum([
  "created",
  "queued",
  "status_changed",
  "paused",
  "resumed",
  "cancelled",
  "log",
  "tool_call",
  "handoff",
  "deliverable_submitted",
  "review",
  "error",
]);

export const TaskEvent = z.object({
  id: ID,
  task_id: ID,
  agent_id: ID.nullable(),
  type: TaskEventType,
  message: z.string().max(4000),
  /** "ceo" | "system" | agent id */
  actor: z.string().max(64),
  created_at: ISO,
  is_demo: z.boolean(),
});
export type TaskEvent = z.infer<typeof TaskEvent>;

/* ---------- Communication ---------- */

export const MessageKind = z.enum([
  "instruction",
  "handoff",
  "deliverable",
  "clarification_request",
  "problem_report",
  "assistance_request",
  "feedback",
  "status_update",
]);

export const AgentMessage = z.object({
  id: ID,
  /** "ceo" or an agent id */
  from: z.string().max(64),
  /** "ceo" or an agent id */
  to: z.string().max(64),
  kind: MessageKind,
  subject: z.string().max(160),
  body: z.string().max(8000),
  task_id: ID.nullable(),
  created_at: ISO,
  read: z.boolean(),
  is_demo: z.boolean(),
});
export type AgentMessage = z.infer<typeof AgentMessage>;

/* ---------- Deliverables ---------- */

export const DeliverableType = z.enum(["research_report", "script", "production_plan", "qc_report", "caption_pack", "analytics_report", "other"]);
export const DeliverableStatus = z.enum(["draft", "submitted", "under_review", "approved", "rejected", "revision_requested"]);

export const Deliverable = z.object({
  id: ID,
  task_id: ID,
  agent_id: ID,
  type: DeliverableType,
  title: z.string().max(160),
  content: z.string().max(100000),
  version: z.number().int().positive(),
  status: DeliverableStatus,
  review_notes: z.string().max(4000).nullable(),
  created_at: ISO,
  is_demo: z.boolean(),
});
export type Deliverable = z.infer<typeof Deliverable>;

/* ---------- Approvals ---------- */

export const ApprovalKind = z.enum(["external_publish", "external_spend", "delete_files", "permission_change", "deliverable_signoff", "other"]);
export const ApprovalStatus = z.enum(["pending", "approved", "rejected", "revision_requested"]);

export const Approval = z.object({
  id: ID,
  kind: ApprovalKind,
  title: z.string().max(160),
  details: z.string().max(8000),
  requested_by: z.string().max(64),
  task_id: ID.nullable(),
  /** Machine-readable payload of the action that runs on approval (e.g. a permission diff). */
  payload: z.record(z.string(), z.unknown()),
  status: ApprovalStatus,
  decision_note: z.string().max(2000).nullable(),
  created_at: ISO,
  decided_at: ISO.nullable(),
  is_demo: z.boolean(),
});
export type Approval = z.infer<typeof Approval>;

/* ---------- Memory, usage, office, settings ---------- */

export const AgentMemory = z.object({
  id: ID,
  agent_id: ID,
  key: z.string().max(120),
  content: z.string().max(8000),
  importance: z.number().min(0).max(1),
  created_at: ISO,
  is_demo: z.boolean(),
});
export type AgentMemory = z.infer<typeof AgentMemory>;

export const UsageLog = z.object({
  id: ID,
  agent_id: ID,
  task_id: ID.nullable(),
  model: z.string().max(80),
  input_tokens: z.number().int().nonnegative(),
  output_tokens: z.number().int().nonnegative(),
  cache_read_tokens: z.number().int().nonnegative(),
  /** Cost computed from tokens × published price list. Always an estimate until reconciled. */
  cost_usd: z.number().nonnegative(),
  /** True once reconciled against the provider's usage/cost report. */
  verified: z.boolean(),
  created_at: ISO,
  is_demo: z.boolean(),
});
export type UsageLog = z.infer<typeof UsageLog>;

export const OfficeState = z.object({
  /** Workstation positions keyed by agent id (metres on the floor plane). */
  workstations: z.record(z.string(), z.object({ x: z.number(), z: z.number(), rot: z.number() })),
  updated_at: ISO,
});
export type OfficeState = z.infer<typeof OfficeState>;

export const CompanySettings = z.object({
  company_name: z.string().min(1).max(80),
  daily_limit_usd: z.number().nonnegative().max(100000),
  monthly_limit_usd: z.number().nonnegative().max(1000000),
  per_task_limit_usd: z.number().nonnegative().max(10000),
  /** Alert when spend crosses this fraction of a limit. */
  alert_threshold: z.number().min(0.1).max(1),
  /** When true, workers refuse to start new API calls (manual or automatic suspension). */
  spending_suspended: z.boolean(),
  require_approval_for_publish: z.literal(true),
  graphics_quality: z.enum(["low", "medium", "high"]),
  updated_at: ISO,
});
export type CompanySettings = z.infer<typeof CompanySettings>;

/** Full snapshot the UI renders from. */
export const HQSnapshot = z.object({
  mode: z.enum(["demo", "supabase"]),
  departments: z.array(Department),
  agents: z.array(Agent),
  tasks: z.array(Task),
  task_events: z.array(TaskEvent),
  messages: z.array(AgentMessage),
  deliverables: z.array(Deliverable),
  approvals: z.array(Approval),
  memory: z.array(AgentMemory),
  usage: z.array(UsageLog),
  office: OfficeState,
  settings: CompanySettings,
  /** Whether a background worker has reported a heartbeat recently. */
  worker_online: z.boolean(),
  worker_last_seen: ISO.nullable(),
  /** Where each employee's current status came from: seeded demo data, a real worker, or the system. */
  agent_status_source: z.record(z.string(), z.enum(["demo", "worker", "system"])),
});
export type HQSnapshot = z.infer<typeof HQSnapshot>;
