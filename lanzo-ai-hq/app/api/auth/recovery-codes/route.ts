import { handle, ok, parseBody } from "@/backend/validation/http";
import { ConfirmPasswordInput } from "@/backend/validation/inputs";
import { regenerateRecoveryCodes } from "@/lib/auth/service";
import { authCtx } from "@/lib/auth/http";

/** Replace all recovery codes (old ones stop working). Requires the current password. */
export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, ConfirmPasswordInput);
    const codes = await regenerateRecoveryCodes(input.password, authCtx(req));
    const res = ok({ recovery_codes: codes }, 201);
    res.headers.set("Cache-Control", "no-store");
    return res;
  });
}
