import { getStore, toSnapshot } from "@/lib/database/store";
import { handle, ok } from "@/backend/validation/http";
import { briefDue } from "@/backend/content/commands";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return handle(req, async () => {
    const store = getStore();
    let s = await store.read();
    // Opening the app after the brief time sends today's brief (once) if no scheduler did.
    if (briefDue(s)) s = await store.mutate((d) => structuredClone(d));
    return ok(toSnapshot(s));
  });
}
