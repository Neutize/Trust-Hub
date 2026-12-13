import { NextResponse } from "next/server";
import { config } from "@/lib/server/config";
import { callGateway } from "@/lib/server/gateway";
import { describeError, getStripe, withDeadline } from "@/lib/stripe";

export const dynamic = "force-dynamic";

const CACHE_MS = 60_000;
let cached: { at: number; body: Record<string, unknown>; ok: boolean } | null = null;

/** Is billing able to work? Says which part is not, and never shows a setting's value. */
export async function GET() {
  if (!cached || Date.now() - cached.at > CACHE_MS) {
    const [stripe, gateway] = await Promise.all([checkStripe(), checkGateway()]);
    const webhookSecret = config.stripeWebhookSecret() ? "set" : "missing";
    const ok = stripe === "ok" && gateway === "ok" && webhookSecret === "set";
    cached = { at: Date.now(), ok, body: { ok, stripe, gateway, webhook_secret: webhookSecret } };
  }
  return NextResponse.json(cached.body, { status: cached.ok ? 200 : 503 });
}

async function checkStripe(): Promise<string> {
  if (!config.stripeSecretKey()) return "key missing";
  if (!config.stripePricePro()) return "price missing";
  try {
    const price = await withDeadline(getStripe().prices.retrieve(config.stripePricePro()));
    return price.active && price.type === "recurring" ? "ok" : "price not active or not monthly";
  } catch (err) {
    console.error("[Billing status] Stripe:", describeError(err));
    return "cannot reach Stripe or the key or price was refused";
  }
}

async function checkGateway(): Promise<string> {
  if (!config.serviceToken()) return "service token missing";
  try {
    const res = await callGateway("/console/billing/stats", { token: config.serviceToken() });
    return res.ok ? "ok" : `answered ${res.status}`;
  } catch (err) {
    console.error("[Billing status] Gateway:", describeError(err));
    return "not reachable";
  }
}
