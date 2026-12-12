import { getStore } from "@/lib/database/store";
import { handle, ok } from "@/backend/validation/http";
import { createDeliveryTest } from "@/backend/notifications/commands";

export async function POST(req: Request) {
  return handle(req, async () => {
    const store = getStore();
    const n = await store.mutate((s) => createDeliveryTest(s));
    // Delivery runs inside mutate; read back the recorded push outcome.
    const after = (await store.read()).notifications.find((x) => x.id === n.id);
    return ok(after ?? n, 201);
  });
}
