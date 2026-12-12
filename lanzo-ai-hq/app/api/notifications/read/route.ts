import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { MarkReadInput } from "@/backend/validation/inputs";
import { markRead } from "@/backend/notifications/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, MarkReadInput);
    return ok(await getStore().mutate((s) => markRead(s, input)));
  });
}
