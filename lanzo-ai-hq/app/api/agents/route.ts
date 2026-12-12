import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { CreateAgentInput } from "@/backend/validation/inputs";
import { createAgent } from "@/backend/orchestration/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, CreateAgentInput);
    return ok(await getStore().mutate((s) => createAgent(s, input)), 201);
  });
}
