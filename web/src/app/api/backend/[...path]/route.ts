import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { FASTAPI_BASE_URL, SESSION_COOKIE_NAME } from "@/lib/auth-config";

async function proxy(request: NextRequest, pathParts: string[]) {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE_NAME)?.value;
  if (!token) {
    return NextResponse.json(
      { error: { code: "AUTHENTICATION_FAILED", message: "Authentication required." } },
      { status: 401 }
    );
  }

  const search = request.nextUrl.search || "";
  const targetUrl = `${FASTAPI_BASE_URL}/${pathParts.join("/")}${search}`;

  const headers = new Headers();
  headers.set("Authorization", `Bearer ${token}`);
  const reqId = request.headers.get("X-Request-ID");
  if (reqId) headers.set("X-Request-ID", reqId);
  const contentType = request.headers.get("Content-Type");
  if (contentType) headers.set("Content-Type", contentType);

  const hasBody = !["GET", "HEAD"].includes(request.method);
  const body = hasBody ? await request.arrayBuffer() : undefined;

  let upstream: Response;
  try {
    upstream = await fetch(targetUrl, {
      method: request.method,
      headers,
      body: body && body.byteLength > 0 ? body : undefined,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      {
        error: {
          code: "UPSTREAM_UNAVAILABLE",
          message: "Backend API is unreachable. Ensure `make api` is running.",
        },
      },
      { status: 502 }
    );
  }

  if (upstream.status === 204) {
    return new NextResponse(null, { status: 204 });
  }

  const bodyBytes = await upstream.arrayBuffer();
  const response = new NextResponse(bodyBytes, {
    status: upstream.status,
    headers: {
      "Content-Type": upstream.headers.get("Content-Type") || "application/json",
    },
  });
  const upstreamReqId = upstream.headers.get("X-Request-ID");
  if (upstreamReqId) response.headers.set("X-Request-ID", upstreamReqId);
  return response;
}

type RouteCtx = { params: Promise<{ path: string[] }> };

export async function GET(req: NextRequest, ctx: RouteCtx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function POST(req: NextRequest, ctx: RouteCtx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function PUT(req: NextRequest, ctx: RouteCtx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function PATCH(req: NextRequest, ctx: RouteCtx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}

export async function DELETE(req: NextRequest, ctx: RouteCtx) {
  const { path } = await ctx.params;
  return proxy(req, path);
}
