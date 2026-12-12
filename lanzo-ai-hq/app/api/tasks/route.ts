import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { CreateTaskInput } from "@/backend/validation/inputs";
import { createTask } from "@/backend/orchestration/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, CreateTaskInput);
    const r = await getStore().mutate((s) => createTask(s, input));
    return ok(r, r.duplicate ? 200 : 201);
  });
}
