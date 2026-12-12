/** Shared helpers for route handlers: parse + validate JSON, map errors to responses. */
import "server-only";
import { ZodError, type ZodType } from "zod";
import { CommandError } from "@/backend/orchestration/commands";
import { InvalidTransitionError } from "@/backend/execution/task-state";
import { rateLimit } from "@/lib/utilities/rate-limit";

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

/** Wrap a handler: rate limit writes, validate, and convert known errors. */
export async function handle(req: Request, fn: () => Promise<Response>): Promise<Response> {
  if (req.method !== "GET") {
    const key = req.headers.get("x-forwarded-for") ?? "local";
    if (!rateLimit(key, 60, 60_000)) return fail("Too many requests. Slow down.", 429);
  }
  try {
    return await fn();
  } catch (e) {
    if (e instanceof ZodError) return fail("Invalid input", 422, e.issues);
    if (e instanceof CommandError) return fail(e.message, e.status);
    if (e instanceof InvalidTransitionError) return fail(e.message, 409);
    console.error("[api] unexpected error", e);
    return fail("Internal error", 500);
  }
}
