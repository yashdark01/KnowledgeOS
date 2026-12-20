import { configureStore } from "@reduxjs/toolkit";
import queryReducer, { searchCrossWorkspaceThunk } from "@/store/slices/querySlice";
import documentReducer, { bulkUploadDocumentsThunk } from "@/store/slices/documentSlice";
import workspaceReducer, {
  createConnectorThunk,
  deleteConnectorThunk,
  fetchConnectorsThunk,
  syncConnectorThunk,
} from "@/store/slices/workspaceSlice";
import { apiClient } from "@/lib/axios";

jest.mock("@/lib/axios", () => {
  const actual = jest.requireActual("@/lib/axios");
  return {
    ...actual,
    apiClient: {
      get: jest.fn(),
      post: jest.fn(),
      delete: jest.fn(),
    },
  };
});

describe("Top-3 completion Redux thunks", () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it("searchCrossWorkspaceThunk stores workspace-tagged citations", async () => {
    const store = configureStore({ reducer: { queries: queryReducer } });
    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: [
        {
          document_id: "doc_1",
          snippet: "Leave policy",
          workspace_id: "ws_hr",
          workspace_name: "HR",
        },
      ],
    });
    await store.dispatch(
      searchCrossWorkspaceThunk({ tenantId: "ten_1", query: "leave", mode: "hybrid" })
    );
    expect(store.getState().queries.crossWorkspaceResults).toHaveLength(1);
    expect(store.getState().queries.crossWorkspaceResults[0].workspace_name).toBe("HR");
  });

  it("bulkUploadDocumentsThunk posts multipart form and returns summary", async () => {
    const store = configureStore({ reducer: { documents: documentReducer } });
    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { total: 2, succeeded: 1, failed: 1, results: [] },
    });
    const res = await store.dispatch(
      bulkUploadDocumentsThunk({
        workspaceId: "ws_1",
        files: [new File(["a"], "a.txt", { type: "text/plain" })],
      })
    );
    expect(bulkUploadDocumentsThunk.fulfilled.match(res)).toBe(true);
  });

  it("connector thunks support create, list, sync, and delete", async () => {
    const store = configureStore({ reducer: { workspace: workspaceReducer } });
    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { connector_id: "conn_1", name: "Feed", connector_type: "https_url" },
    });
    const created = await store.dispatch(
      createConnectorThunk({
        workspaceId: "ws_1",
        name: "Feed",
        connector_type: "https_url",
        config: { urls: ["https://example.com/a.txt"] },
      })
    );
    expect(createConnectorThunk.fulfilled.match(created)).toBe(true);

    (apiClient.get as jest.Mock).mockResolvedValueOnce({ data: [{ connector_id: "conn_1" }] });
    await store.dispatch(fetchConnectorsThunk("ws_1"));

    (apiClient.post as jest.Mock).mockResolvedValueOnce({
      data: { connector_id: "conn_1", fetched: 1, ingested: 1, failed: 0, errors: [] },
    });
    const synced = await store.dispatch(syncConnectorThunk("conn_1"));
    expect(syncConnectorThunk.fulfilled.match(synced)).toBe(true);

    (apiClient.delete as jest.Mock).mockResolvedValueOnce({ data: { deleted: true } });
    const deleted = await store.dispatch(deleteConnectorThunk("conn_1"));
    expect(deleteConnectorThunk.fulfilled.match(deleted)).toBe(true);
  });
});
