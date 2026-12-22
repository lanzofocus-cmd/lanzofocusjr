import { secretEquals } from "@/lib/auth/password";
import { getStore } from "@/lib/database/store";
import { handle, ok, fail } from "@/backend/validation/http";
import { briefDue } from "@/backend/content/commands";

export const dynamic = "force-dynamic";

/**
 * Wake-up call for the morning brief when no one has the app open: a free scheduler (for
 * example cron-job.org) calls POST /api/brief/tick every 15 minutes with the header
 * `x-cron-token: <HQ_CRON_TOKEN>`. It only sends the brief when it is due, and reveals nothing.
 * Without HQ_CRON_TOKEN set on the server the route does not exist.
 */
export async function POST(req: Request) {
  return handle(
    req,
    async () => {
      const expected = process.env.HQ_CRON_TOKEN ?? "";
      if (expected.length < 24) return fail("Not found", 404);
      const given = req.headers.get("x-cron-token") ?? "";
      if (!secretEquals(given, expected)) return fail("Not found", 404);
      const store = getStore();
      // The store's write hook sends the brief inside this (otherwise empty) write when it is due.
      const due = briefDue(await store.read());
      if (due) await store.mutate(() => null);
      return ok({ sent: due });
    },
    { auth: "public" },
  );
}
