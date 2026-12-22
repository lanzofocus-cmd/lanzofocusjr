/**
 * Postgres-backed company store (Supabase in staging/production). Same contract as the local
 * JSON store (`HQStore`), so every command, the notification engine and the worker engine run
 * unchanged:
 *
 *   mutate(fn): one transaction → company-wide advisory lock (every writer on every server is
 *   serialised, like the local store's in-process lock) → load state → fn(draft) → write only the
 *   rows that changed → commit. If fn throws, nothing is written.
 *
 * The browser never talks to these tables directly; it calls the HQ API, which checks the CEO
 * session. RLS (supabase/migrations) protects the tables from the public Data API.
 * SERVER ONLY.
 */
import type pg from "pg";
import { buildSeed, normalizeState, type StoredState } from "./seed";
import { inTransaction } from "./pg";

type Row = Record<string, unknown>;
type Spec = {
  table: string;
  /** Field of StoredState holding the rows. */
  field: keyof StoredState;
  /** Columns written, in app field order. Column name = app field unless mapped in toDb/fromDb. */
  cols: string[];
  fromDb?: (r: Row) => Row;
  toDb?: (o: Row) => Row;
  order?: string;
};

const SPECS: Spec[] = [
  {
    table: "departments",
    field: "departments",
    cols: ["id", "name", "description", "color", "zone", "is_demo", "created_at"],
    order: "created_at, array_position(array['command','research','creative','production','quality'], id), id",
  },
  {
    table: "agents",
    field: "agents",
    cols: ["id", "name", "role", "title", "department_id", "personality", "responsibilities", "tools", "status", "status_source", "current_task_id", "color", "model_tier", "enabled", "is_demo", "created_at", "updated_at"],
    order: "created_at, array_position(array['manager','researcher','scriptwriter','producer','quality_control','publishing','analyst']::agent_role[], role), id",
  },
  {
    table: "tasks",
    field: "tasks",
    cols: ["id", "title", "description", "assigned_agent_id", "delegated_via_manager", "parent_task_id", "priority", "status", "paused", "dependencies", "deadline", "created_at", "started_at", "completed_at", "result", "budget_usd", "idempotency_key", "is_demo"],
  },
  { table: "task_events", field: "task_events", cols: ["id", "task_id", "agent_id", "type", "message", "actor", "created_at", "is_demo"] },
  { table: "agent_messages", field: "messages", cols: ["id", "from", "to", "kind", "subject", "body", "task_id", "created_at", "read", "is_demo"] },
  { table: "deliverables", field: "deliverables", cols: ["id", "task_id", "agent_id", "type", "title", "content", "version", "status", "review_notes", "created_at", "is_demo"] },
  { table: "approvals", field: "approvals", cols: ["id", "kind", "title", "details", "requested_by", "task_id", "payload", "status", "decision_note", "created_at", "decided_at", "is_demo"] },
  { table: "agent_memory", field: "memory", cols: ["id", "agent_id", "key", "content", "importance", "created_at", "is_demo"] },
  { table: "usage_logs", field: "usage", cols: ["id", "agent_id", "task_id", "model", "input_tokens", "output_tokens", "cache_read_tokens", "cost_usd", "verified", "created_at", "is_demo"] },
  {
    table: "notifications",
    field: "notifications",
    cols: ["id", "category", "title", "body", "url", "dedupe_key", "task_id", "approval_id", "agent_id", "created_at", "read_at", "push_attempted", "push_delivered", "push_skipped_reason"],
    fromDb: ({ push_attempted, push_delivered, push_skipped_reason, ...r }) => ({ ...r, push: { attempted: push_attempted, delivered: push_delivered, skipped_reason: push_skipped_reason } }),
    toDb: ({ push, ...o }) => {
      const p = push as { attempted: number; delivered: number; skipped_reason: string | null };
      return { ...o, push_attempted: p.attempted, push_delivered: p.delivered, push_skipped_reason: p.skipped_reason };
    },
  },
  {
    table: "push_subscriptions",
    field: "push_subscriptions",
    cols: ["id", "endpoint", "p256dh", "auth", "device_label", "created_at", "last_success_at", "failure_count"],
    order: "created_at, id",
    fromDb: ({ p256dh, auth, ...r }) => ({ ...r, keys: { p256dh, auth } }),
    toDb: ({ keys, ...o }) => ({ ...o, ...(keys as Row) }),
  },
  { table: "budget_reservations", field: "budget_reservations", cols: ["id", "task_id", "agent_id", "amount_usd", "status", "created_at", "expires_at", "settled_cost_usd"] },
  {
    table: "agent_runs",
    field: "agent_runs",
    cols: ["id", "agent_id", "task_id", "worker_id", "model", "status", "started_at", "finished_at", "reserved_usd", "cost_usd", "input_tokens", "output_tokens", "tool_calls", "summary", "error"],
    order: "started_at, id",
  },
  { table: "videos", field: "videos", cols: ["id", "number", "title", "status", "platform", "scheduled_for", "posted_at", "url", "thumbnail", "notes", "task_id", "created_at", "updated_at", "is_demo"] },
  { table: "channel_stats", field: "channel_stats", cols: ["id", "platform", "followers", "views", "recorded_on", "created_at", "is_demo"], order: "recorded_on, created_at, id" },
];
const SETTINGS_COLS = ["company_name", "daily_limit_usd", "monthly_limit_usd", "per_task_limit_usd", "alert_threshold", "spending_suspended", "require_approval_for_publish", "graphics_quality", "notification_prefs", "brief_time", "timezone", "brief_last_sent", "updated_at"];
const HEARTBEAT_ID = "hq-worker";
const LOCK_KEY = 4_812_771; // pg_advisory_xact_lock key for the company store

