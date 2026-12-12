#!/usr/bin/env node
// Pre-deployment gate. Run it with exactly the variables the host will use:
//
//   npm run predeploy:check            configuration only (no network)
//   npm run predeploy:check -- --live  also connects to the database and runs the schema and
//                                      security checks (one rolled-back transaction)
//
// Deployment target for now: the STAGING project only, with paid AI execution OFF.
// Production is refused until the CEO approves the production migration.
// Prints variable NAMES and pass/fail, never values.
import { createJiti } from "jiti";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { projectRefFromUrl } from "./db/staging.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const jiti = createJiti(import.meta.url, { alias: { "@": root, "server-only": path.join(root, "scripts", "empty.mjs") } });

/** @returns {{ level: "FAIL" | "WARN" | "PASS", msg: string }[]} */
export async function configChecks(env = process.env) {
  const out = [];
  const pass = (msg) => out.push({ level: "PASS", msg });
  const fail = (msg) => out.push({ level: "FAIL", msg });
  const warn = (msg) => out.push({ level: "WARN", msg });

  // 1. Paid AI stays off.
  if (env.HQ_AI_EXECUTION === "enabled") fail("HQ_AI_EXECUTION=enabled: paid AI execution must stay off for this deployment. Remove it.");
  else pass("Paid AI execution is off (HQ_AI_EXECUTION not enabled)");
  if (env.ANTHROPIC_API_KEY) fail("ANTHROPIC_API_KEY is set: do not give the deployment an Anthropic key yet. Remove it.");
  else pass("No Anthropic API key in the deployment");

  // 2. No secrets in browser-exposed variables.
  const { assertNoSecretsInPublicEnv } = await jiti.import(path.join(root, "lib", "supabase", "config.ts"));
  try {
    assertNoSecretsInPublicEnv(env);
    pass("No secret in a NEXT_PUBLIC_ variable");
  } catch (e) {
    fail(e.message);
  }

  // 3. Database: the Postgres store, on the staging project, never production.
  if (env.HQ_STORE !== "supabase") fail("HQ_STORE must be 'supabase' (the local JSON file is lost on every redeploy).");
  else pass("HQ_STORE=supabase");
  const staging = env.STAGING_PROJECT_REF?.trim(), production = env.PRODUCTION_PROJECT_REF?.trim();
  if (!staging || !production) fail("Set STAGING_PROJECT_REF and PRODUCTION_PROJECT_REF so the target project can be verified.");
  else if (staging === production) fail("STAGING_PROJECT_REF equals PRODUCTION_PROJECT_REF.");
  if (!env.SUPABASE_DB_URL) fail("SUPABASE_DB_URL is not set.");
  else {
    const ref = projectRefFromUrl(env.SUPABASE_DB_URL);
    if (!ref) fail("SUPABASE_DB_URL is not a Supabase connection string.");
    else if (production && ref === production) fail("SUPABASE_DB_URL points at the PRODUCTION project. Production deployment is not approved yet.");
    else if (staging && ref !== staging) fail(`SUPABASE_DB_URL points at project ${ref}, not the staging project.`);
    else if (staging) pass(`Database is the staging project (${ref})`);
  }
  if (!env.SUPABASE_DB_CA_CERT?.includes("BEGIN CERTIFICATE")) fail("SUPABASE_DB_CA_CERT is missing: a public deployment must verify the database certificate.");
  else pass("Database certificate is verified (SUPABASE_DB_CA_CERT)");

  // 4. Sign-in security behind a public URL.
  let origin = null;
  try {
    origin = env.HQ_PUBLIC_ORIGIN ? new URL(env.HQ_PUBLIC_ORIGIN) : null;
  } catch {}
  if (!origin || origin.protocol !== "https:" || origin.pathname !== "/") fail("HQ_PUBLIC_ORIGIN must be the site's https:// origin (e.g. https://hq.example.com), used for secure cookies and request checks.");
  else pass("HQ_PUBLIC_ORIGIN is HTTPS");
  if (env.HQ_TRUST_PROXY !== "1") fail("HQ_TRUST_PROXY=1 is required behind the host's proxy (correct client IPs for sign-in lockouts).");
  else pass("HQ_TRUST_PROXY=1");
  if (env.HQ_BOOTSTRAP_PASSWORD) warn("HQ_BOOTSTRAP_PASSWORD is set: sign in right after the first deploy (it forces a new password), then delete the variable.");
  if (env.NODE_ENV && env.NODE_ENV !== "production") warn(`NODE_ENV=${env.NODE_ENV}: the host should run the production build (npm run build && npm start).`);

  // 5. Optional integrations.
  if (!env.VAPID_PUBLIC_KEY || !env.VAPID_PRIVATE_KEY) warn("VAPID keys not set: in-app notifications work, phone push does not.");
  return out;
}

export async function liveChecks(env) {
  const out = [];
  const { poolConfig } = await jiti.import(path.join(root, "lib", "database", "pg.ts"));
  const { missingTables } = await import("./db/schema-checks.mjs");
  const { runSecurityChecks } = await import("./db/security-checks.mjs");
  const pg = (await import("pg")).default;
  const client = new pg.Client(poolConfig(env.SUPABASE_DB_URL, env));
  await client.connect();
  try {
    const missing = await missingTables(client);
    if (missing.length) {
      out.push({ level: "FAIL", msg: `Tables missing: ${missing.join(", ")} (run npm run staging:migrate)` });
      return out;
    }
    out.push({ level: "PASS", msg: "All tables present" });
    const results = await runSecurityChecks(client);
    const failed = results.filter((r) => !r.ok);
    for (const r of failed) out.push({ level: "FAIL", msg: `Security: ${r.name}` });
    if (!failed.length) out.push({ level: "PASS", msg: `${results.length}/${results.length} database security checks (rolled back)` });
    const auth = (await client.query("select state from public.hq_auth_state where id = 1")).rows[0]?.state;
    if (!auth?.password_hash) out.push({ level: "WARN", msg: "No password set yet: whoever signs in first with the setup credential sets it. Sign in immediately after deploying." });
    else out.push({ level: "PASS", msg: "Owner password is set (setup credential retired)" });
  } finally {
    await client.end();
  }
  return out;
}

async function main() {
  const env = process.env;
  const results = await configChecks(env);
  const canConnect = !results.some((r) => r.level === "FAIL" && /SUPABASE_DB_URL|PROJECT_REF|CA_CERT/.test(r.msg));
  if (process.argv.includes("--live")) {
    if (!canConnect) results.push({ level: "FAIL", msg: "Live checks skipped: fix the database settings above first." });
    else {
      try {
        results.push(...(await liveChecks(env)));
      } catch {
        results.push({ level: "FAIL", msg: "Could not connect to the database with SUPABASE_DB_URL (details hidden; check the password and that the project is running)." });
      }
    }
  }
  for (const r of results) console.log(`${r.level.padEnd(4)}  ${r.msg}`);
  const failed = results.filter((r) => r.level === "FAIL").length;
  console.log(failed ? `\n${failed} problem(s). Do not deploy.` : "\nReady for a staging deployment with AI execution off. Deploying still needs the CEO's approval.");
  process.exitCode = failed ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main();
