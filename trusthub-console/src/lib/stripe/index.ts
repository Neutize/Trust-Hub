import Stripe from "stripe";

export const stripe = new Stripe(process.env.STRIPE_SECRET_KEY || "", {
  apiVersion: "2025-02-24.acacia",
});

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
