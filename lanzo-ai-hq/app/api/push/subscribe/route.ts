import { getStore } from "@/lib/database/store";
import { fail, handle, ok, parseBody } from "@/backend/validation/http";
import { PushSubscribeInput, PushUnsubscribeInput } from "@/backend/validation/inputs";
import { addSubscription, removeSubscription } from "@/backend/notifications/commands";
import { isAllowedEndpoint, pushConfig } from "@/backend/notifications/push";

export async function POST(req: Request) {
  return handle(req, async () => {
    if (!pushConfig().configured) return fail("Push is not configured on the server", 503);
    const input = await parseBody(req, PushSubscribeInput);
    if (!isAllowedEndpoint(input.subscription.endpoint)) return fail("Unrecognised push service", 422);
    return ok(await getStore().mutate((s) => addSubscription(s, input)), 201);
  });
}

export async function DELETE(req: Request) {
  return handle(req, async () => {
    const input = await parseBody(req, PushUnsubscribeInput);
    return ok(await getStore().mutate((s) => removeSubscription(s, { endpoint: input.endpoint })));
  });
}
