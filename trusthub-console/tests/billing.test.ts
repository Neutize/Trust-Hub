import { NextRequest } from "next/server";
import Stripe from "stripe";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { POST as checkout } from "@/app/api/billing/checkout/route";
import { POST as portal } from "@/app/api/billing/portal/route";
import { POST as webhook } from "@/app/api/billing/webhook/route";
import { getStripe, withDeadline } from "@/lib/stripe";

const WEBHOOK_SECRET = "whsec_made_up_for_tests";
const SESSION = {
  org_id: "acme",
  tier: "free",
  subscription_status: null as string | null,
  stripe_customer_id: null as string | null,
  trial_available: true,
  trial_ends_at: null,
  persistent_storage: true,
};

let gateway: ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.stubEnv("STRIPE_SECRET_KEY", "sk_test_made_up\n"); // pasted with a line break
  vi.stubEnv("STRIPE_WEBHOOK_SECRET", WEBHOOK_SECRET);
  vi.stubEnv("STRIPE_PRICE_TRUSTHUB_PRO", "price_pro");
  vi.stubEnv("TRUSTHUB_SERVICE_TOKEN", "service");
  vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://console.example/");
  vi.stubEnv("GATEWAY_URL", "http://gateway.test");
  vi.spyOn(console, "error").mockImplementation(() => {});
  gateway = vi.fn(async () => Response.json(SESSION));
  vi.stubGlobal("fetch", gateway);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function post(path: string, init: { headers?: Record<string, string>; body?: string } = {}) {
  return new NextRequest(`https://console.example${path}`, { method: "POST", ...init });
}
const signedIn = { cookie: "trusthub_session=th_live_key", "sec-fetch-site": "same-origin" };

describe("checkout", () => {
  const create = () =>
    vi
      .spyOn(getStripe().checkout.sessions, "create")
      .mockResolvedValue({ url: "https://checkout.stripe.com/x" } as never);

  it("uses the signed-in organization and ignores one in the request", async () => {
    const spy = create();
    const res = await checkout(
      post("/api/billing/checkout", {
        headers: signedIn,
        body: JSON.stringify({ orgId: "someone-else", plan: "enterprise" }),
      })
    );
    expect(res.status).toBe(200);
    expect((await res.json()).checkoutUrl).toBe("https://checkout.stripe.com/x");
    const args = spy.mock.calls[0][0] as Stripe.Checkout.SessionCreateParams;
    expect(args.metadata).toEqual({ product: "trusthub", orgId: "acme", plan: "pro" });
    expect(args.line_items).toEqual([{ price: "price_pro", quantity: 1 }]);
    expect(args.subscription_data?.trial_period_days).toBe(14);
    expect(args.success_url).toBe("https://console.example/dashboard/billing?checkout=success");
  });

  it("gives no second trial", async () => {
    gateway.mockResolvedValue(Response.json({ ...SESSION, trial_available: false }));
    const spy = create();
    await checkout(post("/api/billing/checkout", { headers: signedIn }));
    const args = spy.mock.calls[0][0] as Stripe.Checkout.SessionCreateParams;
    expect(args.subscription_data).not.toHaveProperty("trial_period_days");
  });

  it("refuses without a session, from another site, or with a plan already", async () => {
    const spy = create();
    expect((await checkout(post("/api/billing/checkout"))).status).toBe(401);
    const cross = { ...signedIn, "sec-fetch-site": "cross-site" };
    expect((await checkout(post("/api/billing/checkout", { headers: cross }))).status).toBe(403);
    gateway.mockResolvedValue(Response.json({ ...SESSION, subscription_status: "active" }));
    expect((await checkout(post("/api/billing/checkout", { headers: signedIn }))).status).toBe(409);
    expect(spy).not.toHaveBeenCalled();
  });

  it("does not take money when keys and plans would be lost on restart", async () => {
    gateway.mockResolvedValue(Response.json({ ...SESSION, persistent_storage: false }));
    const spy = create();
    const res = await checkout(post("/api/billing/checkout", { headers: signedIn }));
    expect(res.status).toBe(503);
    expect(spy).not.toHaveBeenCalled();
  });

  it("answers with a plain message when Stripe fails, and leaks nothing", async () => {
    vi.spyOn(getStripe().checkout.sessions, "create").mockRejectedValue(
      new Stripe.errors.StripeAuthenticationError({
        type: "invalid_request_error",
        message: "Invalid API Key provided: sk_live_secretpart",
      } as never)
    );
    const res = await checkout(post("/api/billing/checkout", { headers: signedIn }));
    expect(res.status).toBe(502);
    expect(await res.text()).not.toContain("sk_live");
    expect(JSON.stringify(vi.mocked(console.error).mock.calls)).not.toContain("secretpart");
  });
});

