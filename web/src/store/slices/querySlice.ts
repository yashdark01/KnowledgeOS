import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type {
  Citation,
  CrossWorkspaceCitation,
  QueryRecord,
  RetrievalMode,
} from "@/lib/types";

interface QueryState {
  history: QueryRecord[];
  evidence: Citation[];
  crossWorkspaceResults: CrossWorkspaceCitation[];
  loading: boolean;
  submitting: boolean;
  error: string | null;
}

const initialState: QueryState = {
  history: [],
  evidence: [],
  crossWorkspaceResults: [],
  loading: false,
  submitting: false,
  error: null,
};

export const fetchQueryHistoryThunk = createAsyncThunk(
  "queries/fetchHistory",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<QueryRecord[]>(`/workspaces/${workspaceId}/queries`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const askQueryThunk = createAsyncThunk(
  "queries/ask",
  async (
    payload: { workspaceId: string; question: string; mode: RetrievalMode },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<QueryRecord>(
        `/workspaces/${payload.workspaceId}/queries`,
        { question: payload.question, mode: payload.mode }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const submitFeedbackThunk = createAsyncThunk(
  "queries/feedback",
  async (
    payload: { queryId: string; rating: "up" | "down"; comment?: string },
    { rejectWithValue }
  ) => {
    try {
      await apiClient.post(`/queries/${payload.queryId}/feedback`, {
        rating: payload.rating,
        comment: payload.comment ?? "",
      });
      return payload;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const searchEvidenceThunk = createAsyncThunk(
  "queries/searchEvidence",
  async (
    payload: { workspaceId: string; query: string; mode: RetrievalMode },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<Citation[]>(
        `/workspaces/${payload.workspaceId}/search`,
        { query: payload.query, mode: payload.mode }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const searchCrossWorkspaceThunk = createAsyncThunk(
  "queries/searchCrossWorkspace",
  async (
    payload: {
      tenantId: string;
      query: string;
      workspace_ids?: string[];
      mode: RetrievalMode;
      limit?: number;
    },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<CrossWorkspaceCitation[]>(
        `/tenants/${payload.tenantId}/search`,
        {
          query: payload.query,
          workspace_ids: payload.workspace_ids,
          mode: payload.mode,
          limit: payload.limit ?? 20,
        }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

const querySlice = createSlice({
  name: "queries",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchQueryHistoryThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchQueryHistoryThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.history = a.payload;
      })
      .addCase(fetchQueryHistoryThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load query history.");
      })
      .addCase(askQueryThunk.pending, (s) => {
        s.submitting = true;
        s.error = null;
      })
      .addCase(askQueryThunk.fulfilled, (s, a) => {
        s.submitting = false;
        s.history.unshift(a.payload);
      })
      .addCase(askQueryThunk.rejected, (s, a) => {
        s.submitting = false;
        s.error = String(a.payload ?? "Query failed.");
      })
      .addCase(searchEvidenceThunk.pending, (s) => {
        s.submitting = true;
        s.error = null;
      })
      .addCase(searchEvidenceThunk.fulfilled, (s, a) => {
        s.submitting = false;
        s.evidence = a.payload;
      })
      .addCase(searchEvidenceThunk.rejected, (s, a) => {
        s.submitting = false;
        s.error = String(a.payload ?? "Evidence search failed.");
      })
      .addCase(searchCrossWorkspaceThunk.pending, (s) => {
        s.submitting = true;
        s.error = null;
      })
      .addCase(searchCrossWorkspaceThunk.fulfilled, (s, a) => {
        s.submitting = false;
        s.crossWorkspaceResults = a.payload;
      })
      .addCase(searchCrossWorkspaceThunk.rejected, (s, a) => {
        s.submitting = false;
        s.error = String(a.payload ?? "Cross-workspace search failed.");
      });
  },
});

export default querySlice.reducer;
