import { fail, handle, ok, parseBody } from "@/backend/validation/http";
import { LoginInput } from "@/backend/validation/inputs";
import { login } from "@/lib/auth/service";
import { authCtx, clientIp, sessionCookie } from "@/lib/auth/http";
import { rateLimit } from "@/lib/utilities/rate-limit";

export async function POST(req: Request) {
  return handle(
    req,
    async () => {
      if (!rateLimit(`login:${clientIp(req)}`, 10, 60_000)) return fail("Too many attempts. Try again later.", 429);
      const input = await parseBody(req, LoginInput);
      const r = await login(input.password, input.remember ?? false, authCtx(req));
      const res = ok({ stage: r.session.stage });
      res.headers.append("Set-Cookie", sessionCookie(req, r.token, r.session.remember, r.session.expires_at));
      return res;
    },
    { auth: "public" },
  );
}
