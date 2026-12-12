import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { CreateDepartmentInput } from "@/backend/validation/inputs";
import { createDepartment } from "@/backend/orchestration/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, CreateDepartmentInput);
    return ok(await getStore().mutate((s) => createDepartment(s, input)), 201);
  });
}
