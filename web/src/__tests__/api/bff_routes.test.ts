/**
 * @jest-environment node
 */
import { NextRequest } from "next/server";

const mockGet = jest.fn();
const mockSet = jest.fn();
const mockDelete = jest.fn();

jest.mock("next/headers", () => ({
  cookies: jest.fn(async () => ({
    get: mockGet,
    set: mockSet,
    delete: mockDelete,
  })),
}));

import { POST as loginPost } from "@/app/api/auth/login/route";
import { POST as registerPost } from "@/app/api/auth/register/route";
import { POST as logoutPost } from "@/app/api/auth/logout/route";
import { GET as meGet } from "@/app/api/auth/me/route";
import {
  GET as proxyGet,
  PUT as proxyPut,
  DELETE as proxyDelete,
} from "@/app/api/backend/[...path]/route";

describe("BFF Auth & Proxy routes", () => {
  const origFetch = global.fetch;

  beforeEach(() => {
    jest.clearAllMocks();
    global.fetch = jest.fn();
  });

  afterAll(() => {
    global.fetch = origFetch;
  });

  it("POST /api/auth/login sets HttpOnly cookie on 200", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "jwt-123",
          user: { user_id: "usr_1", email: "a@acme.com", full_name: "Alice" },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );
    const req = new NextRequest("http://localhost:3000/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email: "a@acme.com", password: "Password123!" }),
      headers: { "Content-Type": "application/json" },
    });
    const res = await loginPost(req);
    expect(res.status).toBe(200);
    const setCookie = res.headers.get("set-cookie") || "";
    expect(setCookie).toContain("kos_session=jwt-123");
    expect(setCookie.toLowerCase()).toContain("httponly");
    const json = await res.json();
    expect(json.user.email).toBe("a@acme.com");
    expect(json.access_token).toBeUndefined();
  });

  it("POST /api/auth/register forwards 409 conflict without setting cookie", async () => {
    (global.fetch as jest.Mock).mockResolvedValueOnce(
      new Response(
        JSON.stringify({ error: { code: "RESOURCE_CONFLICT", message: "Exists" } }),
        { status: 409, headers: { "Content-Type": "application/json" } }
      )
    );
    const req = new NextRequest("http://localhost:3000/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email: "a@acme.com", password: "Password123!", full_name: "Alice" }),
      headers: { "Content-Type": "application/json" },
    });
    const res = await registerPost(req);
    expect(res.status).toBe(409);
    expect(res.headers.get("set-cookie")).toBeNull();
  });

  it("POST /api/auth/logout clears kos_session cookie", async () => {
    const res = await logoutPost();
    expect(res.status).toBe(200);
    expect(res.headers.get("set-cookie") || "").toContain("Max-Age=0");
  });

  it("GET /api/auth/me returns 401 when cookie missing", async () => {
    mockGet.mockReturnValueOnce(undefined);
    const res = await meGet();
    expect(res.status).toBe(401);
  });

  it("GET /api/backend/[...path] returns 401 without session cookie", async () => {
    mockGet.mockReturnValueOnce(undefined);
    const req = new NextRequest("http://localhost:3000/api/backend/tenants");
    const res = await proxyGet(req, { params: Promise.resolve({ path: ["tenants"] }) });
    expect(res.status).toBe(401);
  });

  it("PUT /api/backend/[...path] forwards Authorization and returns 502 if upstream fails", async () => {
    mockGet.mockReturnValueOnce({ value: "tok-abc" });
    (global.fetch as jest.Mock).mockResolvedValueOnce(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "Content-Type": "application/json", "X-Request-ID": "req_up_1" },
      })
    );
    const req = new NextRequest("http://localhost:3000/api/backend/workspaces/ws_1/config", {
      method: "PUT",
      body: JSON.stringify({ ocr_enabled: false }),
      headers: { "Content-Type": "application/json", "X-Request-ID": "req_in_1" },
    });
    const res = await proxyPut(req, {
      params: Promise.resolve({ path: ["workspaces", "ws_1", "config"] }),
    });
    expect(res.status).toBe(200);
    expect(res.headers.get("X-Request-ID")).toBe("req_up_1");
    const [, init] = (global.fetch as jest.Mock).mock.calls[0];
    expect((init.headers as Headers).get("Authorization")).toBe("Bearer tok-abc");

    mockGet.mockReturnValueOnce({ value: "tok-abc" });
    (global.fetch as jest.Mock).mockRejectedValueOnce(new Error("ECONNREFUSED"));
    const delReq = new NextRequest("http://localhost:3000/api/backend/workspaces/ws_1", {
      method: "DELETE",
    });
    const errRes = await proxyDelete(delReq, {
      params: Promise.resolve({ path: ["workspaces", "ws_1"] }),
    });
    expect(errRes.status).toBe(502);
    const errJson = await errRes.json();
    expect(errJson.error.code).toBe("UPSTREAM_UNAVAILABLE");
  });
});
