import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody, fail } from "@/backend/validation/http";
import { SettingsPatch } from "@/backend/validation/inputs";
import { updateSettings } from "@/backend/orchestration/commands";

export async function PATCH(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, SettingsPatch);
    const r = await getStore().mutate((s) => {
      const next = { ...s.settings, ...input };
      if (next.daily_limit_usd > next.monthly_limit_usd) return null;
      return updateSettings(s, input);
    });
    return r ? ok(r) : fail("Daily limit cannot exceed the monthly limit", 422);
  });
}
