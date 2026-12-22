// Database security checks: Row Level Security, role permissions, function access and the
// spending/state-machine guards. Everything runs inside ONE transaction that is always rolled
// back, so it can run against staging without leaving data behind.
// Simulates Supabase Data API callers the same way PostgREST does: SET ROLE anon/authenticated
// plus request.jwt.claims.
import { randomUUID } from "node:crypto";

const BROWSER_READ_TABLES = ["departments", "agents", "tasks", "task_events", "agent_messages", "deliverables", "approvals", "agent_memory", "usage_logs", "office_state", "company_settings", "worker_heartbeats", "audit_log", "company_members", "notifications", "budget_reservations", "agent_runs", "videos", "channel_stats"];
const NEVER_READABLE = ["push_subscriptions", "hq_auth_state"];
const SERVER_ONLY_WRITES = {
  usage_logs: "insert into public.usage_logs (agent_id, model, input_tokens, output_tokens, cost_usd) values ('sec-agent','m',1,1,1)",
  task_events: "insert into public.task_events (task_id, type, message, actor) values ('sec-task','log','x','x')",
  deliverables: "insert into public.deliverables (task_id, agent_id, type, title, content) values ('sec-task','sec-agent','other','x','x')",
  budget_reservations: "insert into public.budget_reservations (task_id, agent_id, amount_usd, expires_at) values ('sec-task','sec-agent',1, now())",
  agent_runs: "insert into public.agent_runs (agent_id, task_id, worker_id, status) values ('sec-agent','sec-task','w','running')",
  notifications: "insert into public.notifications (id, category, title, body, url, dedupe_key) values ('sec-n2','spending','x','x','/','sec-dedupe-2')",
  agent_memory: "insert into public.agent_memory (agent_id, key, content) values ('sec-agent','k','x')",
  videos: "insert into public.videos (id, title) values ('sec-v1','x')",
  channel_stats: "insert into public.channel_stats (id, platform, followers, views, recorded_on) values ('sec-s1','tiktok',1,1,current_date)",
};
const SERVER_FUNCTIONS = [
  "select public.reserve_budget('sec-task','sec-agent',0.01)",
  "select public.settle_reservation('x','m',1,1,0,0.01,null)",
  "select public.release_reservation('x')",
  "select public.claim_next_task('w', 60)",
];

