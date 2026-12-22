#!/usr/bin/env node
// Staging database tool. Works ONLY on the separate staging Supabase project.
//
//   npm run staging:check     read-only: connects, shows which project it reached and what is applied
//   npm run staging:migrate   applies pending migrations (asks you to type the staging ref first)
//   npm run staging:test      schema + security checks (one transaction, always rolled back)
//   npm run staging:smoke     runs the app's data layer against staging (writes demo data there)
//
// Required (Codespaces secrets or environment variables; never paste them into chat):
//   STAGING_DATABASE_URL     staging connection string (Supabase > Connect > Session pooler)
//   STAGING_PROJECT_REF      the staging project's ref (the 20 letters in its dashboard URL)
//   PRODUCTION_PROJECT_REF   your existing project's ref, so this tool can refuse it
// Optional:
//   STAGING_DB_CA_CERT       Supabase's CA certificate (PEM) to verify the server's certificate
//
// Safety: refuses unless the connection string points at STAGING_PROJECT_REF and that ref is not
// PRODUCTION_PROJECT_REF. It prints project refs, never the connection string or password.
import { createJiti } from "jiti";
import path from "node:path";
import readline from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { applyMigrations, appliedVersions, listMigrations } from "./migrations.mjs";
import { missingTables } from "./schema-checks.mjs";
import { runSecurityChecks } from "./security-checks.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const jiti = createJiti(import.meta.url, { alias: { "@": root, "server-only": path.join(root, "scripts", "empty.mjs") } });
// The app's own link handling, so this tool reads a connection string exactly the way the app does.
const { dbUrlParts, describeDbUrl, normalizeDbUrl, supabaseProjectRef } = await jiti.import(path.join(root, "lib", "database", "db-url.ts"));

const REF = /^[a-z0-9]{20}$/;

/** Supabase project ref from a connection string: pooler user `postgres.<ref>` or host `db.<ref>.supabase.co`. */
export const projectRefFromUrl = (url) => supabaseProjectRef(url);

/** A problem with the variables themselves (not with the database): its message is already plain words. */
class SetupError extends Error {}

/** Validates the three variables. Returns { url, ref } or throws with a message that names no secret. */
export function stagingTarget(env = process.env) {
  const url = env.STAGING_DATABASE_URL, staging = env.STAGING_PROJECT_REF?.trim(), production = env.PRODUCTION_PROJECT_REF?.trim();
  const missing = ["STAGING_DATABASE_URL", "STAGING_PROJECT_REF", "PRODUCTION_PROJECT_REF"].filter((k) => !env[k]?.trim());
  if (missing.length) throw new SetupError(`Missing ${missing.join(", ")}. Add them as Codespaces secrets (or environment variables) and restart the terminal.`);
  if (!REF.test(staging) || !REF.test(production)) throw new SetupError("STAGING_PROJECT_REF and PRODUCTION_PROJECT_REF must each be a 20-character project ref.");
  if (staging === production) throw new SetupError("STAGING_PROJECT_REF equals PRODUCTION_PROJECT_REF. Refusing: staging must be a separate project.");
  // Self-test only: a local Postgres (never a Supabase project) can stand in for staging.
  if (env.HQ_STAGING_SELFTEST === "1" && /^postgres(ql)?:\/\/[^@/]*@?(localhost|127\.0\.0\.1)[:/]/.test(url)) return { url, ref: "local-selftest" };
  const ref = projectRefFromUrl(url);
  if (!ref) throw new SetupError(`STAGING_DATABASE_URL is not a Supabase connection string. ${describeDbUrl(url)}`);
  if (ref === production) throw new SetupError("STAGING_DATABASE_URL points at the PRODUCTION project. Refusing. Nothing was changed.");
  if (ref !== staging) throw new SetupError(`STAGING_DATABASE_URL points at project ${ref}, not the staging project ${staging}. Refusing.`);
  const password = dbUrlParts(url)?.password ?? "";
  if (!password) throw new SetupError("STAGING_DATABASE_URL has no password in it. It should look like postgresql://postgres.<project ID>:<your password>@...pooler.supabase.com:5432/postgres.");
  if (/YOUR[-_ ]?(DATABASE[-_ ]?)?PASSWORD/i.test(password)) throw new SetupError("STAGING_DATABASE_URL still has Supabase's placeholder in it (the words YOUR-PASSWORD in [ ] brackets). Replace all of it, brackets included, with your staging database password.");
  if (/^\[|\]$/.test(password)) throw new SetupError("The password in STAGING_DATABASE_URL starts with [ or ends with ]: those brackets belong to Supabase's placeholder. Save the link again with the password alone, no brackets. (If your password really has them, change it in Supabase to one with only letters and numbers.)");
  if (env.SUPABASE_DB_URL && projectRefFromUrl(env.SUPABASE_DB_URL) === production && env.HQ_STORE === "supabase") {
    // Not an error for this tool, but worth knowing.
    console.warn("Note: SUPABASE_DB_URL in this shell points at production. This tool ignores it.");
  }
  return { url, ref };
}

