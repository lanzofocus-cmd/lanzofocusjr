import { describe, expect, it } from "vitest";
import { checkTool, diffTools, ROLE_TOOL_CEILING, TOOLS } from "@/backend/permissions/policy";
import { AGENT_DEFINITIONS } from "@/agents/registry";

describe("permission policy", () => {
  it("every built-in agent only has tools within its role ceiling", () => {
    for (const d of AGENT_DEFINITIONS) for (const t of d.tools) expect(ROLE_TOOL_CEILING[d.role]).toContain(t);
  });
  it("every tool in a ceiling exists", () => {
    for (const tools of Object.values(ROLE_TOOL_CEILING)) for (const t of tools) expect(TOOLS[t]).toBeDefined();
  });
  it("blocks tools outside the role", () => {
    expect(checkTool("scriptwriter", ["write_script"], "publish_external")).toMatchObject({ allowed: false });
    expect(checkTool("researcher", ["web_search"], "delete_files")).toMatchObject({ allowed: false });
  });
  it("blocks role tools the CEO has disabled", () => {
    expect(checkTool("researcher", ["save_research"], "web_search")).toMatchObject({ allowed: false });
  });
  it("publishing requires approval", () => {
    expect(checkTool("publishing", ["publish_external"], "publish_external")).toEqual({ allowed: true, needsApproval: true });
  });
  it("detects widening", () => {
    expect(diffTools(["a"], ["a", "b"]).widens).toBe(true);
    expect(diffTools(["a", "b"], ["a"]).widens).toBe(false);
  });
});
