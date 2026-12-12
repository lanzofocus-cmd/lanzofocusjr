/**
 * Applies every Supabase migration to an in-memory Postgres (PGlite) with minimal stand-ins for
 * Supabase's own schemas (auth, storage, realtime publication; pgmq is skipped), then exercises
 * the spending functions. This checks SQL validity and logic; it is not a substitute for a
 * staging Supabase project.
 */
import { describe, expect, it, beforeAll } from "vitest";
import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs";
import path from "node:path";

const dir = path.resolve("supabase/migrations");
let db: PGlite;
const q = async <T = Record<string, unknown>>(sql: string, params: unknown[] = []) => (await db.query<T>(sql, params)).rows;
const err = (p: Promise<unknown>) => p.then(() => "allowed", (e: Error) => e.message);

beforeAll(async () => {
  db = new PGlite();
  await db.exec(`
    create schema auth; create table auth.users (id uuid primary key);
    create function auth.uid() returns uuid language sql as $$ select nullif(current_setting('test.uid', true),'')::uuid $$;
    create function auth.role() returns text language sql as $$ select current_user::text $$;
    create role anon; create role authenticated; create role service_role;
    create publication supabase_realtime;
    create schema storage; create table storage.buckets (id text primary key, name text, public boolean); create table storage.objects (bucket_id text);
  `);
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".sql")).sort()) {
    await db.exec(fs.readFileSync(path.join(dir, f), "utf8").replace(/create extension[^;]*;/g, "").replace(/select pgmq\.create[^;]*;/g, ""));
  }
  await db.exec(`
    update public.company_settings set daily_limit_usd = 1, monthly_limit_usd = 10, per_task_limit_usd = 0.5 where id = 1;
    insert into public.departments (id, name, color, zone) values ('d','D','#000000','{}');
    insert into public.agents (id,name,role,title,department_id,color) values ('a','A','researcher','T','d','#000000');
    insert into auth.users (id) values ('00000000-0000-0000-0000-0000000000c1');
    insert into public.company_members (user_id, role) values ('00000000-0000-0000-0000-0000000000c1', 'ceo');
    grant usage on schema public, auth to authenticated;
    grant select, update on public.company_settings to authenticated;
    grant execute on function auth.uid() to authenticated;
  `);
}, 60_000);

const newTask = async (key: string, budget: number | null = null) => (await q<{ id: string }>(`insert into public.tasks (title, idempotency_key, budget_usd) values ('t',$1,$2) returning id`, [key, budget]))[0].id;
const reserve = (t: string, amt: number) => q<{ id: string }>("select public.reserve_budget($1,'a',$2) as id", [t, amt]).then((r) => r[0].id);

describe("supabase migrations (PGlite)", () => {
  it("reserves atomically against daily, per-task limits; ignores demo usage", async () => {
    const [t1, t2, t3] = [await newTask("k1"), await newTask("k2"), await newTask("k3", 2)];
    await db.exec(`insert into public.usage_logs (agent_id, model, input_tokens, output_tokens, cost_usd, is_demo) values ('a','m',0,0,999,true)`);
    await reserve(t1, 0.3);
    expect(await err(reserve(t1, 0.3))).toBe("Per-task spending limit reached");
    const r2 = await reserve(t2, 0.4);
    expect(await err(reserve(t3, 0.4))).toBe("Daily spending limit reached");
    await q("select public.release_reservation($1)", [r2]);
    const r3 = await reserve(t3, 0.4);
    await q("select public.settle_reservation($1,'claude-haiku-5-5',10,10,0,0.05,'req_1')", [r3]);
    expect((await q("select status, settled_cost_usd from public.budget_reservations where id=$1", [r3]))[0]).toEqual({ status: "settled", settled_cost_usd: "0.050000" });
    expect(await err(q("select public.settle_reservation($1,'m',1,1,0,0.01,'req_2')", [r3]))).toBe("Reservation is already settled");
    expect(await err(reserve(t2, 0))).toBe("A positive cost estimate is required");
  });

  it("lets a browser session lower limits but never raise them or resume spending", async () => {
    // A signed-in CEO, as Supabase's API would run it: role authenticated + JWT subject.
    const asCeo = async (sql: string) => {
      await db.exec("begin; set local role authenticated; select set_config('test.uid','00000000-0000-0000-0000-0000000000c1',true)");
      try { await db.exec(sql); await db.exec("commit"); } catch (e) { await db.exec("rollback"); throw e; }
    };
    expect(await err(asCeo("update public.company_settings set daily_limit_usd = 0.9"))).toBe("allowed");
    expect(await err(asCeo("update public.company_settings set daily_limit_usd = 5"))).toMatch(/requires password confirmation/);
    await asCeo("update public.company_settings set spending_suspended = true");
    expect(await err(reserve(await newTask("k4"), 0.01))).toBe("Spending is suspended in Settings");
    expect(await err(asCeo("update public.company_settings set spending_suspended = false"))).toMatch(/requires password confirmation/);
    // The server's own connection (not anon/authenticated) may raise and resume.
    expect(await err(db.exec("update public.company_settings set spending_suspended = false, daily_limit_usd = 1"))).toBe("allowed");
  });

  it("keeps the task state machine in the database", async () => {
    const t = await newTask("k5");
    // Several valid steps in one write are fine (pending → … → completed)…
    expect(await err(q(`update public.tasks set status='completed' where id=$1`, [t]))).toBe("allowed");
    // …but a finished task never changes again.
    expect(await err(q(`update public.tasks set status='in_progress' where id=$1`, [t]))).toMatch(/invalid task transition/);
    const c = await newTask("k6");
    await q(`update public.tasks set status='cancelled' where id=$1`, [c]);
    expect(await err(q(`update public.tasks set status='queued' where id=$1`, [c]))).toMatch(/invalid task transition/);
  });
});
