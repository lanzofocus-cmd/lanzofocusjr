import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { createTestDb, TEST_PG_URL } from "./harness";
// @ts-expect-error plain JS module shared with the staging CLI
import { runSecurityChecks } from "../../scripts/db/security-checks.mjs";
// @ts-expect-error plain JS module shared with the staging CLI
import { missingTables } from "../../scripts/db/schema-checks.mjs";
// @ts-expect-error plain JS module shared with the staging CLI
import { applyMigrations } from "../../scripts/db/migrations.mjs";
// @ts-expect-error plain JS CLI module
import { liveChecks } from "../../scripts/predeploy-check.mjs";

describe.skipIf(!TEST_PG_URL)("database security on Postgres 16 (Supabase stand-in)", () => {
  let db: Awaited<ReturnType<typeof createTestDb>>;
  beforeAll(async () => void (db = await createTestDb()), 60_000);
  afterAll(async () => db && (await db.drop()));

  it("has every table the app needs", async () => {
    expect(await missingTables(db.client)).toEqual([]);
  });
  it("re-running migrations applies nothing", async () => {
    expect(await applyMigrations(db.client, { skipPgmq: true })).toEqual([]);
  });
  it("passes every security check and leaves no data behind", async () => {
    const before = (await db.client.query("select count(*)::int c from public.tasks")).rows[0].c;
    const results: { name: string; ok: boolean; detail: string }[] = await runSecurityChecks(db.client);
    const failed = results.filter((r) => !r.ok);
    expect(failed, JSON.stringify(failed, null, 1)).toEqual([]);
    expect(results.length).toBeGreaterThan(30);
    expect((await db.client.query("select count(*)::int c from public.tasks")).rows[0].c).toBe(before);
  });

  it("the pre-deploy live check passes and warns until the owner password is set", async () => {
    const r: { level: string; msg: string }[] = await liveChecks({ SUPABASE_DB_URL: db.url });
    expect(r.filter((x) => x.level === "FAIL")).toEqual([]);
    expect(r.some((x) => x.level === "WARN" && /No password set yet/.test(x.msg))).toBe(true);
  });
});
