import { describe, expect, it } from "vitest";
import { parse } from "pg-connection-string";
import { cleanPasted, dbUrlParts, describeDbUrl, isDbUrl, normalizeDbUrl, supabaseProjectRef } from "@/lib/database/db-url";
import { poolConfig } from "@/lib/database/pg";

const REF = "abcdefghijklmnopqrst";
const HOST = "aws-0-eu-west-1.pooler.supabase.com";
const typed = (pw: string, ref = REF) => `postgresql://postgres.${ref}:${pw}@${HOST}:5432/postgres`;
// Passwords as someone would type them into the link, unencoded.
const PASSWORDS = ["Lanzo2026", "ab#c/d?e", "12#x", "2026/xyz", "9?q", "p@ss:w%rd 50%", "ünï©ødé", "!$&'()*+,;=~", 'back\\slash^|{}<>"`', "with space"];

/** The password node-postgres ends up sending for a link, exactly as the app's pool is configured. */
const sentPassword = (raw: string) => parse(poolConfig(raw).connectionString!).password;

describe("pasted database links", () => {
  it("sends exactly the typed password, whatever symbols it contains", () => {
    for (const pw of PASSWORDS) expect(sentPassword(typed(pw)), pw).toBe(pw);
  });
  it("finds the project in every such link", () => {
    for (const pw of PASSWORDS) expect(supabaseProjectRef(typed(pw)), pw).toBe(REF);
  });
  it("leaves a correct (already encoded) link unchanged, and normalizing twice changes nothing", () => {
    const encoded = typed(encodeURIComponent("ab#c/d?e"));
    expect(normalizeDbUrl(encoded)).toBe(encoded);
    expect(sentPassword(encoded)).toBe("ab#c/d?e");
    for (const pw of PASSWORDS) expect(normalizeDbUrl(normalizeDbUrl(typed(pw)))).toBe(normalizeDbUrl(typed(pw)));
    expect(normalizeDbUrl("postgres://postgres:postgres@localhost:54329/hq")).toBe("postgres://postgres:postgres@localhost:54329/hq");
  });
  it("drops quotes, spaces and a NAME= prefix that come along with a paste", () => {
    for (const v of [` ${typed("pw")}\n`, `"${typed("pw")}"`, `'${typed("pw")}'`, `\u201C${typed("pw")}\u201D`, `DATABASE_URL=${typed("pw")}`, `export STAGING_DATABASE_URL="${typed("pw")}"`]) {
      expect(cleanPasted(v)).toBe(typed("pw"));
      expect(supabaseProjectRef(v)).toBe(REF);
    }
  });
  it("splits at the last @ and reports the server name", () => {
    expect(dbUrlParts(typed("a@b"))).toMatchObject({ user: `postgres.${REF}`, password: "a@b", host: HOST });
    expect(dbUrlParts(`postgresql://postgres@${HOST}:5432/postgres`)?.password).toBeNull();
    expect(dbUrlParts("not a link")).toBeNull();
  });
  it("reads direct connection strings too, and refuses anything that is not Supabase", () => {
    expect(supabaseProjectRef(`postgresql://postgres:x#y@db.${REF}.supabase.co:5432/postgres`)).toBe(REF);
    expect(supabaseProjectRef("postgresql://postgres:x@example.com:5432/postgres")).toBeNull();
    expect(supabaseProjectRef(`https://${REF}.supabase.co`)).toBeNull();
    expect(isDbUrl(typed("a#b"))).toBe(true);
    expect(isDbUrl("hello")).toBe(false);
  });
  it("explains what is wrong in plain words, without repeating the password", () => {
    const secret = "Sup3rSecret";
    const cases: [string, RegExp][] = [
      ["", /empty/],
      [`https://${REF}.supabase.co`, /web address/],
      [`jdbc:postgresql://${HOST}:5432/postgres?user=postgres.${REF}&password=${secret}`, /JDBC/],
      [`psql -h ${HOST} -p 5432 -d postgres -U postgres.${REF}`, /psql command/],
      [REF, /project ID/],
      [`user=postgres.${REF} password=${secret} host=${HOST} port=5432 dbname=postgres`, /parameters format/],
      [secret, /does not start with postgresql/],
      [`postgresql:/postgres.${REF}:${secret}@${HOST}:5432/postgres`, /mistyped/],
      [`postgresql://postgres.${REF}:${secret}`, /no @/],
      [`postgresql://postgres.${REF}:${secret}@aws-0-eu-west-1.pooler.supabse.com:5432/postgres`, /mistyped/],
      [`postgresql://postgres.${REF}:${secret}@example.com:5432/postgres`, /not a Supabase address/],
      [`postgresql://postgres:${secret}@${HOST}:5432/postgres`, /must be postgres\.<project ID>/],
      [`postgresql://postgres.ABCDEFGHIJKLMNOPQRST:${secret}@${HOST}:5432/postgres`, /capital letters/],
      [`postgresql://postgres.abcdefghijklmnopq:${secret}@${HOST}:5432/postgres`, /17 characters after the dot/],
      [`postgresql://${secret}@${HOST}:5432/postgres`, /should be postgres\.<project ID>/],
      [`postgresql://postgres:${secret}@db.abc.supabase.co:5432/postgres`, /db\.<project ID>\.supabase\.co/],
    ];
    for (const [value, expected] of cases) {
      expect(supabaseProjectRef(value), value).toBeNull();
      const msg = describeDbUrl(value);
      expect(msg, value).toMatch(expected);
      expect(msg, value).not.toContain(secret);
    }
  });
});
