/**
 * End-to-end smoke test against a running app (default http://localhost:3000, override with HQ_URL).
 * Uses Playwright's Chromium. Run: npm run build && npm start (in another shell), then npm run test:e2e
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
const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await ctx.newPage();
const errors = [];
let current = "";
page.on("pageerror", (e) => errors.push(`[${current}] pageerror: ${e.message}`));
page.on("console", (m) => m.type() === "error" && errors.push(`[${current}] console: ${m.text()}`));
page.on("dialog", (d) => d.accept());
const shot = async (n) => SHOTS && page.screenshot({ path: `${SHOTS}/${n}.png` });
const step = async (name, fn) => {
  current = name;
  process.stdout.write(`- ${name} … `);
  await fn();
  console.log("ok");
};
const api = async (path) => (await (await fetch(URL + path)).json()).data;

try {
  await fetch(URL + "/api/demo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action: "reset" }) });

  for (const p of ["/dashboard", "/employees", "/tasks", "/communications", "/deliverables", "/approvals", "/analytics", "/costs", "/company", "/settings", "/employees/agent-researcher"]) {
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
    const [a, b] = await Promise.all([fetch(URL + "/api/tasks", { method: "POST", headers: h, body }), fetch(URL + "/api/tasks", { method: "POST", headers: h, body })]);
    const ja = await a.json(), jb = await b.json();
    assert.equal(ja.data.task.id, jb.data.task.id);
    assert.equal((await api("/api/state")).tasks.filter((t) => t.title === "Idem").length, 1);
  });

  await step("invalid input is rejected with 422", async () => {
    const r = await fetch(URL + "/api/tasks", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ title: "", idempotency_key: "x" }) });
    assert.equal(r.status, 422);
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
    await page.getByLabel("Daily limit $").fill("7");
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

  await step("mobile viewport renders the office", async () => {
    const m = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    await m.goto(URL + "/office");
    await m.locator("canvas").waitFor({ timeout: 30000 });
    await m.waitForTimeout(2500);
    if (SHOTS) await m.screenshot({ path: `${SHOTS}/office-mobile.png` });
    await m.close();
  });

  await fetch(URL + "/api/demo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ action: "reset" }) });
  const real = errors.filter((e) => !/WebGL|GPU stall|swiftshader/i.test(e));
  assert.deepEqual(real, [], "no console errors");
  console.log("\nAll end-to-end checks passed.");
} catch (e) {
  console.error("\nFAILED:", e.message);
  if (errors.length) console.error("Console errors:", errors);
  process.exitCode = 1;
} finally {
  await browser.close();
}
