import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { NotificationPrefsPatch } from "@/backend/validation/inputs";
import { updatePrefs } from "@/backend/notifications/commands";

export async function PATCH(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, NotificationPrefsPatch);
    return ok(await getStore().mutate((s) => updatePrefs(s, input)));
  });
}
