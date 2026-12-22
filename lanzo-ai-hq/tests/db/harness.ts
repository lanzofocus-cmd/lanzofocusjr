/**
 * Throwaway Postgres databases for tests: plain Postgres + Supabase stand-ins + every migration.
 * Point HQ_TEST_PG_URL at a local server you own (e.g. postgres://postgres@localhost:54329/postgres).
 * Never point it at Supabase: each run creates and drops databases.
 */
import { readFileSync } from "node:fs";
import path from "node:path";
import { randomBytes } from "node:crypto";
import pg from "pg";
// @ts-expect-error plain JS module shared with the staging CLI
import { applyMigrations } from "../../scripts/db/migrations.mjs";

export const TEST_PG_URL = process.env.HQ_TEST_PG_URL ?? "";

/**
 * Supabase projects differ in what the browser roles (anon, authenticated) get on new tables:
 *   "legacy": older projects grant them everything by default (RLS alone protects the data).
 *   "none":   newer projects grant nothing; access exists only where a migration grants it.
 * The migrations must be correct on both, so the security tests run on both.
 */
export type DefaultGrants = "legacy" | "none";

/** The Supabase stand-in SQL for one kind of project. */
export function supabaseStubs(grants: DefaultGrants = "legacy"): string {
  const sql = readFileSync(path.resolve("tests/db/supabase-stubs.sql"), "utf8");
  if (grants === "legacy") return sql;
  const stripped = sql.replace(/^alter default privileges in schema public grant all on (tables|functions|sequences) to .*$/gm, "");
  return stripped + "\nalter default privileges in schema public revoke execute on functions from public;\n";
}

export async function createTestDb(opts: { grants?: DefaultGrants } = {}): Promise<{ url: string; client: pg.Client; drop: () => Promise<void> }> {
  if (/supabase\.(co|com)/.test(TEST_PG_URL)) throw new Error("HQ_TEST_PG_URL must be a local throwaway server, not Supabase");
  const name = `hq_test_${randomBytes(4).toString("hex")}`;
  const admin = new pg.Client({ connectionString: TEST_PG_URL });
  await admin.connect();
  await admin.query(`create database ${name}`);
  const url = new URL(TEST_PG_URL);
  url.pathname = `/${name}`;
  const client = new pg.Client({ connectionString: url.toString() });
  await client.connect();
  await client.query(supabaseStubs(opts.grants));
  await applyMigrations(client, { skipPgmq: true });
  return {
    url: url.toString(),
    client,
    drop: async () => {
      await client.end();
      await admin.query(`drop database if exists ${name} with (force)`);
      await admin.end();
    },
  };
}
