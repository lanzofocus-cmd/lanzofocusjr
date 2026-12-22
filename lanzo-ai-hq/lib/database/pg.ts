/**
 * Server-side Postgres connection (Supabase database, or any Postgres in tests).
 * SERVER AND WORKER ONLY: the connection string contains the database password.
 *
 *   SUPABASE_DB_URL        Supabase > Connect > Session pooler connection string (port 5432).
 *   SUPABASE_DB_CA_CERT    Optional PEM of Supabase's root certificate (Database settings > SSL).
 *                          With it, the server certificate is verified; without it the connection
 *                          is still encrypted but not verified (acceptable for staging only;
 *                          scripts/predeploy-check.mjs requires it for production).
 * A pasted link is cleaned up first (normalizeDbUrl): quotes and stray spaces are removed, and
 * password characters such as # / ? % are encoded, so the password can be typed as it is.
 */
import pg from "pg";
import { normalizeDbUrl } from "./db-url";

const PARSERS: Record<number, (v: string) => unknown> = {
  1700: (v) => Number(v), // numeric
  700: (v) => Number(v), // float4
  701: (v) => Number(v), // float8
  20: (v) => Number(v), // int8
  1082: (v) => v, // date → "YYYY-MM-DD" as stored (never shifted by the server's time zone)
  1184: (v) => new Date(v).toISOString(), // timestamptz → ISO string, like the app's own values
};
const types = {
  getTypeParser: ((oid: number, format?: string) => PARSERS[oid] ?? pg.types.getTypeParser(oid, format as "text")) as typeof pg.types.getTypeParser,
};

export function poolConfig(url: string, env: Record<string, string | undefined> = process.env): pg.PoolConfig {
  const u = new URL(normalizeDbUrl(url));
  const local = u.hostname === "localhost" || u.hostname === "127.0.0.1";
  // Strip sslmode from the URL: node-postgres would otherwise override the ssl object below.
  u.searchParams.delete("sslmode");
  const ca = env.SUPABASE_DB_CA_CERT?.includes("BEGIN CERTIFICATE") ? env.SUPABASE_DB_CA_CERT : undefined;
  return {
    connectionString: u.toString(),
    ssl: local ? undefined : ca ? { ca, rejectUnauthorized: true } : { rejectUnauthorized: false },
    max: Math.max(1, Math.min(10, Number(env.HQ_DB_POOL_SIZE) || 5)),
    idleTimeoutMillis: 30_000,
    connectionTimeoutMillis: 10_000,
    types,
  };
}

const g = globalThis as unknown as { __hqPools?: Map<string, pg.Pool> };

/** One pool per connection string per process (proxy and route bundles share it). */
export function getPool(url = process.env.SUPABASE_DB_URL): pg.Pool {
  if (!url) throw new Error("HQ_STORE=supabase needs SUPABASE_DB_URL (server-only) with the database connection string.");
  g.__hqPools ??= new Map();
  let p = g.__hqPools.get(url);
  if (!p) {
    p = new pg.Pool(poolConfig(url));
    p.on("error", (e) => console.error("[db] idle client error:", e.message)); // never log the URL
    g.__hqPools.set(url, p);
  }
  return p;
}

/** Run `fn` in one transaction. Rolls back on any error. */
export async function inTransaction<T>(pool: pg.Pool, fn: (c: pg.PoolClient) => Promise<T>): Promise<T> {
  const c = await pool.connect();
  try {
    await c.query("begin");
    const out = await fn(c);
    await c.query("commit");
    return out;
  } catch (e) {
    await c.query("rollback").catch(() => {});
    throw e;
  } finally {
    c.release();
  }
}
