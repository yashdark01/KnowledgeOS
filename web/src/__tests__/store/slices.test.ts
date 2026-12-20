import { configureStore } from "@reduxjs/toolkit";
import authReducer, {
  clearAuthError,
  loginThunk,
  logoutThunk,
  setUser,
} from "@/store/slices/authSlice";
import tenantReducer, {
  createTenantThunk,
  fetchTenantsThunk,
} from "@/store/slices/tenantSlice";
import workspaceReducer, {
  fetchMembersThunk,
  fetchWorkspaceConfigThunk,
} from "@/store/slices/workspaceSlice";
import documentReducer, {
  deleteDocumentThunk,
  fetchDocumentsThunk,
} from "@/store/slices/documentSlice";
import queryReducer, {
  askQueryThunk,
  searchEvidenceThunk,
} from "@/store/slices/querySlice";
import auditReducer, {
  fetchAuditEventsThunk,
  fetchUsageSummaryThunk,
} from "@/store/slices/auditSlice";
import { apiClient, authClient } from "@/lib/axios";

jest.mock("@/lib/axios", () => {
  const actual = jest.requireActual("@/lib/axios");
  return {
    ...actual,
    apiClient: {
      get: jest.fn(),
      post: jest.fn(),
      put: jest.fn(),
      patch: jest.fn(),
      delete: jest.fn(),
      defaults: { baseURL: "/api/backend", withCredentials: true },
    },
    authClient: {
      get: jest.fn(),
      post: jest.fn(),
      defaults: { baseURL: "/api/auth", withCredentials: true },
    },
  };
});

function makeStore() {
  return configureStore({
    reducer: {
      auth: authReducer,
      tenant: tenantReducer,
      workspace: workspaceReducer,
      document: documentReducer,
      query: queryReducer,
      audit: auditReducer,
    },
  });
}

describe("Redux slices & thunks", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("authSlice handles setUser, clearAuthError, loginThunk, and logoutThunk", async () => {
    const store = makeStore();
    store.dispatch(setUser({ user_id: "u1", email: "u@acme.com", full_name: "U" } as never));
    expect(store.getState().auth.user?.email).toBe("u@acme.com");

    (authClient.post as jest.Mock).mockResolvedValueOnce({
      data: { user: { user_id: "u2", email: "a@acme.com", full_name: "Alice" } },
    });
    await store.dispatch(loginThunk({ email: "a@acme.com", password: "Password123!" }));
    expect(store.getState().auth.user?.user_id).toBe("u2");

    store.dispatch(clearAuthError());
    expect(store.getState().auth.error).toBeNull();

    (authClient.post as jest.Mock).mockResolvedValueOnce({ data: { ok: true } });
    await store.dispatch(logoutThunk());
    expect(store.getState().auth.user).toBeNull();
  });

  it("tenantSlice fetches and creates tenants", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: [{ tenant_id: "ten_1", name: "Acme", status: "active" }],
    });
    await store.dispatch(fetchTenantsThunk());
    expect(store.getState().tenant.tenants).toHaveLength(1);

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { tenant_id: "ten_2", name: "Beta", status: "active" },
    });
    await store.dispatch(createTenantThunk({ name: "Beta" }));
    expect(store.getState().tenant.tenants).toHaveLength(2);
  });

  it("workspaceSlice fetches members and workspace config", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock)
      .mockResolvedValueOnce({
        data: [{ user_id: "u1", role: "workspace_admin", email: "a@acme.com" }],
      })
      .mockResolvedValueOnce({
        data: { ocr_enabled: true, default_retrieval_mode: "hybrid" },
      });
    await store.dispatch(fetchMembersThunk("ws_1"));
    await store.dispatch(fetchWorkspaceConfigThunk("ws_1"));
    expect(store.getState().workspace.members).toHaveLength(1);
    expect(store.getState().workspace.config?.ocr_enabled).toBe(true);
  });

  it("documentSlice fetches and deletes documents", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: [{ document_id: "doc_1", filename: "a.txt", status: "indexed" }],
    });
    await store.dispatch(fetchDocumentsThunk("ws_1"));
    expect(store.getState().document.items).toHaveLength(1);

    (apiClient.delete as jest.Mock).mockResolvedValueOnce({ data: {} });
    await store.dispatch(deleteDocumentThunk("doc_1"));
    expect(store.getState().document.items).toHaveLength(0);
  });

  it("querySlice handles askQueryThunk and searchEvidenceThunk", async () => {
    const store = makeStore();
    (apiClient.post as jest.Mock)
      .mockResolvedValueOnce({
        data: { query_id: "q_1", answer: "42", citations: [], mode: "hybrid" },
      })
      .mockResolvedValueOnce({
        data: { citations: [{ document_id: "doc_1", snippet: "match" }] },
      });
    await store.dispatch(
      askQueryThunk({ workspaceId: "ws_1", question: "meaning?", mode: "hybrid" })
    );
    expect(store.getState().query.history[0]?.answer).toBe("42");

    await store.dispatch(
      searchEvidenceThunk({ workspaceId: "ws_1", query: "match", mode: "hybrid" })
    );
    expect(store.getState().query.evidence).toBeDefined();
  });

  it("auditSlice fetches audit events and usage summary", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock)
      .mockResolvedValueOnce({
        data: [{ event_id: "evt_1", action: "document.created" }],
      })
      .mockResolvedValueOnce({
        data: { total_documents: 3, total_queries: 5, total_storage_bytes: 1024 },
      });
    await store.dispatch(fetchAuditEventsThunk({ tenantId: "ten_1" }));
    await store.dispatch(fetchUsageSummaryThunk("ten_1"));
    expect(store.getState().audit.events).toHaveLength(1);
    expect(store.getState().audit.usage).toBeDefined();
  });
});
