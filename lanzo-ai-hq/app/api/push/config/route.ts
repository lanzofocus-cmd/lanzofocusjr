import { handle, ok } from "@/backend/validation/http";
import { pushConfig } from "@/backend/notifications/push";

export const dynamic = "force-dynamic";

/** The VAPID PUBLIC key is public by design (browsers need it to subscribe). The private key never leaves the server. */
export async function GET(req: Request) {
  return handle(req, async () => {
    const c = pushConfig();
    return ok({ configured: c.configured, publicKey: c.configured ? c.publicKey : null });
  });
}
