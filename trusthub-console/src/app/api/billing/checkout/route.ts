import { NextRequest, NextResponse } from "next/server";
import { getStripe, TRUSTHUB_PRICE_MAP } from "@/lib/stripe";

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { plan, orgId, email } = body;

    if (!plan || !["pro", "enterprise"].includes(plan)) {
      return NextResponse.json(
        { error: "Invalid plan. Choose: pro or enterprise" },
        { status: 400 }
      );
    }

    if (!orgId) {
      return NextResponse.json({ error: "org_id is required" }, { status: 400 });
    }

    const priceId = TRUSTHUB_PRICE_MAP[plan];
    if (!priceId) {
      return NextResponse.json(
        { error: `Stripe price not configured for "${plan}". Set STRIPE_PRICE_TRUSTHUB_${plan.toUpperCase()} in env.` },
        { status: 500 }
      );
    }

    const siteUrl = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/$/, "") || "http://localhost:3000";

    const session = await getStripe().checkout.sessions.create({
      mode: "subscription",
      line_items: [{ price: priceId, quantity: 1 }],
      success_url: `${siteUrl}/dashboard/billing?checkout=success`,
      cancel_url: `${siteUrl}/dashboard/billing?checkout=cancelled`,
      customer_email: email || undefined,
      metadata: {
        product: "trusthub",
        orgId,
        plan,
      },
      subscription_data: {
        trial_period_days: plan === "pro" ? 14 : undefined,
        metadata: {
          product: "trusthub",
          orgId,
          plan,
        },
      },
    });

    return NextResponse.json({ checkoutUrl: session.url });
  } catch (error) {
    console.error("[TrustHub Checkout] Error:", error);
    const message = error instanceof Error ? error.message : "An unexpected error occurred";
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
