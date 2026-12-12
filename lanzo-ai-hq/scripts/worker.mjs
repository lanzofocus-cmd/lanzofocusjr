// Launches the background worker (backend/workers/main.ts) with TypeScript + the "@/" alias.
// `server-only` guards web bundles; the worker is a server process, so it is aliased to a no-op.
import { createJiti } from "jiti";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const jiti = createJiti(import.meta.url, { alias: { "@": root, "server-only": path.join(root, "scripts", "empty.mjs") } });
await jiti.import(path.join(root, "backend", "workers", "main.ts"));