const decode = (s) => {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
};

/** Removes the connection string and its password, in every form it can take, from a message. */
export const redact = (msg, url) => {
  let out = String(msg);
  const raw = String(url ?? "");
  const norm = normalizeDbUrl(raw);
  const links = new Set([raw, raw.trim(), norm]);
  const secrets = new Set();
  const typed = dbUrlParts(raw)?.password;
  if (typed) secrets.add(typed).add(decode(typed));
  try {
    const u = new URL(norm);
    links.add(u.toString());
    if (u.password) secrets.add(u.password).add(decode(u.password));
  } catch {}
  const longestFirst = (set) => [...set].filter(Boolean).sort((a, b) => b.length - a.length);
  for (const s of longestFirst(links)) out = out.split(s).join("<staging connection string>");
  for (const s of longestFirst(secrets)) out = out.split(s).join("***");
  return out;
};

/** A plain-words reason for a failed connection, or null. Never includes the password. */
export function explainDbError(msg) {
  const m = String(msg);
  if (/password authentication failed|SASL|SCRAM/i.test(m)) return "The database password in STAGING_DATABASE_URL was not accepted. In Supabase, open the staging project > Database > Settings > Reset database password, choose one with only letters and numbers, then save the link again with that password.";
  if (/tenant or user not found/i.test(m)) return "Supabase's pooler does not know the project in this link. Copy the Session pooler link from the staging project's Connect window again.";
  if (/ENOTFOUND|EAI_AGAIN|getaddrinfo/i.test(m)) return "The server name in the link cannot be found (probably a typo). Copy the Session pooler link again.";
  if (/ENETUNREACH|EHOSTUNREACH|EADDRNOTAVAIL/i.test(m)) return "This network cannot reach that address. Use the Session pooler link, not Direct connection.";
  if (/timeout|ETIMEDOUT|ECONNREFUSED|ECONNRESET|terminated/i.test(m)) return "The database did not answer. In Supabase, check that the staging project says Healthy (if it says Paused, click Restore), then try again.";
  if (/certificate|self[- ]signed|SSL|TLS/i.test(m)) return "The secure connection could not be set up. If you saved STAGING_DB_CA_CERT, it may be the wrong certificate: delete that secret and try again.";
  return null;
}

async function connect(url) {
  const { poolConfig } = await jiti.import(path.join(root, "lib", "database", "pg.ts"));
  const pg = (await import("pg")).default;
  const cfg = poolConfig(url, { SUPABASE_DB_CA_CERT: process.env.STAGING_DB_CA_CERT, HQ_DB_POOL_SIZE: "2" });
  return new pg.Pool(cfg);
}

