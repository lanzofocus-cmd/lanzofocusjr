import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { TaskActionInput } from "@/backend/validation/inputs";
import { taskAction } from "@/backend/orchestration/commands";

export async function PATCH(req: Request, ctx: RouteContext<"/api/tasks/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    const input = await parseBody(req, TaskActionInput);
    return ok(await getStore().mutate((s) => taskAction(s, id, input)));
  });
}
