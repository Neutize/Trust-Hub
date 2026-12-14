import { NextRequest, NextResponse } from "next/server";
import { callGateway } from "@/lib/server/gateway";
import { isSameOrigin, sessionKey } from "@/lib/server/session";

const PREFIX = "/api/gateway";

/** Pass console calls to the gateway with the signed-in visitor's key. */
async function handle(req: NextRequest) {
  if (req.method !== "GET" && !isSameOrigin(req)) {
    return NextResponse.json({ detail: "Request refused." }, { status: 403 });
  }
  const token = sessionKey(req);
  if (!token) return NextResponse.json({ detail: "Sign in first." }, { status: 401 });

  const path = req.nextUrl.pathname.slice(PREFIX.length);
  if (!path.startsWith("/console/")) {
    return NextResponse.json({ detail: "Not found." }, { status: 404 });
  }
  try {
    const body = req.method === "GET" ? undefined : (await req.text()) || undefined;
    const res = await callGateway(`${path}${req.nextUrl.search}`, {
      token,
      method: req.method,
      body,
      timeoutMs: path.endsWith("/export") ? 300_000 : undefined,
    });
    // Passed on as it comes: an exported record can be very large
    return new NextResponse(res.body, {
      status: res.status,
      headers: {
        "Content-Type": res.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch (err) {
    console.error("[Gateway] Failed:", err instanceof Error ? err.message : "unknown error");
    return NextResponse.json({ detail: "The gateway did not answer." }, { status: 502 });
  }
}

export { handle as GET, handle as POST, handle as PUT, handle as DELETE };
