import { NextRequest, NextResponse } from "next/server";
import { getStripe, getTierFromPriceId } from "@/lib/stripe";

const GATEWAY_URL = process.env.NEXT_PUBLIC_GATEWAY_URL || "http://localhost:8700";

export async function POST(req: NextRequest) {
  const body = await req.text();
  const signature = req.headers.get("stripe-signature") || "";
  const webhookSecret = process.env.STRIPE_WEBHOOK_SECRET || "";

  let event;
  try {
    event = getStripe().webhooks.constructEvent(body, signature, webhookSecret);
  } catch (err) {
    console.error("[Stripe Webhook] Signature verification failed:", err);
    return NextResponse.json({ error: "Invalid signature" }, { status: 400 });
  }

  try {
    switch (event.type) {
      case "checkout.session.completed": {
        const session = event.data.object;
        if (session.metadata?.product !== "trusthub") break;

        const orgId = session.metadata.orgId;
        const plan = session.metadata.plan;
        if (!orgId || !plan) break;

        // Update subscription in gateway
        await fetch(`${GATEWAY_URL}/console/billing/subscription`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            org_id: orgId,
            tier: plan,
            stripe_subscription_id: session.subscription,
            stripe_customer_id: session.customer,
          }),
        });
        break;
      }

      case "customer.subscription.updated": {
        const subscription = event.data.object;
        if (subscription.metadata?.product !== "trusthub") break;

        const orgId = subscription.metadata.orgId;
        const firstItem = subscription.items.data[0];
        const newTier = firstItem ? getTierFromPriceId(firstItem.price.id) : "free";

        const status = mapStatus(subscription.status);

        await fetch(`${GATEWAY_URL}/console/billing/subscription`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            org_id: orgId,
            tier: newTier,
            stripe_subscription_id: subscription.id,
            stripe_customer_id:
              typeof subscription.customer === "string"
                ? subscription.customer
                : subscription.customer?.id,
          }),
        });
        break;
      }

      case "customer.subscription.deleted": {
        const subscription = event.data.object;
        if (subscription.metadata?.product !== "trusthub") break;

        const orgId = subscription.metadata.orgId;
        // Downgrade to free
        await fetch(`${GATEWAY_URL}/console/billing/subscription`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            org_id: orgId,
            tier: "free",
          }),
        });
        break;
      }
    }
  } catch (err) {
    console.error("[Stripe Webhook] Handler error:", err);
  }

  return NextResponse.json({ received: true });
}

function mapStatus(status: string): string {
  const map: Record<string, string> = {
    active: "active",
    past_due: "past_due",
    canceled: "canceled",
    incomplete: "incomplete",
    trialing: "trialing",
  };
  return map[status] || "incomplete";
}
