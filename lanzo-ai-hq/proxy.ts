/**
 * Route protection. Runs on the server (Node.js runtime) before every page and API request
 * except static assets, and checks the session against the server-side session store.
 * API route handlers check again (backend/validation/http.ts `handle`), so a matcher mistake
 * can never expose data.
 */
import { NextResponse, type NextRequest } from "next/server";
import { validateSession } from "@/lib/auth/service";
import { redirectBase, sessionToken } from "@/lib/auth/http";

const PUBLIC_PAGES = new Set(["/login"]);
const PUBLIC_API = new Set(["/api/health", "/api/auth/login", "/api/auth/logout", "/api/auth/recover", "/api/auth/session"]);
const SETUP_API = new Set(["/api/auth/password"]);

export async function proxy(req: NextRequest) {
  const { pathname, search } = req.nextUrl;
  const isApi = pathname.startsWith("/api/");
  if (PUBLIC_API.has(pathname)) return NextResponse.next();

  const session = await validateSession(sessionToken(req));

  if (PUBLIC_PAGES.has(pathname)) {
    // Already signed in: skip the login screen.
    if (session?.stage === "full") return NextResponse.redirect(new URL(safeNext(req.nextUrl.searchParams.get("next")), redirectBase(req)));
    return NextResponse.next();
  }

  if (!session) {
    if (isApi) return NextResponse.json({ ok: false, error: "Not signed in" }, { status: 401 });
    const url = new URL("/login", redirectBase(req));
    if (pathname !== "/") url.searchParams.set("next", pathname + search);
    return NextResponse.redirect(url);
  }

  if (session.stage !== "full") {
    if (isApi && SETUP_API.has(pathname)) return NextResponse.next();
    if (isApi) return NextResponse.json({ ok: false, error: "Set a new password to continue" }, { status: 403 });
    return NextResponse.redirect(new URL("/login", redirectBase(req)));
  }

  const res = NextResponse.next();
  res.headers.set("Cache-Control", "private, no-store");
  return res;
}

/** Only same-site relative paths are allowed as a post-login destination (no open redirects). */
export function safeNext(next: string | null): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\") || next.startsWith("/login")) return "/";
  return next;
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|icons/|splash/|sw\\.js|offline\\.html|manifest\\.webmanifest|favicon\\.ico).*)"],
};
