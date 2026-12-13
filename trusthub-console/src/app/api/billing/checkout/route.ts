import { NextRequest, NextResponse } from "next/server";
import { CONTACT_EMAIL } from "@/lib/contact";
import { config } from "@/lib/server/config";
import { isSameOrigin, loadSession, sessionKey } from "@/lib/server/session";
import { describeError, getStripe, withDeadline } from "@/lib/stripe";

const TRIAL_DAYS = 14;
const LIVE_STATUSES = ["active", "trialing", "past_due"];

/** Start a Pro checkout for the signed-in organization. Enterprise is sold by contact. */
export async function POST(req: NextRequest) {
  if (!isSameOrigin(req)) return fail(403, "Request refused.");

  try {
    const session = await loadSession(sessionKey(req));
    if (!session) return fail(401, "Sign in to choose a plan.");
    if (session.subscription_status && LIVE_STATUSES.includes(session.subscription_status)) {
      return fail(409, "You already have a plan. Use Manage billing to change it.");
    }
    if (!session.persistent_storage) {
      // Without lasting storage a restart would lose the key and plan they paid for.
      console.error("[Checkout] Refused: the gateway has no persistent storage");
      return fail(503, `Online payment is not open yet. Email ${CONTACT_EMAIL} and we will help.`);
    }
    const price = config.stripePricePro();
    if (!price) throw new Error("STRIPE_PRICE_TRUSTHUB_PRO is not set");

    const metadata = { product: "trusthub", orgId: session.org_id, plan: "pro" };
    const billingPage = `${config.siteUrl()}/dashboard/billing`;
    const checkout = await withDeadline(
      getStripe().checkout.sessions.create({
        mode: "subscription",
        line_items: [{ price, quantity: 1 }],
        success_url: `${billingPage}?checkout=success`,
        cancel_url: `${billingPage}?checkout=cancelled`,
        client_reference_id: session.org_id,
        ...(session.stripe_customer_id ? { customer: session.stripe_customer_id } : {}),
        metadata,
        subscription_data: {
          metadata,
          ...(session.trial_available ? { trial_period_days: TRIAL_DAYS } : {}),
        },
      })
    );
    return NextResponse.json({ checkoutUrl: checkout.url });
  } catch (err) {
    console.error("[Checkout] Failed:", describeError(err));
    return fail(502, `We could not open the payment page. Try again, or email ${CONTACT_EMAIL}.`);
  }
}

function fail(status: number, error: string) {
  return NextResponse.json({ error }, { status });
}
