/** Cookie and request helpers for authentication. SERVER ONLY. */
import "server-only";
import { validateSession, type SessionInfo } from "./service";

export const COOKIE_SECURE = "__Host-hq_session";
export const COOKIE_PLAIN = "hq_session";

/** HTTPS (directly or behind a TLS-terminating proxy) gets the stricter __Host- cookie. */
export function isSecure(req: Request): boolean {
  if (new URL(req.url).protocol === "https:" || publicOrigin()?.protocol === "https:") return true;
  return process.env.HQ_TRUST_PROXY === "1" && req.headers.get("x-forwarded-proto") === "https";
}

function parseCookies(header: string | null): Record<string, string> {
  const out: Record<string, string> = {};
  for (const part of (header ?? "").split(";")) {
    const i = part.indexOf("=");
    if (i > 0) out[part.slice(0, i).trim()] = decodeURIComponent(part.slice(i + 1).trim());
  }
  return out;
}

export function sessionToken(req: Request): string | null {
  const c = parseCookies(req.headers.get("cookie"));
  return isSecure(req) ? (c[COOKIE_SECURE] ?? null) : (c[COOKIE_PLAIN] ?? null);
}

export function sessionCookie(req: Request, token: string, remember: boolean, expiresAt: string): string {
  const secure = isSecure(req);
  const name = secure ? COOKIE_SECURE : COOKIE_PLAIN;
  const maxAge = remember ? `; Max-Age=${Math.max(0, Math.floor((Date.parse(expiresAt) - Date.now()) / 1000))}` : "";
  return `${name}=${encodeURIComponent(token)}; Path=/; HttpOnly; SameSite=Lax${secure ? "; Secure" : ""}${maxAge}`;
}

export function clearSessionCookie(req: Request): string {
  const secure = isSecure(req);
  return `${secure ? COOKIE_SECURE : COOKIE_PLAIN}=; Path=/; HttpOnly; SameSite=Lax${secure ? "; Secure" : ""}; Max-Age=0`;
}

/**
 * The client address used for lockouts. X-Forwarded-For is only trusted behind a proxy you
 * control (HQ_TRUST_PROXY=1, e.g. Vercel); otherwise every request shares one bucket, which
 * still stops brute force but means lockouts apply to everyone.
 */
export function clientIp(req: Request): string {
  if (process.env.HQ_TRUST_PROXY === "1") {
    const xff = req.headers.get("x-forwarded-for");
    if (xff) return xff.split(",")[0].trim().slice(0, 64);
    const real = req.headers.get("x-real-ip");
    if (real) return real.trim().slice(0, 64);
  }
  return "direct";
}

export const authCtx = (req: Request) => ({ ip: clientIp(req), userAgent: req.headers.get("user-agent") ?? "" });

export async function getSession(req: Request): Promise<SessionInfo | null> {
  return validateSession(sessionToken(req));
}

/**
 * The address people use to open the app, when it differs from what the server sees (a forwarding
 * proxy such as GitHub Codespaces that rewrites Host to localhost). Set HQ_PUBLIC_ORIGIN to it.
 */
export function publicOrigin(): URL | null {
  const v = process.env.HQ_PUBLIC_ORIGIN;
  if (!v) return null;
  try {
    const u = new URL(v);
    return u.protocol === "https:" || u.protocol === "http:" ? u : null;
  } catch {
    return null;
  }
}

/** Base for absolute redirects: the public origin when configured, else the request URL. */
export function redirectBase(req: Request): string {
  return publicOrigin()?.origin ?? req.url;
}

/** Rejects cross-site writes: browsers always send Origin on POST/PATCH/DELETE from pages. */
export function sameOrigin(req: Request): boolean {
  const origin = req.headers.get("origin");
  if (!origin) return true; // non-browser clients (no ambient cookies to abuse)
  const host = (process.env.HQ_TRUST_PROXY === "1" && req.headers.get("x-forwarded-host")) || req.headers.get("host");
  try {
    const o = new URL(origin);
    return o.host === host || o.origin === publicOrigin()?.origin;
  } catch {
    return false;
  }
}
