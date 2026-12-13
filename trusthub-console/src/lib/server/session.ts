import "server-only";
import type { NextRequest, NextResponse } from "next/server";
import { SESSION_COOKIE } from "@/lib/session-cookie";
import { callGateway } from "./gateway";

export interface Session {
  org_id: string;
  tier: "free" | "pro" | "enterprise";
  subscription_status: string | null;
  stripe_customer_id: string | null;
  trial_available: boolean;
  trial_ends_at: string | null;
  persistent_storage: boolean;
}

export function sessionKey(req: NextRequest): string {
  return req.cookies.get(SESSION_COOKIE)?.value || "";
}

/** The signed-in organization according to the gateway, or null if the key is not valid. */
export async function loadSession(apiKey: string): Promise<Session | null> {
  if (!apiKey) return null;
  const res = await callGateway("/console/billing/session", { token: apiKey });
  // 403: a key for agents, which cannot sign in here
  if (res.status === 401 || res.status === 403) return null;
  if (!res.ok) throw new Error(`Gateway answered ${res.status} for the session`);
  return (await res.json()) as Session;
}

export function setSessionCookie(res: NextResponse, apiKey: string): void {
  res.cookies.set(SESSION_COOKIE, apiKey, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 60 * 24 * 7,
  });
}

/**
 * Stops other websites from using a visitor's session. Browsers always send
 * Sec-Fetch-Site or Origin on these requests; a script without either has no cookie to abuse.
 */
export function isSameOrigin(req: NextRequest): boolean {
  const site = req.headers.get("sec-fetch-site");
  if (site) return site === "same-origin";
  const origin = req.headers.get("origin");
  if (!origin) return true;
  const host = req.headers.get("x-forwarded-host") || req.headers.get("host");
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}
