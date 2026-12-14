import "server-only";
import { config } from "./config";

const TIMEOUT_MS = 15_000;

interface GatewayCall {
  token: string;
  method?: string;
  body?: string;
  timeoutMs?: number;
}

/** Call the gateway from the server, so the browser never holds a key or needs its address. */
export function callGateway(path: string, { token, method = "GET", body, timeoutMs = TIMEOUT_MS }: GatewayCall) {
  return fetch(`${config.gatewayUrl()}${path}`, {
    method,
    body,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    cache: "no-store",
    redirect: "manual",
    signal: AbortSignal.timeout(timeoutMs),
  });
}
