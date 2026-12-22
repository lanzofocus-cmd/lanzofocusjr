import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { BriefSettingsInput } from "@/backend/validation/inputs";
import { briefSummary, updateBriefSettings } from "@/backend/content/commands";

/** Preview of today's brief (the same text the notification would carry). */
export async function GET(req: Request) {
  return handle(req, async () => ok(briefSummary(await getStore().read())));
}

/** Morning brief time and time zone. */
export async function PATCH(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, BriefSettingsInput);
    return ok(await getStore().mutate((s) => updateBriefSettings(s, input)));
  });
}
