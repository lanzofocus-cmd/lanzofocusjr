import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { OfficePatch } from "@/backend/validation/inputs";
import { updateOffice } from "@/backend/orchestration/commands";
import { DEFAULT_WORKSTATIONS } from "@/lib/database/seed";

export async function PATCH(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, OfficePatch);
    return ok(await getStore().mutate((s) => updateOffice(s, input)));
  });
}

/** Reset layout to defaults (keeps positions of custom employees). */
export async function DELETE(req: Request) {
  return handle(req, async () =>
    ok(await getStore().mutate((s) => updateOffice(s, { workstations: Object.fromEntries(Object.entries(DEFAULT_WORKSTATIONS).filter(([id]) => s.agents.some((a) => a.id === id))) }))),
  );
}
