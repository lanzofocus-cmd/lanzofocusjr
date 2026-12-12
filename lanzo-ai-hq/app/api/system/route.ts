import { handle, ok } from "@/backend/validation/http";
import { isSupabaseConfigured } from "@/lib/supabase/config";

export const dynamic = "force-dynamic";

/** Reports which integrations are configured. Booleans only: never returns secret values. */
export async function GET(req: Request) {
  return handle(req, async () =>
    ok({
      supabase: isSupabaseConfigured(),
      supabase_service_role: Boolean(process.env.SUPABASE_SERVICE_ROLE_KEY),
      anthropic: Boolean(process.env.ANTHROPIC_API_KEY),
      phase: 1,
    }),
  );
}