const q = (name: string) => `"${name.replace(/"/g, '""')}"`;

/** Agents carry their status source as a column; the app keeps it in a map. */
function agentRows(s: StoredState): Row[] {
  return s.agents.map((a) => ({ ...a, status_source: s.agent_status_source[a.id] ?? "system" }));
}
function rowsOf(spec: Spec, s: StoredState): Row[] {
  const rows = spec.table === "agents" ? agentRows(s) : (s[spec.field] as unknown as Row[]);
  return spec.toDb ? rows.map(spec.toDb) : rows;
}

export async function loadState(c: pg.ClientBase): Promise<StoredState | null> {
  const settings = (await c.query(`select ${SETTINGS_COLS.map(q).join(", ")} from public.company_settings where id = 1`)).rows[0];
  const depCount = (await c.query("select count(*)::int as n from public.departments")).rows[0].n as number;
  if (!depCount) return null; // empty company: caller seeds it
  const office = (await c.query("select workstations, updated_at from public.office_state where id = 1")).rows[0] ?? { workstations: {}, updated_at: new Date().toISOString() };
  const hb = (await c.query("select max(last_seen) as last from public.worker_heartbeats")).rows[0];
  const s: Partial<StoredState> & Row = { settings, office, worker_last_seen: hb?.last ?? null, agent_status_source: {} };
  for (const spec of SPECS) {
    const rows = (await c.query(`select ${spec.cols.map(q).join(", ")} from public.${spec.table} order by ${spec.order ?? "created_at, id"}`)).rows as Row[];
    s[spec.field] = (spec.fromDb ? rows.map(spec.fromDb) : rows) as never;
  }
  for (const a of s.agents as unknown as Row[]) {
    (s.agent_status_source as Record<string, string>)[a.id as string] = a.status_source as string;
    delete a.status_source;
  }
  for (const t of s.tasks ?? []) t.dependencies ??= [];
  return normalizeState(s as unknown as StoredState);
}

async function upsert(c: pg.ClientBase, spec: Spec, rows: Row[], cols = spec.cols) {
  if (!rows.length) return;
  const list = cols.map(q).join(", ");
  const updates = cols.filter((x) => x !== "id").map((x) => `${q(x)} = excluded.${q(x)}`).join(", ");
  const payload = JSON.stringify(rows.map((r) => Object.fromEntries(cols.map((k) => [k, r[k] ?? null]))));
  await c.query(`insert into public.${spec.table} (${list}) select ${list} from json_populate_recordset(null::public.${spec.table}, $1::json) on conflict (id) do update set ${updates}`, [payload]);
}