export async function runSecurityChecks(client) {
  const results = [];
  const ceo = randomUUID(), viewer = randomUUID(), stranger = randomUUID();
  let n = 0;

  /** Run `fn` as a browser role inside a savepoint. Returns { rows, rowCount } or { error }. */
  const as = async (role, sub, sql, params) => {
    const sp = `sp${++n}`;
    await client.query(`savepoint ${sp}`);
    try {
      await client.query(`set local role ${role}`);
      await client.query("select set_config('request.jwt.claims', $1, true)", [sub ? JSON.stringify({ sub, role }) : JSON.stringify({ role })]);
      const r = await client.query(sql, params);
      await client.query(`release savepoint ${sp}`);
      return { rows: r.rows, rowCount: r.rowCount };
    } catch (e) {
      await client.query(`rollback to savepoint ${sp}`);
      return { error: e.message };
    } finally {
      await client.query("reset role");
      await client.query("select set_config('request.jwt.claims', '', true)");
    }
  };
  /** Run SQL as the database owner (the HQ server) inside a savepoint; returns the error message or null. */
  const owner = async (sql) => {
    const sp = `sp${++n}`;
    await client.query(`savepoint ${sp}`);
    try {
      await client.query(sql);
      await client.query(`release savepoint ${sp}`);
      return null;
    } catch (e) {
      await client.query(`rollback to savepoint ${sp}`);
      return e.message;
    }
  };
  const check = (name, ok, detail = "") => results.push({ name, ok: !!ok, detail });
  const denied = (r) => !!r.error || r.rowCount === 0;

  await client.query("begin");
  try {
    // ----- fixtures (as the database owner) -----
    await client.query("insert into auth.users (id, email) values ($1,'ceo@sec.test'),($2,'viewer@sec.test'),($3,'stranger@sec.test')", [ceo, viewer, stranger]);
    await client.query("insert into public.company_members (user_id, role) values ($1,'ceo'),($2,'viewer')", [ceo, viewer]);
    await client.query("insert into public.departments (id, name, color, zone) values ('sec-dept','Sec','#000000','{}')");
    await client.query("insert into public.agents (id, name, role, title, department_id, color) values ('sec-agent','Sec','researcher','T','sec-dept','#000000')");
    await client.query("insert into public.tasks (id, title, idempotency_key, assigned_agent_id) values ('sec-task','Sec task','sec-key-1','sec-agent')");
    await client.query("insert into public.tasks (id, title, idempotency_key, status) values ('sec-done','Done','sec-key-2','pending')");
    await client.query("insert into public.notifications (id, category, title, body, url, dedupe_key) values ('sec-n1','spending','Title','Body','/costs','sec-dedupe-1')");
    await client.query("insert into public.push_subscriptions (id, endpoint, p256dh, auth, device_label) values ('sec-p1','https://push.example/x','k','a','Phone')");
    await client.query("insert into public.hq_auth_state (id, state) values (1, '{}') on conflict (id) do nothing");
    await client.query("update public.company_settings set daily_limit_usd = 5, monthly_limit_usd = 50, spending_suspended = false where id = 1");

    // ----- structure -----
    const noRls = await client.query("select c.relname from pg_class c join pg_namespace s on s.oid = c.relnamespace where s.nspname = 'public' and c.relkind = 'r' and not c.relrowsecurity");
    check("RLS is enabled on every table in public", noRls.rowCount === 0, noRls.rows.map((r) => r.relname).join(", "));
    const unsafeDefiner = await client.query("select p.proname from pg_proc p join pg_namespace s on s.oid = p.pronamespace where s.nspname = 'public' and p.prosecdef and not exists (select 1 from unnest(coalesce(p.proconfig, '{}')) c where c like 'search_path=%')");
    check("SECURITY DEFINER functions pin search_path", unsafeDefiner.rowCount === 0, unsafeDefiner.rows.map((r) => r.proname).join(", "));
    // Privileges, independent of what the project grants by default (see migration 20261216000000).
    const privs = async (role, kinds) => (await client.query(
      "select c.relname, k.p from pg_class c join pg_namespace s on s.oid = c.relnamespace cross join unnest($2::text[]) k(p) where s.nspname = 'public' and c.relkind = 'r' and has_table_privilege($1, c.oid, k.p)",
      [role, kinds])).rows.map((r) => `${r.relname}:${r.p}`);
    const anonPrivs = await privs("anon", ["SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"]);
    check("Anonymous visitors have no privileges on any table", anonPrivs.length === 0, anonPrivs.join(", "));
    const destructive = await privs("authenticated", ["DELETE", "TRUNCATE"]);
    check("Signed-in users can never delete or truncate any table", destructive.length === 0, destructive.join(", "));
    const serverOnly = (await privs("authenticated", ["SELECT", "INSERT", "UPDATE", "DELETE"])).filter((x) => NEVER_READABLE.some((t) => x.startsWith(t + ":")));
    check("Signed-in users have no privileges on push_subscriptions or hq_auth_state", serverOnly.length === 0, serverOnly.join(", "));
    const bucket = await client.query("select public from storage.buckets where id = 'deliverables'");
    check("Deliverables storage bucket is private", bucket.rowCount === 1 && bucket.rows[0].public === false);

    // ----- anonymous visitors and signed-in strangers see nothing -----
    for (const [who, role, sub] of [["anonymous visitor", "anon", null], ["signed-in non-member", "authenticated", stranger]]) {
      const leaks = [];
      for (const t of [...BROWSER_READ_TABLES, ...NEVER_READABLE]) {
        const r = await as(role, sub, `select count(*)::int as c from public.${t}`);
        if (!r.error && r.rows[0].c > 0) leaks.push(t);
      }
      check(`${who} cannot read any company data`, leaks.length === 0, leaks.join(", "));
      check(`${who} cannot create tasks`, denied(await as(role, sub, "insert into public.tasks (title, idempotency_key) values ('x', $1)", [`k-${randomUUID()}`])));
    }

    // ----- CEO -----
    const read = await as("authenticated", ceo, "select (select count(*) from public.tasks)::int t, (select count(*) from public.agents)::int a, (select count(*) from public.company_settings)::int s");
    check("CEO can read company data", !read.error && read.rows[0].t >= 1 && read.rows[0].a >= 1 && read.rows[0].s === 1, read.error);
    check("CEO can create a task", !(await as("authenticated", ceo, "insert into public.tasks (title, idempotency_key) values ('CEO task', $1)", [`k-${randomUUID()}`])).error);
    for (const t of NEVER_READABLE) {
      const r = await as("authenticated", ceo, `select count(*)::int as c from public.${t}`);
      check(`CEO browser session cannot read ${t}`, !!r.error || r.rows[0].c === 0, r.error ? "permission denied" : "");
    }
    for (const [t, sql] of Object.entries(SERVER_ONLY_WRITES)) check(`CEO browser session cannot write ${t} (server only)`, denied(await as("authenticated", ceo, sql)));
    for (const sql of SERVER_FUNCTIONS) {
      const r = await as("authenticated", ceo, sql);
      check(`Browser sessions cannot call ${sql.match(/public\.(\w+)/)[1]}`, !!r.error && /permission denied/i.test(r.error), r.error ?? "allowed");
    }
    check("CEO cannot send a message pretending to be an employee", denied(await as("authenticated", ceo, "insert into public.agent_messages (\"from\", \"to\", kind, body) values ('sec-agent','ceo','status_update','x')")));
    check("CEO can send an instruction as the CEO", !(await as("authenticated", ceo, "insert into public.agent_messages (\"from\", \"to\", kind, body) values ('ceo','sec-agent','instruction','x')")).error);
    check("Tasks cannot be deleted through the Data API", denied(await as("authenticated", ceo, "delete from public.tasks where id = 'sec-task'")));
    check("CEO can mark a notification read", (await as("authenticated", ceo, "update public.notifications set read_at = now() where id = 'sec-n1'")).rowCount === 1);
    check("CEO cannot rewrite a notification", denied(await as("authenticated", ceo, "update public.notifications set title = 'forged' where id = 'sec-n1'")));

    // ----- spending guard -----
    check("CEO browser session can lower the daily limit", (await as("authenticated", ceo, "update public.company_settings set daily_limit_usd = 4 where id = 1")).rowCount === 1);
    const raise = await as("authenticated", ceo, "update public.company_settings set daily_limit_usd = 10 where id = 1");
    check("CEO browser session cannot raise a limit (needs the HQ server + password)", !!raise.error, raise.error ?? "allowed");
    await as("authenticated", ceo, "update public.company_settings set spending_suspended = true where id = 1");
    const resume = await as("authenticated", ceo, "update public.company_settings set spending_suspended = false where id = 1");
    check("CEO browser session cannot resume suspended spending", !!resume.error, resume.error ?? "allowed");
    const serverRaise = await owner("update public.company_settings set daily_limit_usd = 6, spending_suspended = false where id = 1");
    check("The HQ server connection can raise limits (after its own password check)", serverRaise === null, serverRaise ?? "");

    // ----- viewer -----
    check("Viewer can read tasks", !(await as("authenticated", viewer, "select 1 from public.tasks limit 1")).error);
    check("Viewer cannot create tasks", denied(await as("authenticated", viewer, "insert into public.tasks (title, idempotency_key) values ('x', $1)", [`k-${randomUUID()}`])));
    check("Viewer cannot change settings", denied(await as("authenticated", viewer, "update public.company_settings set daily_limit_usd = 1 where id = 1")));

    // ----- state machine -----
    await client.query("update public.tasks set status = 'queued' where id = 'sec-done'");
    await client.query("update public.tasks set status = 'cancelled' where id = 'sec-done'");
    const reopen = await owner("update public.tasks set status = 'queued' where id = 'sec-done'");
    check("A cancelled task can never change again", !!reopen, reopen ?? "allowed");
    const multi = await owner("update public.tasks set status = 'queued' where id = 'sec-task'") ?? await owner("update public.tasks set status = 'completed' where id = 'sec-task'");
    check("A save that records several valid steps at once is accepted (queued -> completed)", multi === null, multi ?? "");
    const skip = await owner("update public.tasks set status = 'pending' where id = 'sec-task'");
    check("A completed task can never change again", !!skip, skip ?? "allowed");
  } finally {
    await client.query("rollback");
  }
  return results;
}
