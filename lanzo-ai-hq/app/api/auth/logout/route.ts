import { handle, ok, parseBody } from "@/backend/validation/http";
import { LogoutInput } from "@/backend/validation/inputs";
import { logout } from "@/lib/auth/service";
import { clearSessionCookie, sessionToken } from "@/lib/auth/http";

/** Sign out this device, or every device with { all: true }. */
export async function POST(req: Request) {
  return handle(
    req,
    async () => {
      const input = req.headers.get("content-length") === "0" ? {} : await parseBody(req, LogoutInput).catch(() => ({}) as { all?: boolean });
      const token = sessionToken(req);
      const r = token ? await logout(token, !!input.all) : { revoked: 0 };
      const res = ok(r);
      res.headers.append("Set-Cookie", clearSessionCookie(req));
      return res;
    },
    { auth: "public" },
  );
}
