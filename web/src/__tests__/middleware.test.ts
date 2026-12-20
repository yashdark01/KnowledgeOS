/**
 * @jest-environment node
 */
import { NextRequest } from "next/server";
import { middleware } from "@/middleware";
import { SESSION_COOKIE_NAME } from "@/lib/auth-config";

function makeReq(path: string, withCookie = false): NextRequest {
  const url = `http://localhost:3000${path}`;
  const req = new NextRequest(url);
  if (withCookie) {
    req.cookies.set(SESSION_COOKIE_NAME, "fake-jwt-token");
  }
  return req;
}

describe("Next.js auth middleware", () => {
  it("redirects unauthenticated users from protected routes to /sign-in with callbackUrl", () => {
    for (const path of [
      "/dashboard",
      "/tenants/ten_1",
      "/workspaces/ws_1/documents?page=2",
      "/audit-logs",
    ]) {
      const res = middleware(makeReq(path, false));
      expect(res.status).toBe(307);
      const loc = new URL(res.headers.get("location")!);
      expect(loc.pathname).toBe("/sign-in");
      expect(loc.searchParams.get("callbackUrl")).toBe(path);
    }
  });

  it("redirects authenticated users away from auth routes to /dashboard", () => {
    for (const path of ["/sign-in", "/sign-up", "/login"]) {
      const res = middleware(makeReq(path, true));
      expect(res.status).toBe(307);
      expect(new URL(res.headers.get("location")!).pathname).toBe("/dashboard");
    }
  });

  it("allows unauthenticated users on auth routes and authenticated users on private routes", () => {
    expect(middleware(makeReq("/sign-in", false)).headers.get("location")).toBeNull();
    expect(middleware(makeReq("/dashboard", true)).headers.get("location")).toBeNull();
  });
});
