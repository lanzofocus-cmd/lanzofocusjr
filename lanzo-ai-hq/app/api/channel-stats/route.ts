import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { ChannelStatInput } from "@/backend/validation/inputs";
import { addChannelStat } from "@/backend/content/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, ChannelStatInput);
    return ok(await getStore().mutate((s) => addChannelStat(s, input)), 201);
  });
}
