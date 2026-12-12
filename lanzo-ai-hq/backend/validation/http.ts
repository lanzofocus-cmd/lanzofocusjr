/** Shared helpers for route handlers: parse + validate JSON, map errors to responses. */
import "server-only";
import { ZodError, type ZodType } from "zod";
import { CommandError } from "@/backend/orchestration/commands";
import { InvalidTransitionError } from "@/backend/execution/task-state";
import { rateLimit } from "@/lib/utilities/rate-limit";
import { clientIp, getSession, sameOrigin } from "@/lib/auth/http";
import { AuthError, type SessionInfo } from "@/lib/auth/service";

export type ApiResult<T> = { ok: true; data: T } | { ok: false; error: string; issues?: unknown };

export function ok<T>(data: T, status = 200) {
  return Response.json({ ok: true, data } satisfies ApiResult<T>, { status });
}

export function fail(error: string, status = 400, issues?: unknown) {
  return Response.json({ ok: false, error, issues } satisfies ApiResult<never>, { status });
}

export async function parseBody<T>(req: Request, schema: ZodType<T>): Promise<T> {
  let raw: unknown;
  try {
    raw = await req.json();
  } catch {
    throw new CommandError("Request body must be JSON");
  }
  return schema.parse(raw);
}

export type HandleOptions = {
  /** "session" (default): a fully signed-in CEO session is required.
   *  "any-session": also accepts the password-setup stage. "public": no session needed. */
  auth?: "session" | "any-session" | "public";
};

/**
 * Wrap a handler: authenticate (every route is private unless it opts out), reject
 * cross-site writes, rate limit writes, validate, and convert known errors.
 */
export async function handle(req: Request, fn: (session: SessionInfo | null) => Promise<Response>, opts: HandleOptions = {}): Promise<Response> {
  const mode = opts.auth ?? "session";
  if (req.method !== "GET" && !sameOrigin(req)) return fail("Cross-site request refused", 403);
  let session: SessionInfo | null = null;
  if (mode !== "public") {
    session = await getSession(req);
    if (!session) return fail("Not signed in", 401);
    if (mode === "session" && session.stage !== "full") return fail("Set a new password to continue", 403);
  }
  if (req.method !== "GET") {
    if (!rateLimit(`w:${clientIp(req)}`, 60, 60_000)) return fail("Too many requests. Slow down.", 429);
  }
  try {
    return await fn(session);
  } catch (e) {
    if (e instanceof ZodError) return fail("Invalid input", 422, e.issues);
    if (e instanceof AuthError) {
      const r = fail(e.message, e.status);
      if (e.retryAfterSec) r.headers.set("Retry-After", String(e.retryAfterSec));
      return r;
    }
    if (e instanceof CommandError) return fail(e.message, e.status);
    if (e instanceof InvalidTransitionError) return fail(e.message, 409);
    console.error("[api] unexpected error", e instanceof Error ? e.message : "unknown");
    return fail("Internal error", 500);
  }
}
