import { getStore, toSnapshot } from "@/lib/database/store";
import { handle, ok } from "@/backend/validation/http";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return handle(req, async () => ok(toSnapshot(await getStore().read())));
}
