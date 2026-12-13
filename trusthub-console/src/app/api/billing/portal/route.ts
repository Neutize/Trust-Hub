import { NextRequest, NextResponse } from "next/server";
import { CONTACT_EMAIL } from "@/lib/contact";
import { config } from "@/lib/server/config";
import { isSameOrigin, loadSession, sessionKey } from "@/lib/server/session";
import { describeError, getStripe, withDeadline } from "@/lib/stripe";

/** Open Stripe's customer portal, where a customer can cancel or change their card. */
export async function POST(req: NextRequest) {
  if (!isSameOrigin(req)) return fail(403, "Request refused.");

  try {
    const session = await loadSession(sessionKey(req));
    if (!session) return fail(401, "Sign in to manage billing.");
    if (!session.stripe_customer_id) return fail(409, "There is no paid plan to manage.");
    const portal = await withDeadline(
      getStripe().billingPortal.sessions.create({
        customer: session.stripe_customer_id,
        return_url: `${config.siteUrl()}/dashboard/billing`,
      })
    );
    return NextResponse.json({ portalUrl: portal.url });
  } catch (err) {
    console.error("[Billing portal] Failed:", describeError(err));
    return fail(502, `We could not open billing. Email ${CONTACT_EMAIL} and we will help.`);
  }
}

function fail(status: number, error: string) {
  return NextResponse.json({ error }, { status });
}
