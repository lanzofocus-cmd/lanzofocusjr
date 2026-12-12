import { fail, handle, ok, parseBody } from "@/backend/validation/http";
import { ChangePasswordInput } from "@/backend/validation/inputs";
import { changePassword } from "@/lib/auth/service";
import { authCtx, sessionCookie, sessionToken } from "@/lib/auth/http";

/** Set a new password. Returns new single-use recovery codes (shown once). */
export async function POST(req: Request) {
  return handle(
    req,
    async () => {
      const token = sessionToken(req);
      if (!token) return fail("Not signed in", 401);
      const input = await parseBody(req, ChangePasswordInput);
      const r = await changePassword(token, input, authCtx(req));
      const res = ok({ recovery_codes: r.recovery_codes });
      res.headers.append("Set-Cookie", sessionCookie(req, r.token, r.session.remember, r.session.expires_at));
      res.headers.set("Cache-Control", "no-store");
      return res;
    },
    { auth: "any-session" },
  );
}
