/**
 * End-to-end smoke test against a running app (default http://localhost:3000, override with HQ_URL).
 * Uses Playwright's Chromium. Run: npm run build && npm start (in another shell), then npm run test:e2e
 * The server must start with a THROWAWAY setup credential and a scratch auth file, never real ones:
 *   HQ_BOOTSTRAP_PASSWORD=e2e-setup-credential-only HQ_AUTH_FILE=/tmp/hq-e2e-auth.json HQ_DATA_FILE=/tmp/hq-e2e.json npm start
 * (delete the scratch auth file before each run: the test sets a password and triggers a lockout).
 * Exercises: every page loads without console errors, the 3D office renders, clicking an employee
 * opens their profile, a task is created/paused/cancelled, an approval is decided, settings save,
 * and the office layout editor persists a moved desk.
 */
import { createRequire } from "node:module";
// Resolves a project-local or globally installed Playwright.
const { chromium } = createRequire(import.meta.url)("playwright");
import assert from "node:assert/strict";

const URL = process.env.HQ_URL ?? "http://localhost:3000";
const SHOTS = process.env.HQ_SHOTS; // optional screenshot dir
// Full Chromium in new headless mode: the headless shell always reports Notification.permission as "denied".
const browser = await chromium.launch({ channel: process.env.HQ_E2E_CHANNEL ?? "chromium", args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
let current = "";
page.on("pageerror", (e) => errors.push(`[${current}] pageerror: ${e.message}`));
page.on("console", (m) => m.type() === "error" && errors.push(`[${current}] console: ${m.text()}`));
// Which URL failed, so a "Failed to load resource" console error can be traced.
const failedUrls = [];
page.on("response", (r) => r.status() >= 400 && failedUrls.push(`[${current}] ${r.status()} ${r.request().method()} ${r.url()}`));
page.on("dialog", (d) => d.accept());
const shot = async (n) => SHOTS && page.screenshot({ path: `${SHOTS}/${n}.png` });
const step = async (name, fn) => {
  current = name;
  process.stdout.write(`- ${name} … `);
  await fn();
  console.log("ok");
};
const BOOTSTRAP = process.env.HQ_E2E_BOOTSTRAP ?? "e2e-setup-credential-only";
const NEW_PASSWORD = "E2E-correct-horse-battery-42";
const ORIGIN = new globalThis.URL(URL).origin;
let cookie = ""; // "hq_session=..." once signed in
const hq = (path, init = {}) => fetch(URL + path, { ...init, headers: { ...(init.headers ?? {}), cookie, origin: ORIGIN } });
const api = async (path) => (await (await hq(path)).json()).data;
const login = (password, remember = false) => hq("/api/auth/login", { method: "POST", headers: { "content-type": "application/json", origin: ORIGIN }, body: JSON.stringify({ password, remember }) });
const sessionOf = (res) => /hq_session=([^;]+)/.exec(res.headers.get("set-cookie") ?? "")?.[1];

try {
  await step("signed out: APIs return 401 and pages redirect to sign-in", async () => {
    assert.equal((await fetch(URL + "/api/state")).status, 401);
    assert.equal((await fetch(URL + "/api/tasks", { method: "POST", headers: { "content-type": "application/json" }, body: "{}" })).status, 401);
    const nav = await fetch(URL + "/dashboard", { redirect: "manual" });
    assert.ok([302, 303, 307, 308].includes(nav.status), `redirect status ${nav.status}`);
    assert.match(nav.headers.get("location"), /\/login\?next=%2Fdashboard/);
    await page.goto(URL + "/settings");
    await page.waitForURL(/\/login\?next=%2Fsettings/);
    await page.getByRole("heading", { name: "Sign in" }).waitFor();
    assert.equal(await page.locator("#password").getAttribute("type"), "password");
    assert.doesNotMatch(await page.locator("body").innerText(), /digit|numeric|number|\bPIN\b/i, "login never hints at the credential format");
    await shot("login-desktop");
    for (const [name, vp] of [["iphone", { width: 390, height: 844 }], ["ipad", { width: 820, height: 1180 }]]) {
      const dc = await browser.newContext({ viewport: vp, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
      const dp = await dc.newPage();
      dp.on("pageerror", (e) => errors.push(`[login ${name}] pageerror: ${e.message}`));
      await dp.goto(URL + "/login");
      await dp.getByRole("heading", { name: "Sign in" }).waitFor();
      assert.ok(await dp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `no horizontal scroll on ${name}`);
      if (SHOTS) await dp.screenshot({ path: `${SHOTS}/login-${name}.png` });
      await dc.close();
    }
  });

  await step("a wrong password is refused with a generic message", async () => {
    await page.locator("#password").fill("definitely-not-it");
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.getByText("Incorrect password.").waitFor();
  });

  await step("setup credential forces a new password, then shows recovery codes once", async () => {
    await page.locator("#password").fill(BOOTSTRAP);
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
    await page.getByRole("heading", { name: "Create your password" }).waitFor();
    const setup = (await ctx.cookies()).find((c) => c.name === "hq_session");
    assert.ok(setup?.httpOnly, "session cookie is HttpOnly");
    assert.equal((await fetch(URL + "/api/state", { headers: { cookie: `hq_session=${setup.value}` } })).status, 403, "setup session cannot read company data");
    await page.locator("#new-password").fill(BOOTSTRAP);
    await page.locator("#confirm-password").fill(BOOTSTRAP);
    const refused = page.waitForResponse((r) => r.url().endsWith("/api/auth/password"));
    await page.getByRole("button", { name: "Save and continue" }).click();
    assert.ok((await refused).status() >= 400, "the setup credential cannot become the password");
    await page.locator("#new-password").fill(NEW_PASSWORD);
    await page.locator("#confirm-password").fill(NEW_PASSWORD);
    await page.getByRole("button", { name: "Save and continue" }).click();
    await page.getByTestId("recovery-codes").waitFor();
    assert.equal(await page.getByTestId("recovery-codes").locator("li").count(), 10);
    await shot("login-recovery-codes");
    const enter = page.getByRole("button", { name: "Enter headquarters" });
    assert.equal(await enter.isDisabled(), true);
    await page.getByLabel("I have saved these codes").check();
    await enter.click();
    await page.waitForURL(/\/settings/);
    cookie = `hq_session=${(await ctx.cookies()).find((c) => c.name === "hq_session").value}`;
    assert.equal((await hq("/api/state")).status, 200);
  });

  await step("the setup credential stops working after the change", async () => {
    assert.equal((await login(BOOTSTRAP)).status, 401);
  });

  await hq("/api/demo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action: "reset" }) });

  for (const p of ["/dashboard", "/monitor", "/notifications", "/employees", "/tasks", "/communications", "/deliverables", "/approvals", "/analytics", "/costs", "/company", "/settings", "/employees/agent-researcher", "/library", "/calendar"]) {
    await step(`page ${p} renders`, async () => {
      await page.goto(URL + p);
      await page.locator("h1").first().waitFor({ timeout: 15000 });
    });
  }

  await step("3D office renders a WebGL canvas", async () => {
    await page.goto(URL + "/office");
    await page.locator("canvas").waitFor({ timeout: 30000 });
    await page.locator("[data-agent-label]").first().waitFor({ timeout: 30000 });
    await page.waitForTimeout(3000);
    await shot("office-overview");
  });

  await step("clicking an employee opens the profile panel", async () => {
    await page.locator('[data-agent-label="agent-scriptwriter"]').click();
    const prof = page.getByTestId("employee-profile");
    await prof.waitFor();
    assert.match(await prof.textContent(), /Quill/);
    await page.waitForTimeout(1800); // camera transition
    await shot("office-profile");
  });

  await step("assign a task from the office profile", async () => {
    await page.getByRole("button", { name: "Assign task" }).click();
    await page.getByPlaceholder("e.g. Research trending discipline hooks").fill("E2E: write three hooks");
    await page.getByRole("button", { name: "Create task" }).click();
    await page.getByText("Task created").waitFor();
    const s = await api("/api/state");
    const t = s.tasks.find((x) => x.title === "E2E: write three hooks");
    assert.ok(t, "task stored");
    assert.equal(t.assigned_agent_id, "agent-scriptwriter");
    assert.equal(t.status, "queued");
  });

  await step("send an instruction", async () => {
    await page.getByLabel("Instruction").fill("E2E instruction: keep hooks under 3 seconds");
    await page.getByRole("button", { name: "Send" }).click();
    await page.getByText("Instruction sent").waitFor();
    const s = await api("/api/state");
    assert.ok(s.messages.some((m) => m.body.startsWith("E2E instruction")));
  });

  await step("roster button focuses another employee", async () => {
    await page.locator('[data-roster="agent-analyst"]').click();
    await page.getByTestId("employee-profile").getByText("Orion").first().waitFor();
  });

  await step("pause and cancel a task on the Tasks page", async () => {
    await page.goto(URL + "/tasks");
    const row = page.locator("tr", { hasText: "E2E: write three hooks" });
    await row.getByRole("button", { name: "Pause" }).click();
    await row.getByText("Paused").waitFor();
    await row.getByRole("button", { name: "Resume" }).click();
    await row.getByRole("button", { name: "Pause" }).waitFor();
    await row.getByRole("button", { name: "Cancel" }).click();
    await page.getByText("Task cancelled").waitFor();
    const t = (await api("/api/state")).tasks.find((x) => x.title === "E2E: write three hooks");
    assert.equal(t.status, "cancelled");
  });

  await step("duplicate submission is rejected by idempotency key", async () => {
    const body = JSON.stringify({ title: "Idem", idempotency_key: "e2e-idem-key-1" });
    const h = { "content-type": "application/json" };
    const [a, b] = await Promise.all([hq("/api/tasks", { method: "POST", headers: h, body }), hq("/api/tasks", { method: "POST", headers: h, body })]);
    const ja = await a.json(), jb = await b.json();
    assert.equal(ja.data.task.id, jb.data.task.id);
    assert.equal((await api("/api/state")).tasks.filter((t) => t.title === "Idem").length, 1);
  });

  await step("invalid input is rejected with 422", async () => {
    const r = await hq("/api/tasks", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ title: "", idempotency_key: "x" }) });
    assert.equal(r.status, 422);
  });

  await step("idea inbox sends an idea to the Manager and the library", async () => {
    await page.goto(URL + "/library");
    await page.getByTestId("idea-button").click();
    await page.getByTestId("idea-text").fill("E2E idea: rest is a skill");
    await page.getByTestId("idea-send").click();
    await page.getByText("E2E idea: rest is a skill").first().waitFor();
    const s = await api("/api/state");
    const v = s.videos.find((x) => x.title === "E2E idea: rest is a skill");
    assert.equal(v.status, "idea");
    assert.equal(s.tasks.find((t) => t.id === v.task_id).assigned_agent_id, "agent-manager");
  });

  await step("tick a video as posted in the library", async () => {
    await page.goto(URL + "/library");
    await page.locator('[data-video="video-demo-2"]').getByTestId("posted-tick").check();
    await page.waitForFunction(async () => (await (await fetch("/api/state")).json()).data.videos.find((v) => v.id === "video-demo-2").status === "posted");
  });

  await step("decide an approval", async () => {
    await page.goto(URL + "/approvals");
    await page.locator('[data-approval="demo-a1"]').getByRole("button", { name: "Reject" }).click();
    await page.getByText("Rejected").first().waitFor();
    const a = (await api("/api/state")).approvals.find((x) => x.id === "demo-a1");
    assert.equal(a.status, "rejected");
  });

  await step("save spending settings", async () => {
    await page.goto(URL + "/settings");
    const wrong = await hq("/api/settings", { method: "PATCH", headers: { "content-type": "application/json" }, body: JSON.stringify({ daily_limit_usd: 7, confirm_password: "wrong-password" }) });
    assert.ok([401, 403].includes(wrong.status), `raise without the password: ${wrong.status}`);
    assert.equal((await api("/api/state")).settings.daily_limit_usd, 5);
    await page.getByLabel("Daily limit $").fill("7");
    await page.getByLabel("Confirm password to raise limits").fill(NEW_PASSWORD);
    await page.getByRole("button", { name: "Save settings" }).click();
    await page.getByText("Settings saved").waitFor();
    assert.equal((await api("/api/state")).settings.daily_limit_usd, 7);
  });

  await step("office layout editor persists a moved desk", async () => {
    await page.goto(URL + "/office");
    await page.locator("[data-agent-label]").first().waitFor({ timeout: 30000 });
    const before = (await api("/api/state")).office.workstations["agent-producer"];
    await page.getByRole("button", { name: "Edit layout" }).click();
    await page.waitForTimeout(1500);
    const pt = await page.evaluate(() => window.__HQ_OFFICE__?.projectDesk("agent-producer"));
    assert.ok(pt, "desk projection available");
    await page.mouse.move(pt.x, pt.y);
    await page.mouse.down();
    for (let i = 1; i <= 10; i++) await page.mouse.move(pt.x - i * 12, pt.y + i * 4);
    await page.mouse.up();
    await shot("office-edit");
    await page.getByRole("button", { name: "Save layout" }).click();
    await page.getByText("Office layout saved").waitFor();
    const after = (await api("/api/state")).office.workstations["agent-producer"];
    assert.ok(after.x !== before.x || after.z !== before.z, `desk moved (${before.x},${before.z}) -> (${after.x},${after.z})`);
  });

  await step("PWA: manifest, icons, splash screens and service worker headers", async () => {
    const man = await (await fetch(URL + "/manifest.webmanifest")).json();
    assert.equal(man.display, "standalone");
    assert.equal(man.name, "LANZO AI HQ");
    assert.ok(man.icons.some((i) => i.purpose === "maskable"));
    for (const i of man.icons) assert.equal((await fetch(URL + i.src)).status, 200, i.src);
    await page.goto(URL + "/dashboard");
    const splash = await page.locator('link[rel="apple-touch-startup-image"]').evaluateAll((ls) => ls.map((l) => l.getAttribute("href")));
    assert.ok(splash.length >= 20, `splash links: ${splash.length}`);
    for (const h of splash.slice(0, 3)) assert.equal((await fetch(URL + h)).status, 200, h);
    assert.equal(await page.locator('link[rel="apple-touch-icon"]').count(), 1);
    assert.equal(await page.locator('meta[name="mobile-web-app-capable"], meta[name="apple-mobile-web-app-capable"]').count() >= 1, true);
    const sw = await fetch(URL + "/sw.js");
    assert.equal(sw.status, 200);
    assert.match(sw.headers.get("cache-control"), /no-store/);
  });

  // A fresh browser profile: counts permission prompts and records shown system notifications.
  const nctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
  const signedIn = (await ctx.cookies()).filter((c) => c.name === "hq_session");
  await nctx.addCookies(signedIn);
  await nctx.grantPermissions(["notifications"], { origin: URL });
  await nctx.addInitScript(() => {
    window.__permissionRequests = 0;
    const orig = Notification.requestPermission.bind(Notification);
    Notification.requestPermission = (...a) => {
      window.__permissionRequests++;
      return orig(...a);
    };
  });
  const np = await nctx.newPage();
  np.on("pageerror", (e) => errors.push(`[${current}] pageerror: ${e.message}`));
  np.on("console", (m) => m.type() === "error" && errors.push(`[${current}] console: ${m.text()}`));
  const swNotifications = () => np.evaluate(async () => (await (await navigator.serviceWorker.ready).getNotifications()).map((n) => ({ title: n.title, tag: n.tag, url: n.data?.url })));

  await step("notification permission is never requested before the CEO enables it", async () => {
    for (const p of ["/dashboard", "/monitor", "/notifications"]) {
      await np.goto(URL + p);
      await np.locator("h1").first().waitFor();
    }
    await np.waitForTimeout(1000);
    assert.equal(await np.evaluate(() => window.__permissionRequests), 0);
    await np.evaluate(() => navigator.serviceWorker.ready);
  });

  await step("enable notifications on this device (no VAPID keys -> in-app browser notifications)", async () => {
    await np.getByTestId("enable-notifications").click();
    await np.getByText("On while the app is open").first().waitFor();
    // At most one request, and only from this click (none if the browser already granted it).
    assert.ok((await np.evaluate(() => window.__permissionRequests)) <= 1);
    assert.equal(await np.evaluate(() => localStorage.getItem("hq.notify.mode")), "local");
  });

  let testId;
  await step("a real event (CEO-requested delivery test) notifies once and counts as unread", async () => {
    const unreadBefore = (await api("/api/state")).notifications.filter((n) => !n.read_at).length;
    await np.getByRole("button", { name: "Send test" }).click();
    await np.getByText(/Test stored in the notification center|Test sent/).waitFor();
    const s = await api("/api/state");
    const n = s.notifications.find((x) => x.category === "delivery_test" && !x.read_at);
    assert.ok(n, "stored in history");
    testId = n.id;
    assert.equal(n.push.skipped_reason, "push not configured on server");
    assert.equal(s.notifications.filter((x) => !x.read_at).length, unreadBefore + 1);
    await np.getByTestId("bell-count").waitFor();
    // The system notification is shown by the service worker, tagged with the notification id.
    let shown = [];
    for (let i = 0; i < 20 && !shown.some((x) => x.tag === testId); i++) {
      await np.waitForTimeout(300);
      shown = await swNotifications();
    }
    assert.ok(shown.some((x) => x.tag === testId && x.url.includes(`nid=${testId}`)), "system notification shown");
    // Reloading never shows it again.
    await np.reload();
    await np.locator("h1").first().waitFor();
    await np.waitForTimeout(1500);
    const seen = await np.evaluate(() => JSON.parse(localStorage.getItem("hq.notify.seen") ?? "[]"));
    assert.equal(seen.filter((x) => x === testId).length, 1);
    if (SHOTS) await np.screenshot({ path: `${SHOTS}/notifications-desktop.png` });
  });

  await step("notification bell lists it; clicking marks it read and opens its page", async () => {
    await np.goto(URL + "/dashboard");
    await np.getByTestId("bell").click();
    if (SHOTS) await np.screenshot({ path: `${SHOTS}/bell-panel.png` });
    await np.locator(`[data-notification="${testId}"]`).first().click();
    await np.waitForURL(/\/notifications/);
    const n = (await api("/api/state")).notifications.find((x) => x.id === testId);
    assert.ok(n.read_at, "marked read");
  });

  await step("opening a notification link with nid marks it read", async () => {
    await np.getByRole("button", { name: "Send test" }).click();
    await np.getByText(/Test stored/).waitFor();
    const n = (await api("/api/state")).notifications.find((x) => x.category === "delivery_test" && !x.read_at);
    await np.goto(URL + `/notifications?nid=${n.id}`);
    for (let i = 0; i < 20; i++) {
      if ((await api("/api/state")).notifications.find((x) => x.id === n.id).read_at) break;
      await np.waitForTimeout(250);
    }
    assert.ok((await api("/api/state")).notifications.find((x) => x.id === n.id).read_at);
    assert.ok(!np.url().includes("nid="), "nid removed from the address bar");
  });

  await step("category preferences save to the company account", async () => {
    await np.getByRole("switch", { name: "Monthly spending" }).first().click();
    for (let i = 0; i < 20 && (await api("/api/state")).settings.notification_prefs.spending !== false; i++) await np.waitForTimeout(200);
    assert.equal((await api("/api/state")).settings.notification_prefs.spending, false);
    await np.getByRole("switch", { name: "Monthly spending" }).first().click();
    for (let i = 0; i < 20 && (await api("/api/state")).settings.notification_prefs.spending !== true; i++) await np.waitForTimeout(200);
  });

  await step("service worker shows a delivered Web Push message", async () => {
    const cdp = await nctx.newCDPSession(np);
    const regs = [];
    cdp.on("ServiceWorker.workerRegistrationUpdated", (e) => regs.push(...e.registrations));
    await cdp.send("ServiceWorker.enable");
    for (let i = 0; i < 20 && !regs.length; i++) await np.waitForTimeout(200);
    const reg = regs.find((r) => !r.isDeleted);
    assert.ok(reg, "service worker registered");
    const data = JSON.stringify({ id: "ntf_e2e_push", title: "Approval required", body: "Push path check", url: "/approvals?approval=demo-a1&nid=ntf_e2e_push", category: "approval_required", badge: 1 });
    await cdp.send("ServiceWorker.deliverPushMessage", { origin: new globalThis.URL(URL).origin, registrationId: reg.registrationId, data });
    let shown = [];
    for (let i = 0; i < 20 && !shown.some((x) => x.tag === "ntf_e2e_push"); i++) {
      await np.waitForTimeout(250);
      shown = await swNotifications();
    }
    const n = shown.find((x) => x.tag === "ntf_e2e_push");
    assert.ok(n, "push displayed");
    assert.equal(n.title, "Approval required");
    assert.equal(n.url, "/approvals?approval=demo-a1&nid=ntf_e2e_push");
  });

  await step("deep links open the task and highlight the approval", async () => {
    const t = (await api("/api/state")).tasks[0];
    await np.goto(URL + `/tasks?task=${t.id}`);
    await np.getByRole("dialog").getByText(t.title).first().waitFor();
    const a = (await api("/api/state")).approvals[0];
    await np.goto(URL + `/approvals?approval=${a.id}`);
    await np.locator(`[data-approval="${a.id}"][data-highlight="true"]`).waitFor();
  });

  await step("offline navigation falls back to the offline page", async () => {
    await nctx.setOffline(true);
    await np.goto(URL + "/company?offline-check=1").catch(() => {});
    await np.getByText("YOU ARE OFFLINE").waitFor({ timeout: 10000 });
    await nctx.setOffline(false);
  });
  await nctx.close();

  // iPhone (not installed): Monitor first, bottom tabs, 2D plan with 3D on demand, install guidance for push.
  const iphone = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 3,
    isMobile: true,
    hasTouch: true,
    userAgent: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
  });
  await iphone.addCookies(signedIn);
  await iphone.addInitScript(() => {
    window.__permissionRequests = 0;
    if ("Notification" in window) Notification.requestPermission = async () => (window.__permissionRequests++, "default");
  });
  const m = await iphone.newPage();
  m.on("pageerror", (e) => errors.push(`[${current}] pageerror: ${e.message}`));
  m.on("console", (x) => x.type() === "error" && errors.push(`[${current}] console: ${x.text()}`));

  await step("phone: / opens the Monitor with the bottom tab bar", async () => {
    await m.goto(URL + "/");
    await m.waitForURL(/\/monitor/);
    await m.getByTestId("monitor").waitFor();
    await m.getByTestId("tabbar").waitFor();
    assert.ok(await m.locator("[data-monitor-agent]").count() >= 7);
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/monitor-iphone.png`, fullPage: true });
    await m.getByTestId("tabbar").getByRole("link", { name: /Approvals/ }).click();
    await m.waitForURL(/\/approvals/);
    await m.getByTestId("tabbar").getByRole("link", { name: /Tasks/ }).click();
    await m.getByTestId("task-cards").waitFor();
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/tasks-iphone.png` });
  });

  await step("phone: office opens on the 2D plan and launches the 3D office on demand", async () => {
    await m.goto(URL + "/office");
    await m.getByTestId("floor-plan").waitFor();
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/office-plan-iphone.png` });
    await m.getByTestId("toggle-3d").click();
    await m.locator("canvas").waitFor({ timeout: 30000 });
    assert.equal(await m.getByTestId("office").getAttribute("data-quality"), "low");
    await m.waitForTimeout(2500);
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/office-3d-iphone.png` });
  });

  await step("phone: push needs Add to Home Screen; no permission prompt in a Safari tab", async () => {
    await m.goto(URL + "/notifications");
    await m.getByTestId("ios-install-hint").first().waitFor();
    await m.getByTestId("enable-notifications").first().click();
    await m.getByText(/add LANZO AI HQ to your Home Screen first/).first().waitFor();
    assert.equal(await m.evaluate(() => window.__permissionRequests), 0);
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/notifications-iphone.png`, fullPage: true });
  });
  await iphone.close();

  await step("iPad: dashboard with tabs, 3D office at medium quality", async () => {
    const ipad = await browser.newContext({
      viewport: { width: 820, height: 1180 },
      isMobile: true,
      hasTouch: true,
      userAgent: "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
    });
    await ipad.addCookies(signedIn);
    // This CI container has 4 cores, which the app treats as low-power; report a real iPad's 8.
    await ipad.addInitScript(() => Object.defineProperty(navigator, "hardwareConcurrency", { get: () => 8 }));
    const t = await ipad.newPage();
    t.on("pageerror", (e) => errors.push(`[${current}] pageerror: ${e.message}`));
    await t.goto(URL + "/");
    await t.waitForURL(/\/dashboard/);
    await t.getByTestId("tabbar").waitFor();
    await t.goto(URL + "/office");
    await t.locator("canvas").waitFor({ timeout: 30000 });
    assert.equal(await t.getByTestId("office").getAttribute("data-quality"), "medium");
    await t.waitForTimeout(2500);
    if (SHOTS) await t.screenshot({ path: `${SHOTS}/office-ipad.png` });
    await ipad.close();
  });

  await hq("/api/demo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action: "reset" }) });

  await step("signing out ends the session on the server", async () => {
    const c = sessionOf(await login(NEW_PASSWORD));
    assert.ok(c, "second session issued");
    assert.equal((await fetch(URL + "/api/state", { headers: { cookie: `hq_session=${c}` } })).status, 200);
    await fetch(URL + "/api/auth/logout", { method: "POST", headers: { cookie: `hq_session=${c}`, origin: ORIGIN, "content-type": "application/json" }, body: "{}" });
    assert.equal((await fetch(URL + "/api/state", { headers: { cookie: `hq_session=${c}` } })).status, 401);
  });

  await step("repeated wrong passwords lock sign-in temporarily (existing sessions unaffected)", async () => {
    let last;
    for (let i = 0; i < 6; i++) last = await login(`wrong-${i}-password`);
    assert.equal(last.status, 429);
    assert.ok(Number(last.headers.get("retry-after")) > 0);
    assert.equal((await login(NEW_PASSWORD)).status, 429, "even the right password waits out the lock");
    assert.equal((await hq("/api/state")).status, 200);
  });

  await step("the Sign out button returns to the sign-in screen", async () => {
    await page.goto(URL + "/dashboard");
    await page.getByTestId("sign-out").first().click();
    await page.waitForURL(/\/login/);
    assert.equal((await hq("/api/state")).status, 401);
  });

  // Expected: the browser logs the deliberately refused requests (wrong password 401, setup credential reused 422).
  const expectedRefusal = /^\[(a wrong password|setup credential)[^\]]*\] console: Failed to load resource: the server responded with a status of (401|422)/;
  const real = errors.filter((e) => !/WebGL|GPU stall|swiftshader/i.test(e) && !/^\[offline[^\]]*\] console: Failed to load resource: net::ERR_INTERNET_DISCONNECTED/.test(e) && !expectedRefusal.test(e));
  assert.deepEqual(real, [], "no console errors");
  console.log("\nAll end-to-end checks passed.");
} catch (e) {
  console.error("\nFAILED:", e.message);
  if (errors.length) console.error("Console errors:", errors);
  if (failedUrls.length) console.error("Failed requests:", failedUrls);
  process.exitCode = 1;
} finally {
  await browser.close();
}
