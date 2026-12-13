import "server-only";
import Stripe from "stripe";
import { config } from "@/lib/server/config";

const DEADLINE_MS = 15_000;

let cached: { key: string; client: Stripe } | null = null;

export function getStripe(): Stripe {
  const key = config.stripeSecretKey();
  if (!key) throw new Error("STRIPE_SECRET_KEY is not set");
  if (cached?.key !== key) {
    cached = {
      key,
      client: new Stripe(key, {
        apiVersion: "2025-02-24.acacia",
        timeout: 10_000,
        maxNetworkRetries: 1,
      }),
    };
  }
  return cached.client;
}

/**
 * Give up on a Stripe call after 15 seconds. Stripe's own timeout only starts once a
 * connection is open, so an unreachable network would otherwise hang for minutes.
 */
export async function withDeadline<T>(call: Promise<T>, ms = DEADLINE_MS): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const deadline = new Promise<never>((_, reject) => {
    timer = setTimeout(() => reject(new Error(`No answer from Stripe after ${ms} ms`)), ms);
  });
  try {
    return await Promise.race([call, deadline]);
  } finally {
    clearTimeout(timer);
  }
}

/** What to log about a failure: type and code, never the request or any part of a key. */
export function describeError(err: unknown): string {
  if (err instanceof Stripe.errors.StripeError) {
    return [err.type, err.code, err.statusCode, err.requestId].filter(Boolean).join(" ");
  }
  return err instanceof Error ? err.message : "unknown error";
}

export type PaidTier = "pro" | "enterprise";

/** The plan a subscription pays for: by price, else by the plan recorded at checkout. */
export function tierOf(subscription: Stripe.Subscription): PaidTier {
  const price = subscription.items.data[0]?.price.id;
  if (price && price === config.stripePricePro()) return "pro";
  if (price && price === config.stripePriceEnterprise()) return "enterprise";
  const plan = subscription.metadata.plan;
  if (plan === "pro" || plan === "enterprise") return plan;
  throw new Error(`Subscription ${subscription.id} has an unknown price and no plan`);
}
