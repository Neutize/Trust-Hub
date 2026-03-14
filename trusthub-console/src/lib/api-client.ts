const BASE_URL =
  typeof window !== "undefined"
    ? localStorage.getItem("trusthub_gateway_url") ||
      process.env.NEXT_PUBLIC_GATEWAY_URL ||
      "http://localhost:8700"
    : process.env.NEXT_PUBLIC_GATEWAY_URL || "http://localhost:8700";

export function getBaseUrl(): string {
  if (typeof window !== "undefined") {
    return (
      localStorage.getItem("trusthub_gateway_url") ||
      process.env.NEXT_PUBLIC_GATEWAY_URL ||
      "http://localhost:8700"
    );
  }
  return BASE_URL;
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

export const apiClient = {
  async get<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
    const url = new URL(path, getBaseUrl());
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined) url.searchParams.set(k, String(v));
      });
    }
    const res = await fetch(url.toString());
    return handleResponse<T>(res);
  },

  async post<T>(path: string, body?: unknown): Promise<T> {
    const res = await fetch(`${getBaseUrl()}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    return handleResponse<T>(res);
  },

  async put<T>(path: string, body?: unknown): Promise<T> {
    const res = await fetch(`${getBaseUrl()}${path}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    return handleResponse<T>(res);
  },

  async del<T>(path: string): Promise<T> {
    const res = await fetch(`${getBaseUrl()}${path}`, { method: "DELETE" });
    return handleResponse<T>(res);
  },
};
