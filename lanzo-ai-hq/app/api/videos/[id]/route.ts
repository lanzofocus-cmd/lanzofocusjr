import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { VideoPatch } from "@/backend/validation/inputs";
import { deleteVideo, updateVideo } from "@/backend/content/commands";

export async function PATCH(req: Request, ctx: RouteContext<"/api/videos/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    const input = await parseBody(req, VideoPatch);
    return ok(await getStore().mutate((s) => updateVideo(s, id, input)));
  });
}

export async function DELETE(req: Request, ctx: RouteContext<"/api/videos/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    return ok(await getStore().mutate((s) => deleteVideo(s, id)));
  });
}
