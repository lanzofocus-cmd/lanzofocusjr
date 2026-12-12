# LANZO AI HQ

The virtual headquarters of an AI-operated content company. You are the CEO: walk the 3D office,
click employees, assign tasks, send instructions, review deliverables, decide approvals and control
spending.

**Status: Phase 1 (virtual headquarters) complete.** The office, dashboard and all management pages
work against a local store. AI execution (Claude API, workers, Supabase) is Phase 2: tasks you create
are stored and queued, but nothing executes them yet, and the UI says so. Records tagged **DEMO** are
seeded sample data, not AI output.

## Run it

```bash
cd lanzo-ai-hq
npm install
npm run dev
# open http://localhost:3000
```

No credentials are needed for Phase 1. See `docs/setup.md` for tests, `.env.example` for later phases.

## What's inside

| Page | Path |
|---|---|
| Dashboard | `/dashboard` |
| Virtual 3D office | `/office` |
| Employee directory / profiles | `/employees`, `/employees/[id]` |
| Task management | `/tasks` |
| Communication center | `/communications` |
| Deliverables | `/deliverables` |
| Approval center | `/approvals` |
| Analytics | `/analytics` |
| API usage & costs | `/costs` |
| Company management | `/company` |
| Settings | `/settings` |

Folders: `app/` pages and API routes · `components/` (3d-office, characters, workstations,
departments, dashboard, employee-panels, ui) · `agents/` role definitions and prompts ·
`backend/` (orchestration commands, execution state machine and budget, permissions, validation,
queue and worker contracts) · `lib/` (database schema/store/client, claude models/client, supabase,
utilities) · `supabase/migrations` · `docs/` · `tests/` (unit, integration, end-to-end).

Read `docs/architecture.md` first.

## Office controls

- Drag to orbit, right-drag/two fingers to pan, scroll/pinch to zoom.
- Click an employee (or their label, or the roster at the bottom) to fly to them and open their profile.
- Department chips at the top fly the camera to a department.
- **Edit layout**: drag desks, rotate the selected desk, save or reset. Saved to `office_state`.
- Graphics quality (Settings) switches bloom and lighting for slower devices; the scene also
  downgrades itself when the frame rate drops.

## To proceed to Phase 2

1. A Supabase project: URL, anon key, service-role key. Apply `supabase/migrations`.
2. An Anthropic API key for the worker (`ANTHROPIC_API_KEY`).
3. A host for a persistent worker process (Fly.io, Railway or Render).
4. Decide initial spending limits (defaults: $5/day, $50/month, $1/task).
