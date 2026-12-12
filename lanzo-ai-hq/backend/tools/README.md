# Agent tools (Phase 2)

Tool definitions and permissions live in `backend/permissions/policy.ts` (`TOOLS`,
`ROLE_TOOL_CEILING`). Each tool will get a handler here that validates its input with Zod,
writes to the database through the service-role client, and returns a structured result.
All tools are currently `implemented: false` and shown as "PHASE 2" in employee profiles.
