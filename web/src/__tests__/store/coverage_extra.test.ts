import { configureStore } from "@reduxjs/toolkit";
import { AxiosError, AxiosHeaders } from "axios";
import authReducer, { fetchMeThunk, registerThunk } from "@/store/slices/authSlice";
import tenantReducer, {
  createWorkspaceThunk,
  fetchWorkspacesThunk,
} from "@/store/slices/tenantSlice";
import workspaceReducer, {
  addMemberThunk,
  archiveWorkspaceThunk,
  fetchAnalyticsThunk,
  fetchWorkspaceThunk,
  removeMemberThunk,
  updateWorkspaceConfigThunk,
  updateWorkspaceThunk,
} from "@/store/slices/workspaceSlice";
import documentReducer, {
  fetchDocumentStatusThunk,
  fetchDocumentVersionsThunk,
  registerDocumentThunk,
  reprocessDocumentThunk,
  retryDocumentThunk,
  uploadDocumentFileThunk,
} from "@/store/slices/documentSlice";
import queryReducer, {
  fetchQueryHistoryThunk,
  submitFeedbackThunk,
} from "@/store/slices/querySlice";
import auditReducer from "@/store/slices/auditSlice";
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
    },
    authClient: {
      get: jest.fn(),
      post: jest.fn(),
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

const axiosFail = (msg: string) =>
  new AxiosError(msg, "ERR_BAD_REQUEST", undefined, undefined, {
    status: 400,
    statusText: "Bad Request",
    headers: {},
    config: { headers: new AxiosHeaders() },
    data: { error: { message: msg } },
  });

describe("Extended Redux thunk & branch coverage", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("covers authSlice registerThunk & fetchMeThunk fulfilled/rejected", async () => {
    const store = makeStore();
    (authClient.post as jest.Mock).mockResolvedValueOnce({
      data: { user: { user_id: "u1", email: "r@acme.com", full_name: "Reg" } },
    });
    await store.dispatch(
      registerThunk({ email: "r@acme.com", password: "Password123!", full_name: "Reg" })
    );
    expect(store.getState().auth.user?.email).toBe("r@acme.com");

    (authClient.get as jest.Mock).mockResolvedValueOnce({
      data: { user: { user_id: "u1", email: "r@acme.com", full_name: "Reg" } },
    });
    await store.dispatch(fetchMeThunk());
    expect(store.getState().auth.user?.email).toBe("r@acme.com");

    (authClient.post as jest.Mock).mockRejectedValueOnce(axiosFail("Email exists"));
    await store.dispatch(
      registerThunk({ email: "r@acme.com", password: "Password123!", full_name: "Reg" })
    );
    expect(store.getState().auth.error).toBe("Email exists");

    (authClient.get as jest.Mock).mockRejectedValueOnce(axiosFail("Expired"));
    await store.dispatch(fetchMeThunk());
    expect(store.getState().auth.user).toBeNull();
  });

  it("covers tenantSlice workspace fetch/create & error branch", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: [{ workspace_id: "ws_1", tenant_id: "ten_1", name: "Eng" }],
    });
    await store.dispatch(fetchWorkspacesThunk("ten_1"));
    expect(store.getState().tenant.workspaces).toHaveLength(1);

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { workspace_id: "ws_2", tenant_id: "ten_1", name: "Ops" },
    });
    await store.dispatch(createWorkspaceThunk({ tenantId: "ten_1", name: "Ops", category: "general" }));
    expect(store.getState().tenant.workspaces).toHaveLength(2);

    (apiClient.get as jest.Mock).mockRejectedValueOnce(axiosFail("DB error"));
    await store.dispatch(fetchWorkspacesThunk("ten_1"));
    expect(store.getState().tenant.error).toBe("DB error");
  });

  it("covers workspaceSlice CRUD, members, analytics, config, and archive", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: { workspace_id: "ws_1", tenant_id: "ten_1", name: "Eng" },
    });
    await store.dispatch(fetchWorkspaceThunk("ws_1"));
    (apiClient.patch as jest.Mock).mockResolvedValueOnce({
      data: { workspace_id: "ws_1", tenant_id: "ten_1", name: "Eng2" },
    });
    await store.dispatch(updateWorkspaceThunk({ workspaceId: "ws_1", name: "Eng2" }));
    expect(store.getState().workspace.current?.name).toBe("Eng2");

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { user_id: "u2", email: "m@acme.com", role: "reader" },
    });
    await store.dispatch(addMemberThunk({ workspaceId: "ws_1", email: "m@acme.com", role: "reader" }));
    expect(store.getState().workspace.members).toHaveLength(1);

    (apiClient.delete as jest.Mock).mockResolvedValueOnce({ data: {} });
    await store.dispatch(removeMemberThunk({ workspaceId: "ws_1", userId: "u2" }));
    expect(store.getState().workspace.members).toHaveLength(0);

    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: { total_documents: 2, total_queries: 4 },
    });
    await store.dispatch(fetchAnalyticsThunk("ws_1"));
    expect(store.getState().workspace.analytics?.total_documents).toBe(2);

    (apiClient.put as jest.Mock).mockResolvedValueOnce({
      data: { ocr_enabled: false, default_retrieval_mode: "vector" },
    });
    await store.dispatch(
      updateWorkspaceConfigThunk({
        workspaceId: "ws_1",
        ocr_enabled: false,
        default_retrieval_mode: "vector",
        llm_model_alias: "kos-chat-free",
        embedding_model_alias: "kos-embed-free",
        retention_days: 90,
      })
    );
    expect(store.getState().workspace.config?.ocr_enabled).toBe(false);

    (apiClient.delete as jest.Mock).mockResolvedValueOnce({
      data: { workspace_id: "ws_1", status: "archived" },
    });
    await store.dispatch(archiveWorkspaceThunk("ws_1"));
    expect(store.getState().workspace.current).toBeDefined();
  });

  it("covers documentSlice register, upload, retry, reprocess, versions, status", async () => {
    const store = makeStore();
    const doc = {
      document_id: "doc_1",
      filename: "spec.txt",
      status: "queued",
      version: 1,
      error_message: "",
      updated_at: "2026-01-01T00:00:00Z",
    };
    (apiClient.post as jest.Mock).mockResolvedValueOnce({ data: doc });
    await store.dispatch(
      registerDocumentThunk({
        workspaceId: "ws_1",
        filename: "spec.txt",
        mime_type: "text/plain",
        content: "hello",
      })
    );
    expect(store.getState().document.items).toHaveLength(1);

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { ...doc, document_id: "doc_2" },
    });
    await store.dispatch(
      uploadDocumentFileThunk({
        workspaceId: "ws_1",
        file: new File(["abc"], "a.txt", { type: "text/plain" }),
      })
    );
    expect(store.getState().document.items).toHaveLength(2);

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { ...doc, status: "processing" },
    });
    await store.dispatch(retryDocumentThunk("doc_1"));

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { ...doc, version: 2, status: "indexed" },
    });
    await store.dispatch(reprocessDocumentThunk("doc_1"));

    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: [{ version_id: "v1", version: 1 }],
    });
    await store.dispatch(fetchDocumentVersionsThunk("doc_1"));
    expect(store.getState().document.versions).toHaveLength(1);

    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: {
        document_id: "doc_1",
        status: "indexed",
        version: 2,
        error_message: "",
        updated_at: "2026-01-02T00:00:00Z",
      },
    });
    await store.dispatch(fetchDocumentStatusThunk("doc_1"));
    expect(store.getState().document.items.find((d) => d.document_id === "doc_1")?.status).toBe(
      "indexed"
    );
  });

  it("covers querySlice fetchQueryHistoryThunk & submitFeedbackThunk", async () => {
    const store = makeStore();
    (apiClient.get as jest.Mock).mockResolvedValueOnce({
      data: [{ query_id: "q_1", answer: "ok", citations: [] }],
    });
    await store.dispatch(fetchQueryHistoryThunk("ws_1"));
    expect(store.getState().query.history).toHaveLength(1);

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { feedback_id: "fb_1", rating: 1, comment: "great" },
    });
    await store.dispatch(submitFeedbackThunk({ queryId: "q_1", rating: "up", comment: "great" }));
  });
});
