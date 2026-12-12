import { handle, ok } from "@/backend/validation/http";
import { authStatus, listSessions } from "@/lib/auth/service";
import { getSession } from "@/lib/auth/http";

export const dynamic = "force-dynamic";

/** Who am I? Public, so the login page can tell whether it is signed in. Reveals nothing secret. */
export async function GET(req: Request) {
  return handle(
    req,
    async () => {
      const s = await getSession(req);
      if (!s) return ok({ authenticated: false, stage: null });
      if (s.stage !== "full") return ok({ authenticated: true, stage: s.stage });
      const st = await authStatus();
      return ok({
        authenticated: true,
        stage: s.stage,
        session: { id: s.id, remember: s.remember, expires_at: s.expires_at },
        sessions: await listSessions(),
        recovery_codes_remaining: st.recoveryCodesRemaining,
      });
    },
    { auth: "public" },
  );
}
