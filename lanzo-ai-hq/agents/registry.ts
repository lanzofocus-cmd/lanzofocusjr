import { MANAGER } from "./manager";
import { RESEARCHER } from "./researcher";
import { SCRIPTWRITER } from "./scriptwriter";
import { PRODUCER } from "./producer";
import { QUALITY_CONTROL } from "./quality-control";
import { PUBLISHING } from "./publishing";
import { ANALYST } from "./analyst";
import type { AgentDefinition } from "./types";
import type { AgentRole } from "@/lib/database/schema";

/** All built-in roles. Add a new role by creating agents/<role>/index.ts and listing it here. */
export const AGENT_DEFINITIONS: AgentDefinition[] = [MANAGER, RESEARCHER, SCRIPTWRITER, PRODUCER, QUALITY_CONTROL, PUBLISHING, ANALYST];

export function definitionFor(role: AgentRole): AgentDefinition | undefined {
  return AGENT_DEFINITIONS.find((d) => d.role === role);
}
