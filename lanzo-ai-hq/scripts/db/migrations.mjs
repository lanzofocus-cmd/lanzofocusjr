// Applies supabase/migrations/*.sql in order, each in its own transaction, recording them in
// supabase_migrations.schema_migrations (the table the Supabase CLI uses, so `supabase db push`
// later sees them as applied). Already-applied versions are skipped.
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const MIGRATIONS_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../supabase/migrations");

export function listMigrations(dir = MIGRATIONS_DIR) {
  return readdirSync(dir)
    .filter((f) => /^\d{14}_.+\.sql$/.test(f))
    .sort()
    .map((f) => ({ version: f.slice(0, 14), name: f.slice(15, -4), file: path.join(dir, f) }));
}

export async function appliedVersions(client) {
  await client.query("create schema if not exists supabase_migrations");
  await client.query("create table if not exists supabase_migrations.schema_migrations (version text primary key, statements text[], name text)");
  const r = await client.query("select version from supabase_migrations.schema_migrations");
  return new Set(r.rows.map((x) => x.version));
}

/** @param {{ skipPgmq?: boolean, log?: (s: string) => void }} opts  skipPgmq: plain-Postgres test databases only */
export async function applyMigrations(client, opts = {}) {
  const log = opts.log ?? (() => {});
  const done = await appliedVersions(client);
  const applied = [];
  for (const m of listMigrations()) {
    if (done.has(m.version)) {
      log(`= ${m.version} ${m.name} (already applied)`);
      continue;
    }
    let sql = readFileSync(m.file, "utf8");
    if (opts.skipPgmq) sql = sql.replace(/create extension if not exists pgmq;/g, "");
    await client.query("begin");
    try {
      await client.query(sql);
      await client.query("insert into supabase_migrations.schema_migrations (version, statements, name) values ($1, $2, $3)", [m.version, [sql], m.name]);
      await client.query("commit");
    } catch (e) {
      await client.query("rollback");
      throw new Error(`Migration ${m.version}_${m.name} failed and was rolled back: ${e.message}`);
    }
    applied.push(m.version);
    log(`+ ${m.version} ${m.name}`);
  }
  return applied;
}
