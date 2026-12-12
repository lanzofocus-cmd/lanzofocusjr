import { getStore } from "@/lib/database/store";
import { handle, ok, parseBody } from "@/backend/validation/http";
import { ApprovalDecisionInput } from "@/backend/validation/inputs";
import { decideApproval } from "@/backend/orchestration/commands";

export async function PATCH(req: Request, ctx: RouteContext<"/api/approvals/[id]">) {
  return handle(req, async () => {
    const { id } = await ctx.params;
    const input = await parseBody(req, ApprovalDecisionInput);
    return ok(await getStore().mutate((s) => decideApproval(s, id, input)));
  });
}