async function main() {
  const cmd = process.argv[2];
  if (!["check", "migrate", "test", "smoke"].includes(cmd)) {
    console.log("Usage: node scripts/db/staging.mjs check|migrate|test|smoke");
    process.exit(2);
  }
  const { url, ref } = stagingTarget();
  console.log(`Target: staging project ${ref} (production ref is different: OK)`);
  if (ref !== "local-selftest") console.log(process.env.STAGING_DB_CA_CERT ? "TLS: encrypted and certificate verified" : "TLS: encrypted, certificate not verified (add STAGING_DB_CA_CERT to verify)");
  const pool = await connect(url);
  try {
    const client = await pool.connect();
    try {
      const v = (await client.query("select current_setting('server_version') v, current_user u")).rows[0];
      console.log(`Connected: Postgres ${v.v} as ${v.u}`);
      const done = await appliedVersions(client);
      const pending = listMigrations().filter((m) => !done.has(m.version));
      console.log(`Migrations: ${done.size} applied, ${pending.length} pending${pending.length ? ": " + pending.map((m) => m.version + "_" + m.name).join(", ") : ""}`);

      if (cmd === "check") {
        const missing = await missingTables(client);
        console.log(missing.length ? `Tables missing: ${missing.join(", ")}` : "Tables: all present");
        return;
      }
      if (cmd === "migrate") {
        if (!pending.length) return console.log("Nothing to apply.");
        const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
        const typed = (await rl.question(`Type the staging ref (${ref}) to apply ${pending.length} migration(s) to it: `)).trim();
        rl.close();
        if (typed !== ref) return console.log("Not confirmed. Nothing was changed.");
        await applyMigrations(client, { log: (s) => console.log(s), skipPgmq: ref === "local-selftest" });
        console.log("Done. Next: npm run staging:test");
        return;
      }
      if (cmd === "test") {
        const missing = await missingTables(client);
        if (missing.length) throw new Error(`Tables missing: ${missing.join(", ")}. Run npm run staging:migrate first.`);
        const results = await runSecurityChecks(client);
        for (const r of results) console.log(`${r.ok ? "PASS" : "FAIL"}  ${r.name}${r.ok || !r.detail ? "" : "  (" + r.detail + ")"}`);
        const failed = results.filter((r) => !r.ok).length;
        console.log(`\n${results.length - failed}/${results.length} security checks passed. All test data was rolled back.`);
        if (failed) process.exitCode = 1;
        return;
      }
    } finally {
      client.release();
    }
    if (cmd === "smoke") {
      const { createPgStore } = await jiti.import(path.join(root, "lib", "database", "store.ts"));
      const { createTask, taskAction } = await jiti.import(path.join(root, "backend", "orchestration", "commands.ts"));
      const { CreateTaskInput } = await jiti.import(path.join(root, "backend", "validation", "inputs.ts"));
      const store = createPgStore(pool);
      const s = await store.read(); // seeds the demo company on first use
      console.log(`Read: ${s.agents.length} agents, ${s.tasks.length} tasks`);
      const key = `staging-smoke-${Date.now()}`;
      const id = await store.mutate((st) => createTask(st, CreateTaskInput.parse({ title: "Staging smoke test", idempotency_key: key, assigned_agent_id: "agent-researcher" })).task.id);
      await store.mutate((st) => createTask(st, CreateTaskInput.parse({ title: "Staging smoke test", idempotency_key: key, assigned_agent_id: "agent-researcher" })));
      await store.mutate((st) => void taskAction(st, id, { action: "cancel" }));
      const after = await store.read();
      const copies = after.tasks.filter((t) => t.idempotency_key === key);
      const ok = copies.length === 1 && copies[0].status === "cancelled";
      console.log(ok ? "PASS  create → duplicate ignored → cancel, persisted in staging" : "FAIL  smoke test task did not persist as expected");
      if (!ok) process.exitCode = 1;
    }
  } finally {
    await pool.end();
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((e) => {
    const url = process.env.STAGING_DATABASE_URL ?? "";
    const detail = redact(e?.message ?? e, url);
    const plain = e instanceof SetupError ? null : explainDbError(detail);
    console.error("Stopped: " + (plain ?? detail));
    if (plain) console.error(`(technical detail: ${detail})`);
    process.exit(1);
  });
}
