import axios, { AxiosError } from "axios";

/**
 * Shared Axios instance talking to the same-origin Next.js BFF proxy (`/api/backend`).
 * Authentication uses an HttpOnly cookie attached automatically by the browser—
 * tokens are NEVER stored in or exposed to JavaScript (`localStorage`).
 */
export const apiClient = axios.create({
  baseURL: "/api/backend",
  timeout: 30000,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

export const authClient = axios.create({
  baseURL: "/api/auth",
  timeout: 30000,
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config) => {
  if (!config.headers.has("X-Request-ID") && typeof crypto !== "undefined" && crypto.randomUUID) {
    config.headers.set("X-Request-ID", `req_${crypto.randomUUID().replaceAll("-", "").slice(0, 16)}`);
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      const current = `${window.location.pathname}${window.location.search}`;
      if (!window.location.pathname.startsWith("/sign-in") && !window.location.pathname.startsWith("/sign-up")) {
        window.location.assign(`/sign-in?callbackUrl=${encodeURIComponent(current)}`);
      }
    }
    return Promise.reject(error);
  }
);

export function extractApiError(err: unknown): string {
  if (err instanceof AxiosError) {
    const data = err.response?.data as { error?: { message?: string }; detail?: string } | undefined;
    if (data?.error?.message) return data.error.message;
    if (typeof data?.detail === "string") return data.detail;
    return err.message || "Request failed.";
  }
  return err instanceof Error ? err.message : "Unexpected error.";
}
