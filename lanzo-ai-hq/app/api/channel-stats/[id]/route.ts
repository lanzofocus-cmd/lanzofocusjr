import { getStore } from "@/lib/database/store";
import { handle, ok } from "@/backend/validation/http";
import { deleteChannelStat } from "@/backend/content/commands";

export async function DELETE(req: Request, ctx: RouteContext<"/api/channel-stats/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    return ok(await getStore().mutate((s) => deleteChannelStat(s, id)));
  });
}