/** Write the difference between two states (rows compared by id). */
export async function writeDiff(c: pg.ClientBase, before: StoredState | null, after: StoredState) {
  const changes = new Map<Spec, { upserts: Row[]; deletes: string[] }>();
  for (const spec of SPECS) {
    const prev = new Map((before ? rowsOf(spec, before) : []).map((r) => [r.id as string, JSON.stringify(r)]));
    const next = rowsOf(spec, after);
    const nextIds = new Set(next.map((r) => r.id as string));
    changes.set(spec, {
      upserts: next.filter((r) => prev.get(r.id as string) !== JSON.stringify(r)),
      deletes: [...prev.keys()].filter((id) => !nextIds.has(id)),
    });
  }
  const spec = (t: string) => SPECS.find((x) => x.table === t)!;

  // Deletes: children first.
  for (const sp of [...SPECS].reverse()) {
    const ids = changes.get(sp)!.deletes;
    if (ids.length) await c.query(`delete from public.${sp.table} where id = any($1::text[])`, [ids]);
  }
  // Upserts: parents first. agents.current_task_id points at tasks and tasks point at agents, so
  // agents are written without it, then tasks, then the agents' current task.
  const agents = changes.get(spec("agents"))!.upserts;
  await upsert(c, spec("departments"), changes.get(spec("departments"))!.upserts);
  await upsert(c, spec("agents"), agents, spec("agents").cols.filter((x) => x !== "current_task_id"));
  await upsert(c, spec("tasks"), changes.get(spec("tasks"))!.upserts);
  if (agents.length) await c.query("update public.agents a set current_task_id = x.current_task_id from json_populate_recordset(null::public.agents, $1::json) x where a.id = x.id", [JSON.stringify(agents.map((a) => ({ id: a.id, current_task_id: a.current_task_id ?? null })))]);
  for (const sp of SPECS.filter((x) => !["departments", "agents", "tasks"].includes(x.table))) await upsert(c, sp, changes.get(sp)!.upserts);

  if (!before || JSON.stringify(before.settings) !== JSON.stringify(after.settings)) {
    const v = after.settings as unknown as Row;
    await c.query(
      `insert into public.company_settings (id, ${SETTINGS_COLS.map(q).join(", ")}) select 1, ${SETTINGS_COLS.map(q).join(", ")} from json_populate_record(null::public.company_settings, $1::json)
       on conflict (id) do update set ${SETTINGS_COLS.map((x) => `${q(x)} = excluded.${q(x)}`).join(", ")}`,
      [JSON.stringify(Object.fromEntries(SETTINGS_COLS.map((k) => [k, v[k]])))],
    );
  }
  if (!before || JSON.stringify(before.office) !== JSON.stringify(after.office)) {
    await c.query("insert into public.office_state (id, workstations, updated_at) values (1, $1, $2) on conflict (id) do update set workstations = excluded.workstations, updated_at = excluded.updated_at", [JSON.stringify(after.office.workstations), after.office.updated_at]);
  }
  if (after.worker_last_seen && after.worker_last_seen !== before?.worker_last_seen) {
    await c.query("insert into public.worker_heartbeats (worker_id, last_seen) values ($1, $2) on conflict (worker_id) do update set last_seen = excluded.last_seen", [HEARTBEAT_ID, after.worker_last_seen]);
  }
}

export class PgStore {
  constructor(private pool: pg.Pool) {}

  /** Reads a consistent snapshot. An empty database is seeded first (one time). */
  async read(): Promise<StoredState> {
    const c = await this.pool.connect();
    try {
      await c.query("begin isolation level repeatable read read only");
      const s = await loadState(c);
      await c.query("commit");
      if (s) return s;
    } catch (e) {
      await c.query("rollback").catch(() => {});
      throw e;
    } finally {
      c.release();
    }
    return this.mutate((s) => s);
  }

  mutate<T>(fn: (s: StoredState) => T): Promise<T> {
    return inTransaction(this.pool, async (c) => {
      await c.query("select pg_advisory_xact_lock($1)", [LOCK_KEY]);
      let before = await loadState(c);
      if (!before) {
        const seed = buildSeed();
        await writeDiff(c, null, seed);
        before = seed;
      }
      const draft = structuredClone(before);
      const out = fn(draft); // throws → rollback, nothing written
      await writeDiff(c, before, draft);
      return out;
    });
  }

  /** Replace everything with a fresh seed (the CEO's "reset demo" action). */
  reset(): Promise<void> {
    return inTransaction(this.pool, async (c) => {
      await c.query("select pg_advisory_xact_lock($1)", [LOCK_KEY]);
      // Same behaviour as the local store: the whole company returns to the initial seed.
      await writeDiff(c, await loadState(c), buildSeed());
    });
  }
}
