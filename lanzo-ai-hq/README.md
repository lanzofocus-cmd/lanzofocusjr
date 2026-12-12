# LANZO AI HQ

The virtual headquarters of an AI-operated content company. You are the CEO: walk the 3D office,
click employees, assign tasks, send instructions, review deliverables, decide approvals and control
spending.

**Status: Phase 1 complete; CEO sign-in and Phase 2 groundwork done.** The office, dashboard
and all management pages work against a local store, behind a server-side CEO sign-in. The AI
workforce engine (delegation, QC review, spending reservations, execution logs) is built and
tested with a stub. **Paid AI execution is off** until the CEO approves Phase 2: tasks are stored
and queued, but no model runs them yet. Records tagged **DEMO** are seeded sample data, not AI
output. See `docs/phase-2-plan.md`.

## Run it

```bash
cd lanzo-ai-hq
npm install
npm run dev
# open http://localhost:3000
```

First sign-in: put the setup password you were given in `.env.local` as
`HQ_BOOTSTRAP_PASSWORD=...` (never in git), sign in at `/login`, choose your own password and
save the recovery codes. The setup password then stops working. Details: `docs/security.md`.
See `docs/setup.md` for tests and every environment variable.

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
| Mobile monitor | `/monitor` |
| Notification center | `/notifications` |
| Sign in | `/login` |

Folders: `app/` pages and API routes · `components/` (3d-office, characters, workstations,
departments, dashboard, employee-panels, ui) · `agents/` role definitions and prompts ·
`backend/` (orchestration commands, execution state machine and budget, permissions, validation,
queue and worker contracts) · `lib/` (database schema/store/client, claude models/client, supabase,
utilities) · `supabase/migrations` · `docs/` · `tests/` (unit, integration, end-to-end).

Read `docs/architecture.md` first.

## Mobile app and notifications

Installable on iPhone/iPad (Add to Home Screen) and desktop. Phones get a monitoring dashboard,
bottom tabs and a 2D office plan with the 3D office on demand. Notifications (bell, notification
center, Web Push when the app is closed) come only from real events. See
`docs/pwa-and-notifications.md`.

## Office controls

- Drag to orbit, right-drag/two fingers to pan, scroll/pinch to zoom.
- Click an employee (or their label, or the roster at the bottom) to fly to them and open their profile.
- Department chips at the top fly the camera to a department.
- **Edit layout**: drag desks, rotate the selected desk, save or reset. Saved to `office_state`.
- Graphics quality (Settings) switches bloom and lighting for slower devices. It is capped per
  device (phone low, tablet medium) with an override in the office toolbar, and the scene also
  downgrades itself when the frame rate drops.

## To proceed to Phase 2

Read `docs/phase-2-plan.md`: the checklist, credentials, migration and worker plans, monthly cost
estimate and recommended order. Nothing there runs, bills, migrates or deploys without your
approval.

Staging (approved): `docs/staging.md` walks through creating the separate staging Supabase
project from an iPhone and running `npm run staging:check | staging:migrate | staging:test |
staging:smoke`. Deployment preparation (Dockerfile, `/api/health`, `npm run predeploy:check`) and
host costs: `docs/deployment.md`. Supabase Auth plan: `docs/supabase-auth-migration.md`.
