// Builds the read-only office viewer into one self-contained HTML file (.artifact/index.html).
//   node scripts/artifact/build.mjs <snapshot.json>
// The snapshot is the DEMO company's /api/state from a local run; it is trimmed to what the
// office draws, so no settings, usage, notifications or devices end up in the page.
import { build } from "vite";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "../..");
const full = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const s = full.data ?? full;
if (s.mode !== "demo") throw new Error("Refusing: the snapshot must come from the local demo store.");
const snap = {
  ...Object.fromEntries(["task_events", "deliverables", "memory", "usage", "notifications", "push_devices", "budget_reservations", "agent_runs"].map((k) => [k, []])),
  mode: "demo",
  departments: s.departments,
  agents: s.agents,
  tasks: s.tasks.map(({ id, title, status, is_demo, assigned_agent_id, completed_at }) => ({ id, title, status, is_demo, assigned_agent_id, completed_at })),
  messages: s.messages.map(({ id, from, to, created_at }) => ({ id, from, to, created_at })),
  approvals: s.approvals.map(({ id, status }) => ({ id, status })),
  office: s.office,
  settings: { graphics_quality: s.settings.graphics_quality, timezone: s.settings.timezone ?? "Asia/Manila" },
  worker_online: false,
  worker_last_seen: null,
  agent_status_source: s.agent_status_source,
};

const out = path.join(root, ".artifact");
await build({
  root,
  configFile: false,
  logLevel: "warn",
  resolve: { alias: { "@": root, "server-only": path.join(root, "scripts/artifact/empty.js") } },
  define: { __SNAPSHOT__: JSON.stringify(snap), "process.env.NODE_ENV": '"production"' },
  esbuild: { jsx: "automatic" },
  build: {
    outDir: out,
    emptyOutDir: true,
    lib: { entry: path.join(root, "scripts/artifact/viewer.tsx"), formats: ["es"], fileName: () => "viewer.js" },
    rollupOptions: { output: { inlineDynamicImports: true } },
    minify: true,
  },
});

const js = fs.readFileSync(path.join(out, "viewer.js"), "utf8").replace(/<\/script/gi, "<\\/script");
const shell = fs.readFileSync(path.join(root, "scripts/artifact/shell.html"), "utf8");
// The app's compiled stylesheet (Tailwind) styles the name labels above each worker.
const cssDir = path.join(root, ".next/static/chunks");
const css = fs.readdirSync(cssDir).filter((f) => f.endsWith(".css")).map((f) => fs.readFileSync(path.join(cssDir, f), "utf8")).join("\n");
if (!css) throw new Error("Run npm run build first (the labels need the app's stylesheet).");
const [before, after] = shell.replace("<!--CSS-->", `<style>${css}</style>`).split("<!--APP-->");
fs.writeFileSync(path.join(out, "index.html"), before + `<script type="module">${js}</script>` + after);
fs.rmSync(path.join(out, "viewer.js"));
console.log("wrote", path.join(out, "index.html"), (fs.statSync(path.join(out, "index.html")).size / 1e6).toFixed(2), "MB");
