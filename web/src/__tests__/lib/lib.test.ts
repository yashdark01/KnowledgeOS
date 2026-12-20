import { AxiosError, AxiosHeaders } from "axios";
import { sanitizeCallbackUrl } from "@/lib/auth-config";
import { apiClient, extractApiError } from "@/lib/axios";
import { cn } from "@/lib/utils";

describe("sanitizeCallbackUrl", () => {
  it("allows safe relative paths and query strings", () => {
    expect(sanitizeCallbackUrl("/dashboard")).toBe("/dashboard");
    expect(sanitizeCallbackUrl("/workspaces/ws_1/documents?tab=all")).toBe(
      "/workspaces/ws_1/documents?tab=all"
    );
  });

  it("rejects open-redirect vectors including backslashes", () => {
    expect(sanitizeCallbackUrl("//evil.com")).toBe("/dashboard");
    expect(sanitizeCallbackUrl("https://evil.com")).toBe("/dashboard");
    expect(sanitizeCallbackUrl("http://evil.com/path")).toBe("/dashboard");
    expect(sanitizeCallbackUrl("/\\evil.com")).toBe("/dashboard");
    expect(sanitizeCallbackUrl("dashboard")).toBe("/dashboard");
    expect(sanitizeCallbackUrl(null)).toBe("/dashboard");
    expect(sanitizeCallbackUrl(undefined, "/sign-in")).toBe("/sign-in");
  });
});

describe("extractApiError", () => {
  it("extracts standardized error.message", () => {
    const err = new AxiosError("fail", "ERR_BAD_REQUEST", undefined, undefined, {
      status: 400,
      statusText: "Bad Request",
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { error: { code: "BAD_REQUEST", message: "OCR is disabled." } },
    });
    expect(extractApiError(err)).toBe("OCR is disabled.");
  });

  it("extracts FastAPI detail string", () => {
    const err = new AxiosError("fail", "ERR_BAD_REQUEST", undefined, undefined, {
      status: 422,
      statusText: "Unprocessable Entity",
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { detail: "Invalid email address" },
    });
    expect(extractApiError(err)).toBe("Invalid email address");
  });

  it("falls back cleanly for generic errors and unknowns", () => {
    expect(extractApiError(new Error("boom"))).toBe("boom");
    expect(extractApiError("weird")).toBe("Unexpected error.");
  });
});

describe("apiClient interceptors", () => {
  it("uses same-origin BFF baseURL with credentials", () => {
    expect(apiClient.defaults.baseURL).toBe("/api/backend");
    expect(apiClient.defaults.withCredentials).toBe(true);
  });
});

describe("cn utility", () => {
  it("merges Tailwind classes and resolves conflicts", () => {
    expect(cn("px-2 py-1", "px-4")).toBe("py-1 px-4");
  });
});
