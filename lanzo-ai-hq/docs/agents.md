# Agents

Each role is defined in `agents/<role>/index.ts` (name, title, department, personality,
responsibilities, tools, model tier, system prompt) and registered in `agents/registry.ts`.
`agents/types.ts` holds `COMPANY_RULES`, appended to every system prompt (no fake claims,
no external actions without approval, stay within budget).

| Employee | Role | Department | Tools (ceiling) |
|---|---|---|---|
| Atlas | CEO Assistant / Manager | Command Center | delegate_task, send_message, read_task_board, request_ceo_approval, save_memory |
| Nova | Researcher | Research & Intelligence | web_search, web_fetch, save_research, send_message, save_memory |
| Quill | Scriptwriter | Creative Studio | write_script, send_message, save_memory |
| Vega | Producer | Production Bay | organize_assets, write_production_plan, send_message, save_memory |
| Sentinel | Quality Control | Quality & Publishing | review_deliverable, send_message, save_memory |
| Echo | Publishing Manager | Quality & Publishing | prepare_captions, publish_external (approval), request_ceo_approval, send_message, save_memory |
| Orion | Analyst | Research & Intelligence | read_analytics, write_report, send_message, save_memory |

- `ROLE_TOOL_CEILING` is the maximum per role. The CEO can narrow an employee's tools directly;
  widening creates a `permission_change` approval.
- Tools with `requiresApproval` (publish_external, delete_files) never execute directly.
- Custom employees (Company page) get role `custom` with `send_message` and `save_memory`.
- Model tiers: deep = `claude-opus-5-5`, balanced = `claude-sonnet-5-5`, fast = `claude-haiku-5-5`;
  `pickModel()` upgrades complex tasks and downgrades simple ones (`lib/claude/models.ts`).

## Adding a role
1. Create `agents/<role>/index.ts` exporting an `AgentDefinition`.
2. Add the role to `AgentRole` in `lib/database/schema.ts`, the SQL enum, and `ROLE_TOOL_CEILING`.
3. Register it in `agents/registry.ts`, give it a desk in `DEFAULT_WORKSTATIONS` (or let
   `createAgent` place it).
