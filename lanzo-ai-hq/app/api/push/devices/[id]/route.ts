import { getStore } from "@/lib/database/store";
import { handle, ok } from "@/backend/validation/http";
import { removeSubscription } from "@/backend/notifications/commands";

/** Remove a subscribed device by id (e.g. a lost phone) from any device. */
export async function DELETE(req: Request, ctx: RouteContext<"/api/push/devices/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    return ok(await getStore().mutate((s) => removeSubscription(s, { id })));
  });
}
