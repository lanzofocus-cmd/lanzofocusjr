import { afterEach, describe, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { sameOrigin } from "@/lib/auth/http";

const APP = "https://my-codespace-3000.app.github.dev";
const post = (headers: Record<string, string>) => new Request("http://localhost:3000/api/auth/login", { method: "POST", headers });

describe("cross-site write protection", () => {
  afterEach(() => vi.unstubAllEnvs());
  vi.spyOn(console, "warn").mockImplementation(() => {});

  it("accepts the browser's own same-origin signal, whatever Origin the proxy passes on", () => {
    vi.stubEnv("HQ_PUBLIC_ORIGIN", APP);
    expect(sameOrigin(post({ "sec-fetch-site": "same-origin", origin: "null", host: "localhost:3000" }))).toBe(true);
    expect(sameOrigin(post({ "sec-fetch-site": "same-origin", origin: "https://github.dev" }))).toBe(true);
  });
  it("accepts a matching Origin when the browser sends no Sec-Fetch-Site", () => {
    vi.stubEnv("HQ_PUBLIC_ORIGIN", APP);
    expect(sameOrigin(post({ origin: APP, host: "localhost:3000" }))).toBe(true);
    expect(sameOrigin(post({ origin: "http://localhost:3000", host: "localhost:3000" }))).toBe(true);
    expect(sameOrigin(post({}))).toBe(true);
  });
  it("refuses other websites", () => {
    vi.stubEnv("HQ_PUBLIC_ORIGIN", APP);
    expect(sameOrigin(post({ "sec-fetch-site": "cross-site", origin: "https://evil.example" }))).toBe(false);
    expect(sameOrigin(post({ "sec-fetch-site": "cross-site", origin: APP }))).toBe(false);
    expect(sameOrigin(post({ "sec-fetch-site": "same-site", origin: "https://other-3000.app.github.dev" }))).toBe(false);
    expect(sameOrigin(post({ origin: "https://evil.example", host: "localhost:3000" }))).toBe(false);
    expect(sameOrigin(post({ origin: "null", host: "localhost:3000" }))).toBe(false);
  });
  it("logs why it refused, with addresses only", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    sameOrigin(post({ "sec-fetch-site": "cross-site", origin: "https://evil.example", cookie: "hq_session=secret" }));
    expect(warn.mock.calls.at(-1)?.[0]).toMatch(/refused: POST \/api\/auth\/login origin=https:\/\/evil\.example sec-fetch-site=cross-site/);
    expect(String(warn.mock.calls.at(-1)?.[0])).not.toContain("secret");
  });
});
