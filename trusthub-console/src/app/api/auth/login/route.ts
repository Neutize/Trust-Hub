import { NextRequest, NextResponse } from "next/server";
import { isSameOrigin, loadSession, setSessionCookie } from "@/lib/server/session";

export async function POST(req: NextRequest) {
  if (!isSameOrigin(req)) {
    return NextResponse.json({ error: "Request refused." }, { status: 403 });
  }
  const body = await req.json().catch(() => null);
  const apiKey = typeof body?.apiKey === "string" ? body.apiKey.trim() : "";
  // Header values cannot hold spaces or control characters, and no key has them.
  if (!/^[\x21-\x7e]{1,200}$/.test(apiKey)) {
    return NextResponse.json({ error: "Enter your API key." }, { status: 400 });
  }
  try {
    const session = await loadSession(apiKey);
    if (!session) {
      return NextResponse.json({ error: "That key cannot sign in. Use a full-access key that is not revoked." }, { status: 401 });
    }
    const res = NextResponse.json({ org_id: session.org_id });
    setSessionCookie(res, apiKey);
    return res;
  } catch (err) {
    console.error("[Sign-in] Failed:", err instanceof Error ? err.message : "unknown error");
    return NextResponse.json({ error: "Sign-in is not available right now." }, { status: 502 });
  }
}
