import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import {
  FASTAPI_BASE_URL,
  SESSION_COOKIE_NAME,
  SESSION_COOKIE_OPTIONS,
} from "@/lib/auth-config";

export async function GET() {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!token) {
    return NextResponse.json(
      { error: { code: "AUTHENTICATION_FAILED", message: "Not authenticated." } },
      { status: 401 }
    );
  }

  const upstream = await fetch(`${FASTAPI_BASE_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: "no-store",
  });

  if (!upstream.ok) {
    const res = NextResponse.json(
      { error: { code: "AUTHENTICATION_FAILED", message: "Session expired." } },
      { status: 401 }
    );
    res.cookies.set(SESSION_COOKIE_NAME, "", { ...SESSION_COOKIE_OPTIONS, maxAge: 0 });
    return res;
  }

  const user = await upstream.json();
  return NextResponse.json({ user }, { status: 200 });
}
