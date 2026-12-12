import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { AgentPatch } from "@/backend/validation/inputs";
import { updateAgent } from "@/backend/orchestration/commands";

export async function PATCH(req: Request, ctx: RouteContext<"/api/agents/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    const input = await parseBody(req, AgentPatch);
    return ok(await getStore().mutate((s) => updateAgent(s, id, input)));
  });
}
