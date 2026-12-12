import { describe, expect, it } from "vitest";
import { assertNoSecretsInPublicEnv } from "@/lib/supabase/config";

describe("public env guard", () => {
  it("allows the publishable key and URL", () => {
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_SUPABASE_URL: "https://abcdefghijklmnopqrst.supabase.co", NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "sb_publishable_x" })).not.toThrow();
  });
  it("refuses a secret key in a NEXT_PUBLIC_ variable", () => {
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "sb_secret_x" })).toThrow(/NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY/);
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_SUPABASE_SECRET_KEY: "anything" })).toThrow();
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_ANTHROPIC_API_KEY: "sk-ant-x" })).toThrow();
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_HQ_BOOTSTRAP_PASSWORD: "anything" })).toThrow();
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_ADMIN_PASSWORD: "anything" })).toThrow();
  });
  it("refuses a legacy service_role JWT in a public variable", () => {
    const jwt = ["e30", Buffer.from(JSON.stringify({ role: "service_role" })).toString("base64url"), "sig"].join(".");
    expect(() => assertNoSecretsInPublicEnv({ NEXT_PUBLIC_SUPABASE_ANON_KEY: jwt })).toThrow();
  });
  it("does not echo the secret value in the error", () => {
    try {
      assertNoSecretsInPublicEnv({ NEXT_PUBLIC_X: "sb_secret_topsecretvalue" });
    } catch (e) {
      expect(String(e)).not.toContain("topsecretvalue");
    }
  });
});
