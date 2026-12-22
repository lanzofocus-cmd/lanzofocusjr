import { describe, expect, it } from "vitest";
// @ts-expect-error plain JS CLI module
import { projectRefFromUrl, stagingTarget, redact, explainDbError } from "../../scripts/db/staging.mjs";

const STAGE = "abcdefghijklmnopqrst", PROD = "zzzzzzzzzzzzzzzzzzzz";
const pooler = (ref: string) => `postgresql://postgres.${ref}:s3cret-pw@aws-0-eu-west-1.pooler.supabase.com:5432/postgres`;
const direct = (ref: string) => `postgresql://postgres:s3cret-pw@db.${ref}.supabase.co:5432/postgres`;
const env = (url: string, extra: Record<string, string> = {}) => ({ STAGING_DATABASE_URL: url, STAGING_PROJECT_REF: STAGE, PRODUCTION_PROJECT_REF: PROD, ...extra });

describe("staging database tool guard", () => {
  it("reads the project ref from pooler and direct connection strings", () => {
    expect(projectRefFromUrl(pooler(STAGE))).toBe(STAGE);
    expect(projectRefFromUrl(direct(STAGE))).toBe(STAGE);
    expect(projectRefFromUrl("postgresql://postgres:x@example.com:5432/postgres")).toBeNull();
    expect(projectRefFromUrl("not a url")).toBeNull();
  });
  it("accepts only the staging project", () => {
    expect(stagingTarget(env(pooler(STAGE))).ref).toBe(STAGE);
    expect(stagingTarget(env(direct(STAGE))).ref).toBe(STAGE);
  });
  it("refuses production, other projects, identical refs and missing variables", () => {
    expect(() => stagingTarget(env(pooler(PROD)))).toThrow(/PRODUCTION/);
    expect(() => stagingTarget(env(direct(PROD)))).toThrow(/PRODUCTION/);
    expect(() => stagingTarget(env(pooler("yyyyyyyyyyyyyyyyyyyy")))).toThrow(/not the staging project/);
    expect(() => stagingTarget(env(pooler(STAGE), { PRODUCTION_PROJECT_REF: STAGE }))).toThrow(/separate project/);
    expect(() => stagingTarget({ STAGING_DATABASE_URL: pooler(STAGE) })).toThrow(/Missing STAGING_PROJECT_REF, PRODUCTION_PROJECT_REF/);
    expect(() => stagingTarget(env("postgresql://postgres:x@example.com/postgres"))).toThrow(/not a Supabase connection string/);
  });
  it("only allows a local stand-in in explicit self-test mode", () => {
    expect(() => stagingTarget(env("postgres://postgres@localhost:5432/x"))).toThrow();
    expect(stagingTarget(env("postgres://postgres@localhost:5432/x", { HQ_STAGING_SELFTEST: "1" })).ref).toBe("local-selftest");
    expect(() => stagingTarget(env(pooler(PROD), { HQ_STAGING_SELFTEST: "1" }))).toThrow(/PRODUCTION/);
  });
  it("never echoes the password or connection string in errors", () => {
    const url = pooler(STAGE);
    const out = redact(`failed for ${url} (password s3cret-pw)`, url);
    expect(out).not.toContain("s3cret-pw");
    expect(out).not.toContain(url);
  });
  it("accepts a password with symbols typed as is, and explains a bad link without showing it", () => {
    const withSymbols = `postgresql://postgres.${STAGE}:Pa#ss/wo?rd@aws-0-eu-west-1.pooler.supabase.com:5432/postgres`;
    expect(stagingTarget(env(withSymbols)).ref).toBe(STAGE);
    expect(stagingTarget(env(` "${pooler(STAGE)}" `)).ref).toBe(STAGE);
    let msg = "";
    try { stagingTarget(env("s3cret-pw")); } catch (e) { msg = (e as Error).message; }
    expect(msg).toMatch(/not a Supabase connection string\. It does not start with postgresql:\/\//);
    expect(msg).not.toContain("s3cret-pw");
  });
  it("refuses a link whose password is missing or still the placeholder", () => {
    const link = (pw: string) => `postgresql://postgres.${STAGE}${pw}@aws-0-eu-west-1.pooler.supabase.com:5432/postgres`;
    expect(() => stagingTarget(env(link("")))).toThrow(/no password/);
    expect(() => stagingTarget(env(link(":")))).toThrow(/no password/);
    expect(() => stagingTarget(env(link(":[YOUR-PASSWORD]")))).toThrow(/placeholder/);
    expect(() => stagingTarget(env(link(":[YOUR-DATABASE-PASSWORD]")))).toThrow(/placeholder/);
    expect(() => stagingTarget(env(link(":[s3cret-pw]")))).toThrow(/brackets/);
    expect(() => stagingTarget(env(link(":s3cret-pw]")))).toThrow(/brackets/);
    try { stagingTarget(env(link(":[s3cret-pw]"))); } catch (e) { expect((e as Error).message).not.toContain("s3cret-pw"); }
  });
  it("hides the password in every form it can take", () => {
    const url = `postgresql://postgres.${STAGE}:Pa#ss/w d@aws-0-eu-west-1.pooler.supabase.com:5432/postgres`;
    const out = redact(`a ${url} b Pa#ss/w d c Pa%23ss%2Fw%20d d`, url);
    expect(out).not.toMatch(/Pa#ss|Pa%23ss/);
    expect(out).toContain("<staging connection string>");
  });
  it("turns common connection errors into plain words", () => {
    expect(explainDbError('password authentication failed for user "postgres"')).toMatch(/password .* not accepted/);
    expect(explainDbError("Tenant or user not found")).toMatch(/does not know the project/);
    expect(explainDbError("getaddrinfo ENOTFOUND aws-0-eu-west-1.pooler.supabase.com")).toMatch(/cannot be found/);
    expect(explainDbError("connect ENETUNREACH 2a05:d018::1:5432")).toMatch(/Session pooler/);
    expect(explainDbError("timeout expired")).toMatch(/Paused/);
    expect(explainDbError("relation \"x\" does not exist")).toBeNull();
  });
  it("never prints the connection string in its own messages", () => {
    for (const e of [env(pooler(PROD)), env(pooler("yyyyyyyyyyyyyyyyyyyy"))]) {
      try { stagingTarget(e); } catch (err) { expect((err as Error).message).not.toContain("s3cret-pw"); }
    }
  });
});
