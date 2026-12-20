import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { configureStore } from "@reduxjs/toolkit";
import authReducer from "@/store/slices/authSlice";
import tenantReducer from "@/store/slices/tenantSlice";
import workspaceReducer from "@/store/slices/workspaceSlice";
import documentReducer from "@/store/slices/documentSlice";
import queryReducer from "@/store/slices/querySlice";
import auditReducer from "@/store/slices/auditSlice";
import { AppHeader } from "@/components/app-header";
import SignInPage from "@/app/(auth)/sign-in/page";
import { authClient } from "@/lib/axios";

const mockPush = jest.fn();
jest.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush, replace: jest.fn(), refresh: jest.fn() }),
  usePathname: () => "/dashboard",
  useSearchParams: () => new URLSearchParams("callbackUrl=/workspaces/ws_1/documents"),
}));

jest.mock("sonner", () => ({
  toast: { success: jest.fn(), error: jest.fn() },
}));

jest.mock("@/lib/axios", () => ({
  apiClient: { get: jest.fn(), post: jest.fn(), put: jest.fn(), delete: jest.fn() },
  authClient: { get: jest.fn(), post: jest.fn() },
  extractApiError: (e: unknown) => (e instanceof Error ? e.message : "Error"),
}));

function renderWithStore(ui: React.ReactElement, preloadedUser?: Record<string, unknown>) {
  const store = configureStore({
    reducer: {
      auth: authReducer,
      tenant: tenantReducer,
      workspace: workspaceReducer,
      document: documentReducer,
      query: queryReducer,
      audit: auditReducer,
    },
    preloadedState: preloadedUser
      ? {
          auth: {
            user: preloadedUser as never,
            hydrated: true,
            loading: false,
            error: null,
          },
        }
      : undefined,
  });
  return { store, ...render(<Provider store={store}>{ui}</Provider>) };
}

describe("Frontend UI components", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("AppHeader renders brand, nav links, and authenticated user name", () => {
    renderWithStore(<AppHeader />, {
      user_id: "u1",
      email: "yash@acme.com",
      full_name: "Yash",
    });
    expect(screen.getByText("KnowledgeOS")).toBeInTheDocument();
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
    expect(screen.getByText("Audit Logs")).toBeInTheDocument();
    expect(screen.getByText("Yash")).toBeInTheDocument();
  });

  it("SignInPage submits credentials and navigates to sanitized callbackUrl", async () => {
    (authClient.post as jest.Mock).mockResolvedValueOnce({
      data: { user: { user_id: "u1", email: "a@acme.com", full_name: "Alice" } },
    });
    const user = userEvent.setup();
    renderWithStore(<SignInPage />);

    await user.type(screen.getByLabelText(/email/i), "a@acme.com");
    await user.type(screen.getByLabelText(/^password$/i), "Password123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(authClient.post).toHaveBeenCalledWith("/login", {
        email: "a@acme.com",
        password: "Password123!",
      });
      expect(mockPush).toHaveBeenCalledWith("/workspaces/ws_1/documents");
    });
  });
});
