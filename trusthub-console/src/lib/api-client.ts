/** Console API calls go to this site's own server, which adds the visitor's key. */
const BASE_PATH = "/api/gateway";

export const PLAN_REQUIRED_EVENT = "trusthub:plan-required";

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${BASE_PATH}${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.ok) return res.json();

  if (res.status === 401) {
    window.location.assign(`/login?next=${encodeURIComponent(window.location.pathname)}`);
  }
  const text = await res.text();
  if (res.status === 402) {
    const detail = readDetail(text);
    window.dispatchEvent(new CustomEvent(PLAN_REQUIRED_EVENT, { detail }));
    throw new Error(detail);
  }
  throw new Error(`API ${res.status}: ${text}`);
}

function readDetail(text: string): string {
  try {
    return String(JSON.parse(text).detail);
  } catch {
    return "This needs a paid plan.";
  }
}

export const apiClient = {
  get<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
    const query = new URLSearchParams();
    Object.entries(params ?? {}).forEach(([k, v]) => {
      if (v !== undefined) query.set(k, String(v));
    });
    const suffix = query.size ? `${path.includes("?") ? "&" : "?"}${query}` : "";
    return request<T>("GET", `${path}${suffix}`);
  },
  post: <T>(path: string, body?: unknown) => request<T>("POST", path, body),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, body),
  del: <T>(path: string) => request<T>("DELETE", path),
};
