import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { IdeaInput } from "@/backend/validation/inputs";
import { submitIdea } from "@/backend/content/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, IdeaInput);
    const r = await getStore().mutate((s) => submitIdea(s, input));
    return ok(r.video, r.duplicate ? 200 : 201);
  });
}
