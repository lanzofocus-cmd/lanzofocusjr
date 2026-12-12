import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { clearDemoData } from "@/backend/orchestration/commands";
import { z } from "zod";

const Input = z.object({ action: z.enum(["clear", "reset"]) }).strict();

/** clear: delete all demo records. reset: restore the initial seed (wipes everything). */
export async function POST(req: Request) {
  return handle(req, async () => {
    const { action } = await parseBody(req, Input);
    if (action === "reset") await getStore().reset();
    else await getStore().mutate((s) => clearDemoData(s));
    return ok({ action });
  });
}
