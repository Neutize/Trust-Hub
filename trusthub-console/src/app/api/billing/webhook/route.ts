import { NextRequest, NextResponse } from "next/server";
import type Stripe from "stripe";
import { config } from "@/lib/server/config";
import { callGateway } from "@/lib/server/gateway";
import { describeError, getStripe, tierOf, withDeadline } from "@/lib/stripe";

/**
 * Stripe events. Anything other than a 2xx answer makes Stripe send the event again,
 * so this only answers 200 once the gateway has stored the change.
 */
export async function POST(req: NextRequest) {
  const secret = config.stripeWebhookSecret();
  if (!secret) {
    console.error("[Stripe webhook] STRIPE_WEBHOOK_SECRET is not set");
    return NextResponse.json({ error: "Webhook is not configured" }, { status: 500 });
  }

  const body = await req.text();
  let event: Stripe.Event;
  try {
    event = getStripe().webhooks.constructEvent(
      body,
      req.headers.get("stripe-signature") || "",
      secret
    );
  } catch {
    console.error("[Stripe webhook] Signature check failed");
    return NextResponse.json({ error: "Invalid signature" }, { status: 400 });
  }

  try {
    const subscriptionId = subscriptionOf(event);
    if (subscriptionId) await storeSubscription(subscriptionId);
    return NextResponse.json({ received: true });
  } catch (err) {
    console.error(`[Stripe webhook] ${event.type} ${event.id} failed:`, describeError(err));
    return NextResponse.json({ error: "Could not store the change" }, { status: 500 });
  }
}

/** The Trust Hub subscription an event is about. The Stripe account has other products too. */
function subscriptionOf(event: Stripe.Event): string | null {
  switch (event.type) {
    case "checkout.session.completed": {
      const session = event.data.object;
      if (session.metadata?.product !== "trusthub" || !session.subscription) return null;
      return typeof session.subscription === "string"
        ? session.subscription
        : session.subscription.id;
    }
    case "customer.subscription.created":
    case "customer.subscription.updated":
    case "customer.subscription.deleted":
      return event.data.object.metadata.product === "trusthub" ? event.data.object.id : null;
    default:
      return null;
  }
}

/** Store the subscription as Stripe has it now; events can arrive late or out of order. */
async function storeSubscription(id: string): Promise<void> {
  const subscription = await withDeadline(getStripe().subscriptions.retrieve(id));
  const orgId = subscription.metadata.orgId;
  if (!orgId) throw new Error(`Subscription ${id} has no organization`);

  const res = await callGateway("/console/billing/subscription", {
    token: config.serviceToken(),
    method: "POST",
    body: JSON.stringify({
      org_id: orgId,
      tier: tierOf(subscription),
      status: subscription.status,
      stripe_subscription_id: subscription.id,
      stripe_customer_id:
        typeof subscription.customer === "string"
          ? subscription.customer
          : subscription.customer.id,
      stripe_price_id: subscription.items.data[0]?.price.id ?? null,
      current_period_start: toIso(subscription.current_period_start),
      current_period_end: toIso(subscription.current_period_end),
      cancel_at_period_end: subscription.cancel_at_period_end,
    }),
  });
  if (!res.ok) throw new Error(`Gateway answered ${res.status}`);
}

const toIso = (seconds: number) => new Date(seconds * 1000).toISOString();
