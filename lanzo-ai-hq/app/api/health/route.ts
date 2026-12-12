import { NextResponse } from "next/server";
import { executionGate } from "@/backend/workers/gate";
import { selectedStore } from "@/lib/supabase/config";

export const dynamic = "force-dynamic";

/**
 * Public liveness check for the hosting platform. Reveals nothing beyond "up or not":
 * no versions, no configuration, no data. When the Postgres store is selected it also
 * confirms the database answers (a failure returns 503 without the error text).
 */
export async function GET() {
  let database = "not used";
  if (selectedStore() === "supabase") {
    try {
      const { getPool } = await import("@/lib/database/pg");
      await getPool().query("select 1");
      database = "ok";
    } catch {
      return NextResponse.json({ ok: false, database: "unreachable" }, { status: 503, headers: { "Cache-Control": "no-store" } });
    }
  }
  return NextResponse.json(
    { ok: true, database, ai_execution: executionGate().enabled ? "enabled" : "disabled" },
    { headers: { "Cache-Control": "no-store" } },
  );
}
