/** Zod schemas for every API input. Unknown keys are rejected (strict). */
import { z } from "zod";
import { ID, TaskPriority, CompanySettings } from "@/lib/database/schema";

const hex = z.string().regex(/^#[0-9a-fA-F]{6}$/);

export const CreateTaskInput = z
  .object({
    title: z.string().trim().min(1).max(160),
    description: z.string().max(8000).default(""),
    assigned_agent_id: ID.nullable().optional(),
    delegate_via_manager: z.boolean().default(false),
    priority: TaskPriority.default("normal"),
    dependencies: z.array(ID).max(50).default([]),
    deadline: z.string().datetime({ offset: true }).nullable().optional(),
    budget_usd: z.number().nonnegative().max(1000).nullable().optional(),
    idempotency_key: z.string().min(8).max(120),
  })
  .strict();

export const TaskActionInput = z
  .object({
    action: z.enum(["pause", "resume", "cancel", "approve", "reject", "retry", "assign"]),
    note: z.string().max(2000).optional(),
    agent_id: ID.optional(),
  })
  .strict()
  .refine((v) => v.action !== "assign" || !!v.agent_id, { message: "agent_id is required to assign" });

export const InstructionInput = z
  .object({
    agent_id: ID,
    subject: z.string().max(160).optional(),
    body: z.string().trim().min(1).max(8000),
    task_id: ID.nullable().optional(),
  })
  .strict();

export const ApprovalDecisionInput = z
  .object({
    decision: z.enum(["approved", "rejected", "revision_requested"]),
    note: z.string().max(2000).optional(),
  })
  .strict();

export const SettingsPatch = CompanySettings.pick({
  company_name: true,
  daily_limit_usd: true,
  monthly_limit_usd: true,
  per_task_limit_usd: true,
  alert_threshold: true,
  spending_suspended: true,
  graphics_quality: true,
})
  .partial()
  .extend({ confirm_password: z.string().min(1).max(200).optional() })
  .strict();

export const OfficePatch = z
  .object({
    workstations: z.record(ID, z.object({ x: z.number().min(-40).max(40), z: z.number().min(-40).max(60), rot: z.number().min(-7).max(7) })),
  })
  .strict();

export const AgentPatch = z
  .object({
    name: z.string().trim().min(1).max(60),
    personality: z.string().max(500),
    model_tier: z.enum(["fast", "balanced", "deep"]),
    enabled: z.boolean(),
    department_id: ID,
    tools: z.array(z.string().max(60)).max(40),
  })
  .partial()
  .strict();

export const CreateAgentInput = z
  .object({
    name: z.string().trim().min(1).max(60),
    title: z.string().trim().min(1).max(80),
    department_id: ID,
    personality: z.string().max(500).default(""),
    responsibilities: z.array(z.string().trim().min(1).max(200)).max(30).default([]),
    color: hex.default("#60a5fa"),
  })
  .strict();

export const CreateDepartmentInput = z
  .object({
    name: z.string().trim().min(1).max(60),
    description: z.string().max(300).default(""),
    color: hex.default("#60a5fa"),
  })
  .strict();

export const MarkReadInput = z
  .object({ ids: z.array(ID).max(1000).optional(), all: z.literal(true).optional(), unread: z.literal(true).optional() })
  .strict()
  .refine((v) => !!v.all !== !!v.ids, { message: "Pass either ids or all" });

export const NotificationPrefsPatch = z.partialRecord(z.enum(["task_completed", "approval_required", "employee_error", "manager_attention", "spending", "delivery_test", "morning_brief"]), z.boolean());

export const PushSubscribeInput = z
  .object({
    subscription: z.object({
      endpoint: z.string().url().max(1000),
      expirationTime: z.number().nullable().optional(),
      keys: z.object({ p256dh: z.string().min(16).max(200), auth: z.string().min(8).max(100) }),
    }),
    device_label: z.string().trim().min(1).max(80),
  })
  .strict();

export const PushUnsubscribeInput = z.object({ endpoint: z.string().url().max(1000) }).strict();

/* ---------- Authentication ---------- */
const Secret = z.string().min(1).max(200);
export const LoginInput = z.object({ password: Secret, remember: z.boolean().optional() }).strict();
export const ChangePasswordInput = z.object({ current_password: Secret.optional(), new_password: Secret, remember: z.boolean().optional() }).strict();
export const RecoverInput = z.object({ code: z.string().min(10).max(40), new_password: Secret }).strict();
export const LogoutInput = z.object({ all: z.boolean().optional() }).strict();
export const ConfirmPasswordInput = z.object({ password: Secret }).strict();

/* ---------- Content studio ---------- */
import { VideoStatus, Platform, Thumbnail } from "@/lib/database/schema";
const Day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);
const HttpsUrl = z.string().trim().url().max(500).regex(/^https:\/\//, "Use an https:// link");

/** Idea inbox: one quick note from the phone becomes a Manager task and an "idea" video. */
export const IdeaInput = z
  .object({
    text: z.string().trim().min(2).max(2000),
    idempotency_key: z.string().min(8).max(120),
  })
  .strict();

export const VideoInput = z
  .object({
    number: z.number().int().positive().max(100000).nullable().optional(),
    title: z.string().trim().min(1).max(160),
    status: VideoStatus.default("idea"),
    platform: Platform.default("both"),
    scheduled_for: Day.nullable().optional(),
    url: HttpsUrl.nullable().optional(),
    thumbnail: Thumbnail.nullable().optional(),
    notes: z.string().max(4000).default(""),
  })
  .strict();

export const VideoPatch = z
  .object({
    number: z.number().int().positive().max(100000).nullable(),
    title: z.string().trim().min(1).max(160),
    status: VideoStatus,
    platform: Platform,
    scheduled_for: Day.nullable(),
    url: HttpsUrl.nullable(),
    thumbnail: Thumbnail.nullable(),
    notes: z.string().max(4000),
  })
  .partial()
  .strict();

export const ChannelStatInput = z
  .object({
    platform: z.enum(["tiktok", "youtube"]),
    followers: z.number().int().nonnegative().max(10_000_000_000),
    views: z.number().int().nonnegative().max(1_000_000_000_000),
    recorded_on: Day,
  })
  .strict();

export const BriefSettingsInput = z
  .object({
    brief_time: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/).nullable(),
    timezone: z
      .string()
      .min(1)
      .max(64)
      .refine((tz) => {
        try {
          new Intl.DateTimeFormat("en", { timeZone: tz });
          return true;
        } catch {
          return false;
        }
      }, "Unknown time zone"),
  })
  .partial()
  .strict();
