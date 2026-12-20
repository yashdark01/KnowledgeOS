export const SESSION_COOKIE_NAME = "kos_session";

export const FASTAPI_BASE_URL =
  process.env.API_INTERNAL_BASE_URL?.replace(/\/$/, "") ||
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://127.0.0.1:8000/api/v1";

export const AUTH_ROUTES = ["/sign-in", "/sign-up", "/login"] as const;
export const PROTECTED_PREFIXES = ["/dashboard", "/tenants", "/workspaces", "/audit-logs"] as const;

export const SESSION_COOKIE_OPTIONS = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
  maxAge: 60 * 60, // 1 hour (matches default JWT_EXPIRE_MINUTES=60)
};

/**
 * Prevent open-redirect attacks by permitting only relative paths starting
 * with a single slash (rejects `//evil.com`, `https://evil.com`, etc.).
 */
export function sanitizeCallbackUrl(raw: string | null | undefined, fallback = "/dashboard"): string {
  if (
    !raw ||
    !raw.startsWith("/") ||
    raw.startsWith("//") ||
    raw.includes("\\") ||
    raw.includes("://")
  ) {
    return fallback;
  }
  return raw;
}
