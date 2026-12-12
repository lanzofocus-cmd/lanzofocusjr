import { describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { createFileStore } from "@/lib/database/store";
import { createTask } from "@/backend/orchestration/commands";
import { CreateTaskInput } from "@/backend/validation/inputs";

describe("file store", () => {
  it("seeds, persists and serialises concurrent writes", async () => {
    const file = path.join(mkdtempSync(path.join(tmpdir(), "hq-")), "hq.json");
    const store = createFileStore(file);
    const before = (await store.read()).tasks.length;
    await Promise.all(
      Array.from({ length: 20 }, (_, i) => store.mutate((s) => createTask(s, CreateTaskInput.parse({ title: `T${i}`, idempotency_key: `concurrent-${i}-xxxx` })))),
    );
    const onDisk = JSON.parse(readFileSync(file, "utf8"));
    expect(onDisk.tasks.length).toBe(before + 20);
  });
  it("does not write when a mutation throws", async () => {
    const file = path.join(mkdtempSync(path.join(tmpdir(), "hq-")), "hq.json");
    const store = createFileStore(file);
    const n = (await store.read()).tasks.length;
    await expect(store.mutate((s) => { s.tasks = []; throw new Error("abort"); })).rejects.toThrow();
    expect((await store.read()).tasks.length).toBe(n);
  });
});
