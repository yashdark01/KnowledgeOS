import { NextResponse } from "next/server";
import {
  FASTAPI_BASE_URL,
  SESSION_COOKIE_NAME,
  SESSION_COOKIE_OPTIONS,
} from "@/lib/auth-config";

export async function POST(request: Request) {
  const payload = await request.json();
  let upstream: Response;
  try {
    upstream = await fetch(`${FASTAPI_BASE_URL}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { error: { code: "UPSTREAM_UNAVAILABLE", message: "Backend API is unreachable." } },
      { status: 502 }
    );
  }

  const data = await upstream.json().catch(() => ({}));
  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
  }

  const response = NextResponse.json({ user: data.user }, { status: 201 });
  response.cookies.set(SESSION_COOKIE_NAME, data.access_token, SESSION_COOKIE_OPTIONS);
  return response;
}
