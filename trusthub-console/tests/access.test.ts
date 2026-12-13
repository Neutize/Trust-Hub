import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { POST as login } from "@/app/api/auth/login/route";
import { POST as signup } from "@/app/api/auth/signup/route";
import { DELETE, GET, POST } from "@/app/api/gateway/[...path]/route";
import { middleware } from "@/middleware";

let gateway: ReturnType<typeof vi.fn>;
const cookie = "trusthub_session=th_live_key";

beforeEach(() => {
  vi.stubEnv("GATEWAY_URL", "http://gateway.test");
  vi.stubEnv("TRUSTHUB_SERVICE_TOKEN", "service");
  vi.spyOn(console, "error").mockImplementation(() => {});
  gateway = vi.fn(async () => Response.json({ org_id: "acme", api_key: "th_live_new" }));
  vi.stubGlobal("fetch", gateway);
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const req = (path: string, method = "GET", headers: Record<string, string> = {}, body?: string) =>
  new NextRequest(`https://console.example${path}`, { method, headers, body });

describe("console pages", () => {
  it("send a visitor without a session to sign-in", () => {
    const res = middleware(req("/dashboard/billing"));
    expect(res.headers.get("location")).toBe(
      "https://console.example/login?next=%2Fdashboard%2Fbilling"
    );
    expect(middleware(req("/dashboard", "GET", { cookie })).headers.get("location")).toBeNull();
  });
});

describe("gateway calls", () => {
  it("need a session and carry the visitor's own key", async () => {
    expect((await GET(req("/api/gateway/console/org"))).status).toBe(401);
    expect(gateway).not.toHaveBeenCalled();
    await GET(req("/api/gateway/console/ledger/entries?limit=5", "GET", { cookie }));
    const [url, init] = gateway.mock.calls[0];
    expect(url).toBe("http://gateway.test/console/ledger/entries?limit=5");
    expect(init.headers.Authorization).toBe("Bearer th_live_key");
  });

  it("reach only console routes", async () => {
    for (const path of ["/admin/sessions", "/proxy/x/y", "/console/../admin/audit"]) {
      expect((await GET(req(`/api/gateway${path}`, "GET", { cookie }))).status).toBe(404);
    }
    expect(gateway).not.toHaveBeenCalled();
  });

  it("refuse changes sent from another site", async () => {
    const attempts: Record<string, string>[] = [
      { cookie, "sec-fetch-site": "cross-site" },
      { cookie, "sec-fetch-site": "same-site" },
      { cookie, origin: "https://evil.example", host: "console.example" },
    ];
    for (const headers of attempts) {
      expect((await DELETE(req("/api/gateway/console/billing/keys/k", "DELETE", headers))).status)
        .toBe(403);
      expect((await POST(req("/api/gateway/console/policy/rules", "POST", headers, "{}"))).status)
        .toBe(403);
    }
    expect(gateway).not.toHaveBeenCalled();
  });
});

describe("sign-in", () => {
  it("sets a cookie scripts cannot read, only for a valid key", async () => {
    const ok = await login(req("/api/auth/login", "POST", {}, '{"apiKey":" th_live_key "}'));
    expect(ok.status).toBe(200);
    expect(ok.headers.get("set-cookie")).toMatch(/trusthub_session=th_live_key;.*HttpOnly/i);

    gateway.mockResolvedValue(new Response("", { status: 401 }));
    const bad = await login(req("/api/auth/login", "POST", {}, '{"apiKey":"wrong"}'));
    expect(bad.status).toBe(401);
    expect(bad.headers.get("set-cookie")).toBeNull();
  });

  it("refuses an empty or malformed key", async () => {
    for (const body of ["", "{}", '{"apiKey":"a\\nb"}', '{"apiKey":5}']) {
      expect((await login(req("/api/auth/login", "POST", {}, body))).status).toBe(400);
    }
    expect(gateway).not.toHaveBeenCalled();
  });

  it("creates an organization and signs in", async () => {
    const res = await signup(req("/api/auth/signup", "POST", {}, '{"orgId":"acme"}'));
    expect((await res.json()).api_key).toBe("th_live_new");
    expect(res.headers.get("set-cookie")).toContain("th_live_new");
    gateway.mockResolvedValue(new Response("", { status: 409 }));
    const taken = await signup(req("/api/auth/signup", "POST", {}, '{"orgId":"acme"}'));
    expect(await taken.json()).toEqual({ error: "That organization name is taken." });
  });
});
