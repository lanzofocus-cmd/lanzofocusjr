import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { InstructionInput } from "@/backend/validation/inputs";
import { sendInstruction } from "@/backend/orchestration/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, InstructionInput);
    return ok(await getStore().mutate((s) => sendInstruction(s, input)), 201);
  });
}
