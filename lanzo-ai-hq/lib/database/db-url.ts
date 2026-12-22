/**
 * Postgres connection strings as people actually paste them (from Supabase > Connect, into a
 * Codespaces secret or an environment variable). No dependencies, so any server code can use it.
 *
 * Nothing here returns, logs or describes the password.
 */

const QUOTE = "\"'\u2018\u2019\u201C\u201D";
const QUOTED = new RegExp(`^[${QUOTE}]([\\s\\S]*)[${QUOTE}]$`);
const NAME_PREFIX = new RegExp(`^(?:export\\s+)?[A-Za-z_][A-Za-z0-9_]*\\s*=\\s*(?=[${QUOTE}]?postgres)`, "i");

/** Trims a pasted value and drops what often comes with it: one pair of quotes, a leading `NAME=` or `export NAME=`. */
export function cleanPasted(raw: unknown): string {
  const t = String(raw ?? "").trim().replace(NAME_PREFIX, "");
  return t.match(QUOTED)?.[1].trim() ?? t;
}

export interface DbUrlParts {
  /** The cleaned text. */
  text: string;
  scheme: string;
  user: string;
  /** Exactly as typed (null when there is no `:` after the user name). */
  password: string | null;
  /** Everything after the last `@`: server, port, database, options. */
  rest: string;
  /** Lower-case server name. */
  host: string;
}

/** Splits a connection string at its LAST "@" (a password may contain "@"). Null without `postgres(ql)://…@server`. */
export function dbUrlParts(raw: unknown): DbUrlParts | null {
  const text = cleanPasted(raw);
  const m = text.match(/^(postgres(?:ql)?:\/\/)([^:@/]*)(?::([\s\S]*))?@([^@]*)$/i);
  if (!m) return null;
  return { text, scheme: m[1], user: m[2], password: m[3] ?? null, rest: m[4], host: m[4].split(/[:/?#]/)[0].toLowerCase() };
}

const tryUrl = (s: string): URL | null => {
  try {
    return new URL(s);
  } catch {
    return null;
  }
};

const LONE_PERCENT = /%(?![0-9A-Fa-f]{2})/g;
const BREAKS_URL = /[#/?]|%(?![0-9A-Fa-f]{2})/g;

/**
 * Makes a pasted connection string usable without changing what it means: cleans it (cleanPasted)
 * and percent-encodes password characters that would otherwise break it. A `#`, `/` or `?` typed
 * into the password ends the address early (the link then fails to parse, or reads the user name
 * as the server); a `%` that does not start an escape cannot be decoded. A correctly encoded link
 * comes back unchanged.
 */
export function normalizeDbUrl(raw: unknown): string {
  const p = dbUrlParts(raw);
  if (!p) return cleanPasted(raw);
  if (p.password == null) return p.text;
  const u = tryUrl(p.text);
  const broken = !u || u.hostname.toLowerCase() === p.user.toLowerCase();
  const password = p.password.replace(broken ? BREAKS_URL : LONE_PERCENT, (c) => encodeURIComponent(c));
  return `${p.scheme}${p.user}:${password}@${p.rest}`;
}

/** True when the value (after normalizeDbUrl) is a postgres:// or postgresql:// link with a server. */
export function isDbUrl(raw: unknown): boolean {
  const u = tryUrl(normalizeDbUrl(raw));
  return Boolean(u && /^postgres(ql)?:$/.test(u.protocol) && u.hostname);
}

/** Supabase project ref: pooler user `<role>.<ref>` on *.pooler.supabase.com, or server `db.<ref>.supabase.co`. */
export function supabaseProjectRef(raw: unknown): string | null {
  const u = tryUrl(normalizeDbUrl(raw));
  if (!u || !/^postgres(ql)?:$/.test(u.protocol)) return null;
  const host = u.hostname.toLowerCase();
  const direct = host.match(/^db\.([a-z0-9]{20})\.supabase\.co$/);
  if (direct) return direct[1];
  if (!/\.pooler\.supabase\.com$/.test(host)) return null;
  let user = u.username;
  try {
    user = decodeURIComponent(user);
  } catch {}
  return user.match(/^[a-z_]+\.([a-z0-9]{20})$/)?.[1] ?? null;
}

const COPY_AGAIN = "In Supabase, open the project, click Connect, choose Session pooler (Type: URI) and copy that link again.";

/**
 * Why a value is not a usable Supabase connection string, in plain words, for when
 * supabaseProjectRef returns null. Never repeats the password or any text that could be part of it.
 */
export function describeDbUrl(raw: unknown): string {
  const t = cleanPasted(raw);
  if (!t) return "It is empty.";
  if (/^https?:\/\//i.test(t)) return `It is a web address (https://...), not the database link. ${COPY_AGAIN}`;
  if (/^jdbc:/i.test(t)) return `It is the JDBC version of the link. ${COPY_AGAIN}`;
  if (/^psql\s/i.test(t)) return `It is a psql command, not the link. ${COPY_AGAIN}`;
  if (/^[a-z0-9]{20}$/.test(t)) return `It is a project ID, not the database link. ${COPY_AGAIN}`;
  if (/^postgres(ql)?:\/[^/]/i.test(t) || /^postgres(ql)?\/\//i.test(t)) return `Its start is mistyped: it must begin with postgresql:// exactly. ${COPY_AGAIN}`;
  if (!/^postgres(ql)?:\/\//i.test(t)) {
    return /\b(host|server|user id|dbname)\s*=/i.test(t)
      ? `It is in the separate-parameters format. ${COPY_AGAIN}`
      : `It does not start with postgresql://, so it may be only the password or something else. ${COPY_AGAIN}`;
  }
  const p = dbUrlParts(t);
  if (!p) return `It has no @ followed by the server name, so part of the link is missing. ${COPY_AGAIN}`;
  const supabaseHost = /\.supabase\.(co|com)$/.test(p.host);
  if (!supabaseHost) {
    return /supa|pooler/.test(p.host)
      ? `Its server name is mistyped: it should end with .pooler.supabase.com. ${COPY_AGAIN}`
      : `Its server name is not a Supabase address (it should end with .pooler.supabase.com). ${COPY_AGAIN}`;
  }
  if (/\.pooler\.supabase\.com$/.test(p.host)) {
    const user = p.user.trim();
    if (user === "postgres") return `Its user name is "postgres", but for the Session pooler it must be postgres.<project ID>. ${COPY_AGAIN}`;
    if (/^[a-z_]+\.[a-z0-9]{20}$/i.test(user)) return "Its user name has capital letters: it must be all lowercase, postgres.<project ID>.";
    const after = user.split(".")[1] ?? "";
    const shown = /^postgres(\.[a-z0-9]*)?$/i.test(user) ? ` It is "${user}" (${after.length} characters after the dot; a project ID has 20).` : "";
    return `Its user name should be postgres.<project ID>.${shown} ${COPY_AGAIN}`;
  }
  if (/^db\./.test(p.host)) return `Its server name should be db.<project ID>.supabase.co, with the 20-character project ID. ${COPY_AGAIN}`;
  return `Its server name "${p.host}" is not the database (it may be the project's web address). ${COPY_AGAIN}`;
}
