import { createHash } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { config } from "@/lib/server/config";
import { callGateway } from "@/lib/server/gateway";
import { isSameOrigin, setSessionCookie } from "@/lib/server/session";

const MESSAGES: Record<number, string> = {
  409: "That organization name is taken.",
  422: "Use 3 to 40 lowercase letters, numbers or hyphens.",
  429: "Too many sign-ups. Try again later.",
};

export async function POST(req: NextRequest) {
  if (!isSameOrigin(req)) {
    return NextResponse.json({ error: "Request refused." }, { status: 403 });
  }
  const body = await req.json().catch(() => null);
  // Only a hash of the address is passed on, to limit repeated sign-ups.
  const address = req.headers.get("x-real-ip") || "unknown";
  const clientId = createHash("sha256").update(address).digest("hex");
  try {
    const gateway = await callGateway("/console/billing/signup", {
      token: config.serviceToken(),
      method: "POST",
      body: JSON.stringify({
        org_id: String(body?.orgId ?? ""),
        start_trial: body?.startTrial === true,
        client_id: clientId,
      }),
    });
    if (MESSAGES[gateway.status]) {
      return NextResponse.json({ error: MESSAGES[gateway.status] }, { status: gateway.status });
    }
    if (!gateway.ok) throw new Error(`Gateway answered ${gateway.status}`);
    const created = await gateway.json();
    const res = NextResponse.json(created);
    setSessionCookie(res, created.api_key);
    return res;
  } catch (err) {
    console.error("[Sign-up] Failed:", err instanceof Error ? err.message : "unknown error");
    return NextResponse.json({ error: "Sign-up is not available right now." }, { status: 502 });
  }
}
