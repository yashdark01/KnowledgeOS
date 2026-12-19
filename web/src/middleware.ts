import { NextRequest, NextResponse } from "next/server";
import {
  AUTH_ROUTES,
  PROTECTED_PREFIXES,
  SESSION_COOKIE_NAME,
  sanitizeCallbackUrl,
} from "@/lib/auth-config";

/**
 * Optimistic route-level authentication guard (Next.js App Router best practice).
 * Full token verification runs inside the server-side DAL (`verifySession()`)
 * and on every FastAPI backend request.
 */
export function middleware(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const hasSessionCookie = Boolean(request.cookies.get(SESSION_COOKIE_NAME)?.value);

  const isAuthRoute = AUTH_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );
  const isProtectedRoute = PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );

  // 1. Unauthenticated user hitting a private route -> /sign-in?callbackUrl=...
  if (isProtectedRoute && !hasSessionCookie) {
    const signInUrl = new URL("/sign-in", request.url);
    const target = sanitizeCallbackUrl(`${pathname}${search}`);
    signInUrl.searchParams.set("callbackUrl", target);
    return NextResponse.redirect(signInUrl);
  }

  // 2. Authenticated user hitting /sign-in, /sign-up, or /login -> /dashboard
  if (isAuthRoute && hasSessionCookie) {
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico).*)"],
};
