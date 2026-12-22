import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { VideoInput } from "@/backend/validation/inputs";
import { createVideo } from "@/backend/content/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, VideoInput);
    return ok(await getStore().mutate((s) => createVideo(s, input)), 201);
  });
}
