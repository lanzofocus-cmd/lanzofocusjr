# Mobile app (PWA) and notifications

## One company, every device
Desktop, iPad and iPhone are just different screens on the same backend. There is one data store
(the local file today, Supabase once `HQ_STORE=supabase` ships), one set of AI employees and one
company account. Devices never get their own database, and the service worker never caches `/api`
responses, so every device always reads live state. The only per-device data is kept in the
browser: whether notifications are on for that device, its push subscription id and its 3D graphics
override.

## Installing
- **iPhone / iPad (Safari):** Share → *Add to Home Screen*. The app opens standalone (no Safari
  bars), with the LANZO icon and a splash screen sized for the device.
- **Desktop Chrome / Edge:** the install icon in the address bar.
- Installing needs HTTPS (or `localhost`). The service worker is registered in production builds
  (`npm run build && npm start`), or in dev with `NEXT_PUBLIC_ENABLE_SW_IN_DEV=1`.

The assets come from `scripts/pwa-assets.mjs`, which renders the SVG icon design with Chromium:
`node scripts/pwa-assets.mjs` writes `public/icons/*`, `public/splash/*` (30 iPhone/iPad
portrait and landscape sizes) and `lib/pwa/splash.json` (the `apple-touch-startup-image` tags).

## Screen sizes
| Device | Home | Navigation | 3D office |
|---|---|---|---|
| Phone | `/monitor` (KPIs, needs-attention with approve/reject, employees, live tasks, spending) | bottom tabs: Monitor, Tasks, Approvals, Office, Alerts | 2D floor plan by default; **Launch 3D office** for the full scene at low quality (no bloom, 1× pixel ratio) |
| Tablet | `/dashboard` | bottom tabs + menu | 3D at medium quality (pixel ratio ≤ 1.5); layout editing available |
| Desktop | `/dashboard` | sidebar | full quality; primary experience |

Quality is the company setting capped by the device (phone → low, tablet → medium, one step lower
on low-power devices), and it drops another step if the frame rate falls. A per-device override sits
in the office toolbar. Without WebGL the office shows the 2D plan only.

## Notifications
**What notifies you** (each only from real events; demo records never notify):

| Category | Fires when | Opens |
|---|---|---|
| Task completed | a task moves to `completed` | `/tasks?task=<id>` |
| Approval required | an employee creates a pending approval | `/approvals?approval=<id>` |
| Employee errors | a task error event is logged, or an employee enters `error` status | the task, or the employee |
| Manager needs attention | the Manager sends the CEO a clarification request, problem report, assistance request or deliverable | the task, or `/communications` |
| Monthly spending | real API spend reaches 80% and 100% of the monthly limit (once each per month) | `/costs` |
| Delivery tests | you press **Send test** | `/notifications` |

**How it works:** every store write fingerprints the state before the change and compares it
after (`backend/notifications/engine.ts`). New notifications are written in the same atomic write,
each with a unique `dedupe_key` (`task-completed:<id>`, `spend:2026-12:80`…), so one event can never
notify twice, whichever API route, worker or retry caused it. After the write, the dispatcher
pushes to subscribed devices using the CEO's per-category preferences, records the outcome on the
notification, and prunes subscriptions the push service reports as gone. A push failure never fails
the action that caused it.

**On a device:** permission is only requested when you press **Enable notifications** (Notification
center or Settings).
- With VAPID keys on the server, the device subscribes to Web Push. Notifications then arrive
  when the browser or app is closed, and the app icon shows the unread count.
- Without keys, the device shows system notifications while the app is open (deduplicated by id).
- On iPhone and iPad, Apple only allows web push for apps added to the Home Screen (iOS / iPadOS
  16.4+). In a Safari tab the app shows install instructions instead of asking for permission.

Clicking a notification focuses the app and opens the related task, approval or page. The link
carries `nid=<id>`, which marks that notification read.

**Push keys:** run `npx web-push generate-vapid-keys` once on your machine and put the values in
`.env.local` (and later in your host's env settings) as `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`
and `VAPID_SUBJECT` (`mailto:you@example.com`).
- The private key stays on the server.
- The browser only ever receives the public key, from `/api/push/config`.
- Subscription endpoints are accepted only for real push services (Apple, Google, Mozilla,
  Microsoft) and are never sent back to browsers.
- Keep the same key pair: changing it invalidates every subscribed device.

**Storage in Supabase:** `supabase/migrations/20261213000000_notifications.sql` adds:
- `notifications` (unique `dedupe_key`, readable by members, only `read_at` updatable by the CEO,
  realtime enabled).
- `push_subscriptions` (no client policies: server only).
- `company_settings.notification_prefs`.

Until the Supabase store is switched on, the same records live in the local store file.

## Limits today
- There is no worker yet (Phase 2), so tasks don't complete, employees don't hit errors and no
  real API spend is recorded. Those notifications start arriving as soon as the worker produces
  the events; nothing is simulated in the meantime.
- Phones away from your computer can only reach the app once it is deployed over HTTPS, which
  needs the Supabase store.
- There is no sign-in yet: anyone who can reach the server can use it. Supabase Auth arrives with
  the Supabase store, and the RLS policies above already assume it.
