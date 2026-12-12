import { fail, handle, ok, parseBody } from "@/backend/validation/http";
import { RecoverInput } from "@/backend/validation/inputs";
import { recoverWithCode } from "@/lib/auth/service";
import { authCtx, clientIp, sessionCookie } from "@/lib/auth/http";
import { rateLimit } from "@/lib/utilities/rate-limit";

/** Reset the password with a single-use recovery code. */
export async function POST(req: Request) {
  return handle(
    req,
    async () => {
      if (!rateLimit(`login:${clientIp(req)}`, 10, 60_000)) return fail("Too many attempts. Try again later.", 429);
      const input = await parseBody(req, RecoverInput);
      const r = await recoverWithCode(input.code, input.new_password, authCtx(req));
      const res = ok({ recovery_codes_remaining: r.recovery_codes_remaining });
      res.headers.append("Set-Cookie", sessionCookie(req, r.token, r.session.remember, r.session.expires_at));
      return res;
    },
    { auth: "public" },
  );
}
