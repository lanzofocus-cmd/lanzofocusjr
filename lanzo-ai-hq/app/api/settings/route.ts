import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody, fail } from "@/backend/validation/http";
import { SettingsPatch } from "@/backend/validation/inputs";
import { updateSettings } from "@/backend/orchestration/commands";
import { wideningChanges } from "@/backend/execution/budget-guard";
import { confirmPassword } from "@/lib/auth/service";
import { authCtx } from "@/lib/auth/http";

export async function PATCH(req: Request) {
  return handle(req, async () => {
    const { confirm_password, ...input } = await parseBody(req, SettingsPatch);
    const store = getStore();
    // Raising a limit (or resuming spending) needs the CEO's password, checked before the write.
    const widening = wideningChanges((await store.read()).settings, input);
    if (widening.length) {
      if (!confirm_password) return fail(`Confirm with your password to change: ${widening.join(", ")}`, 403);
      if (!(await confirmPassword(confirm_password, authCtx(req)))) return fail("Password is incorrect", 403);
    }
    const r = await store.mutate((s) => {
      // Re-check against the state inside the write, in case it changed meanwhile.
      if (wideningChanges(s.settings, input).some((w) => !widening.includes(w))) return "stale" as const;
      const next = { ...s.settings, ...input };
      if (next.daily_limit_usd > next.monthly_limit_usd) return null;
      return updateSettings(s, input);
    });
    if (r === "stale") return fail("Settings changed meanwhile. Reload and try again.", 409);
    return r ? ok(r) : fail("Daily limit cannot exceed the monthly limit", 422);
  });
}