describe("a Stripe call that never answers", () => {
  it("is given up", async () => {
    await expect(withDeadline(new Promise(() => {}), 20)).rejects.toThrow("No answer from Stripe");
  });
});

describe("portal", () => {
  it("opens only for an organization that has paid", async () => {
    const spy = vi
      .spyOn(getStripe().billingPortal.sessions, "create")
      .mockResolvedValue({ url: "https://billing.stripe.com/x" } as never);
    expect((await portal(post("/api/billing/portal", { headers: signedIn }))).status).toBe(409);
    gateway.mockResolvedValue(Response.json({ ...SESSION, stripe_customer_id: "cus_1" }));
    const res = await portal(post("/api/billing/portal", { headers: signedIn }));
    expect((await res.json()).portalUrl).toBe("https://billing.stripe.com/x");
    expect(spy.mock.calls[0][0]!.customer).toBe("cus_1");
  });
});

describe("webhook", () => {
  const subscription = (over: Record<string, unknown> = {}) =>
    ({
      id: "sub_1",
      status: "trialing",
      customer: "cus_1",
      metadata: { product: "trusthub", orgId: "acme", plan: "pro" },
      items: { data: [{ price: { id: "price_pro" } }] },
      current_period_start: 1_800_000_000,
      current_period_end: 1_801_209_600,
      cancel_at_period_end: false,
      ...over,
    }) as never;

  const send = (type: string, object: unknown, secret = WEBHOOK_SECRET) => {
    const body = JSON.stringify({ id: "evt_1", object: "event", type, data: { object } });
    const signature = getStripe().webhooks.generateTestHeaderString({ payload: body, secret });
    return webhook(
      post("/api/billing/webhook", { headers: { "stripe-signature": signature }, body })
    );
  };
  const retrieve = (value: never) =>
    vi.spyOn(getStripe().subscriptions, "retrieve").mockResolvedValue(value);

  it("stores the subscription as Stripe has it now", async () => {
    retrieve(subscription({ status: "past_due" }));
    const res = await send("customer.subscription.updated", {
      id: "sub_1",
      status: "active",
      metadata: { product: "trusthub" },
    });
    expect(res.status).toBe(200);
    const [url, init] = gateway.mock.calls[0];
    expect(url).toBe("http://gateway.test/console/billing/subscription");
    expect(init.headers.Authorization).toBe("Bearer service");
    expect(JSON.parse(init.body)).toMatchObject({
      org_id: "acme",
      tier: "pro",
      status: "past_due",
      stripe_subscription_id: "sub_1",
      stripe_customer_id: "cus_1",
    });
  });

  it("handles a completed checkout", async () => {
    const spy = retrieve(subscription());
    const res = await send("checkout.session.completed", {
      subscription: "sub_1",
      metadata: { product: "trusthub" },
    });
    expect(res.status).toBe(200);
    expect(spy).toHaveBeenCalledWith("sub_1");
    expect(gateway).toHaveBeenCalledOnce();
  });

  it("asks Stripe to retry when the gateway did not store the change", async () => {
    retrieve(subscription());
    gateway.mockResolvedValue(new Response("no", { status: 500 }));
    const object = { id: "sub_1", metadata: { product: "trusthub" } };
    expect((await send("customer.subscription.updated", object)).status).toBe(500);
    gateway.mockRejectedValue(new Error("down"));
    expect((await send("customer.subscription.updated", object)).status).toBe(500);
  });

  it("refuses a wrong signature, no signature, and a missing secret", async () => {
    const object = { id: "sub_1", metadata: { product: "trusthub" } };
    expect((await send("customer.subscription.updated", object, "whsec_other")).status).toBe(400);
    expect((await webhook(post("/api/billing/webhook", { body: "{}" }))).status).toBe(400);
    vi.stubEnv("STRIPE_WEBHOOK_SECRET", "");
    expect((await webhook(post("/api/billing/webhook", { body: "{}" }))).status).toBe(500);
    expect(gateway).not.toHaveBeenCalled();
  });

  it("ignores other products on the same Stripe account", async () => {
    const object = { id: "sub_9", metadata: { product: "another-product" } };
    expect((await send("customer.subscription.deleted", object)).status).toBe(200);
    expect(gateway).not.toHaveBeenCalled();
  });
});
