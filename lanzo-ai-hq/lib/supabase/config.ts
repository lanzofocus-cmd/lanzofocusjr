/**
 * Supabase configuration.
 *
 * Supabase API keys:
 *   - Publishable key (sb_publishable_...): safe in the browser; access is limited by Row Level Security.
 *   - Secret key (sb_secret_...): bypasses RLS. Server and worker only. Never NEXT_PUBLIC_.
 *
 * Database connection (server and worker only, never NEXT_PUBLIC_):
 *   - SUPABASE_DB_URL: the Postgres connection string (contains the database password).
 *   - SUPABASE_DB_CA_CERT: optional PEM of Supabase's server CA, so TLS is fully verified.
 *
 * Having credentials in the environment does NOT switch the app to Supabase. The store is
 * chosen explicitly with HQ_STORE=supabase (which also requires SUPABASE_DB_URL), so adding
 * keys early can never break the running app.
 */
import { dbUrlParts, isDbUrl } from "@/lib/database/db-url";

export const SUPABASE_ENV = {
  url: "NEXT_PUBLIC_SUPABASE_URL",
  publishableKey: "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
  secretKey: "SUPABASE_SECRET_KEY",
} as const;

export function supabaseUrl(): string | undefined {
  return process.env.NEXT_PUBLIC_SUPABASE_URL || undefined;
}

export function supabasePublishableKey(): string | undefined {
  return process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || undefined;
}

/** True when the URL and publishable key are present. */
export function isSupabaseConfigured(): boolean {
  return Boolean(supabaseUrl() && supabasePublishableKey());
}

/** Which data store the server should use. Default: the local JSON store. */
export function selectedStore(): "local" | "supabase" {
  return process.env.HQ_STORE === "supabase" ? "supabase" : "local";
}

/**
 * Refuse to run if a secret-looking value sits in a browser-exposed (NEXT_PUBLIC_) variable.
 * Next.js inlines NEXT_PUBLIC_ values into the client bundle, so this would leak the secret.
 */
export function assertNoSecretsInPublicEnv(env: Record<string, string | undefined> = process.env): void {
  const leaks = Object.entries(env)
    .filter(([k, v]) => k.startsWith("NEXT_PUBLIC_") && typeof v === "string")
    .filter(([k, v]) => /^sb_secret_/.test(v!) || /^sk-ant-/.test(v!) || Boolean(dbUrlParts(v)?.password) || /service_role/i.test(k) || /SECRET|PRIVATE|PASSWORD|BOOTSTRAP|ANTHROPIC|DB_URL|DATABASE/i.test(k) || isLegacyServiceRoleJwt(v!))
    .map(([k]) => k);
  if (leaks.length) {
    throw new Error(`Secret value in a browser-exposed variable: ${leaks.join(", ")}. Rename it without the NEXT_PUBLIC_ prefix and rotate the key.`);
  }
}

function isLegacyServiceRoleJwt(v: string): boolean {
  const parts = v.split(".");
  if (parts.length !== 3) return false;
  try {
    return JSON.parse(Buffer.from(parts[1], "base64url").toString("utf8"))?.role === "service_role";
  } catch {
    return false;
  }
}

/** Shape checks only. Never returns or logs the values themselves. */
export function supabaseEnvReport() {
  const url = supabaseUrl();
  const pub = supabasePublishableKey();
  const secret = process.env.SUPABASE_SECRET_KEY;
  return {
    url_set: Boolean(url),
    url_valid: url ? /^https:\/\/[a-z0-9]{20}\.supabase\.co\/?$/.test(url) : false,
    publishable_key_set: Boolean(pub),
    publishable_key_valid: pub ? pub.startsWith("sb_publishable_") : false,
    secret_key_set: Boolean(secret),
    secret_key_valid: secret ? secret.startsWith("sb_secret_") : false,
    db_url_set: Boolean(process.env.SUPABASE_DB_URL),
    db_url_valid: process.env.SUPABASE_DB_URL ? isDbUrl(process.env.SUPABASE_DB_URL) : false,
    db_ca_cert_set: Boolean(process.env.SUPABASE_DB_CA_CERT),
  };
}
