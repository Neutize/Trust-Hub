import Stripe from "stripe";

let _stripe: Stripe | null = null;

export function getStripe(): Stripe {
  if (!_stripe) {
    const key = process.env.STRIPE_SECRET_KEY;
    if (!key) {
      throw new Error("STRIPE_SECRET_KEY is not set");
    }
    _stripe = new Stripe(key, {
      apiVersion: "2025-02-24.acacia",
    });
  }
  return _stripe;
}

/** @deprecated Use getStripe() instead — kept for existing imports */
export const stripe = typeof process !== "undefined" && process.env.STRIPE_SECRET_KEY
  ? new Stripe(process.env.STRIPE_SECRET_KEY, { apiVersion: "2025-02-24.acacia" })
  : (null as unknown as Stripe);

export const TRUSTHUB_PRICE_MAP: Record<string, string> = {
  pro: (process.env.STRIPE_PRICE_TRUSTHUB_PRO || "").trim(),
  enterprise: (process.env.STRIPE_PRICE_TRUSTHUB_ENTERPRISE || "").trim(),
};

export function getTierFromPriceId(priceId: string): string {
  for (const [plan, id] of Object.entries(TRUSTHUB_PRICE_MAP)) {
    if (id === priceId) return plan;
  }
  return "free";
}
