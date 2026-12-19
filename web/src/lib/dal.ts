import "server-only";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { cache } from "react";
import { FASTAPI_BASE_URL, SESSION_COOKIE_NAME } from "./auth-config";
import type { User } from "./types";

/**
 * Server-side Data Access Layer (DAL) — defense-in-depth beyond middleware.ts.
 * Wrapped in React `cache()` so multiple calls in one render share one request.
 */
export const verifySession = cache(async (): Promise<User> => {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;

  if (!token) {
    redirect("/sign-in");
  }

  let res: Response;
  try {
    res = await fetch(`${FASTAPI_BASE_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
  } catch {
    redirect("/sign-in");
  }

  if (!res.ok) {
    redirect("/sign-in");
  }

  return (await res.json()) as User;
});
