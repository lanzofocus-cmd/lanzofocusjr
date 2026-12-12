import { handle, ok } from "@/backend/validation/http";
import { isSupabaseConfigured, selectedStore, supabaseEnvReport } from "@/lib/supabase/config";

export const dynamic = "force-dynamic";

/** Reports which integrations are configured. Booleans only: never returns secret values. */
export async function GET(req: Request) {
  return handle(req, async () =>
    ok({
      supabase: isSupabaseConfigured(),
      supabase_secret: Boolean(process.env.SUPABASE_SECRET_KEY),
      supabase_env: supabaseEnvReport(),
      store: selectedStore(),
      anthropic: Boolean(process.env.ANTHROPIC_API_KEY),
      phase: 1,
    }),
  );
}
