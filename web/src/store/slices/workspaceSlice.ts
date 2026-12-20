import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type {
  RetrievalMode,
  Workspace,
  WorkspaceAnalytics,
  WorkspaceKnowledgeConfig,
  WorkspaceMember,
} from "@/lib/types";

interface WorkspaceState {
  current: Workspace | null;
  config: WorkspaceKnowledgeConfig | null;
  members: WorkspaceMember[];
  analytics: WorkspaceAnalytics | null;
  loading: boolean;
  error: string | null;
}

const initialState: WorkspaceState = {
  current: null,
  config: null,
  members: [],
  analytics: null,
  loading: false,
  error: null,
};

export const fetchWorkspaceThunk = createAsyncThunk(
  "workspace/fetch",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<Workspace>(`/workspaces/${workspaceId}`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const updateWorkspaceThunk = createAsyncThunk(
  "workspace/update",
  async (
    payload: { workspaceId: string; name?: string; description?: string; category?: string },
    { rejectWithValue }
  ) => {
    try {
      const { workspaceId, ...body } = payload;
      const { data } = await apiClient.patch<Workspace>(`/workspaces/${workspaceId}`, body);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchMembersThunk = createAsyncThunk(
  "workspace/fetchMembers",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<WorkspaceMember[]>(
        `/workspaces/${workspaceId}/members`
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const addMemberThunk = createAsyncThunk(
  "workspace/addMember",
  async (payload: { workspaceId: string; email: string; role: string }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<WorkspaceMember>(
        `/workspaces/${payload.workspaceId}/members`,
        { email: payload.email, role: payload.role }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const removeMemberThunk = createAsyncThunk(
  "workspace/removeMember",
  async (payload: { workspaceId: string; userId: string }, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/workspaces/${payload.workspaceId}/members/${payload.userId}`);
      return payload.userId;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchAnalyticsThunk = createAsyncThunk(
  "workspace/fetchAnalytics",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<WorkspaceAnalytics>(
        `/workspaces/${workspaceId}/analytics`
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchWorkspaceConfigThunk = createAsyncThunk(
  "workspace/fetchConfig",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<WorkspaceKnowledgeConfig>(
        `/workspaces/${workspaceId}/config`
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const updateWorkspaceConfigThunk = createAsyncThunk(
  "workspace/updateConfig",
  async (
    payload: {
      workspaceId: string;
      default_retrieval_mode: RetrievalMode;
      llm_model_alias: string;
      embedding_model_alias: string;
      ocr_enabled: boolean;
      retention_days: number;
    },
    { rejectWithValue }
  ) => {
    try {
      const { workspaceId, ...body } = payload;
      const { data } = await apiClient.put<WorkspaceKnowledgeConfig>(
        `/workspaces/${workspaceId}/config`,
        body
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const archiveWorkspaceThunk = createAsyncThunk(
  "workspace/archive",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<Workspace>(`/workspaces/${workspaceId}/archive`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchConnectorsThunk = createAsyncThunk(
  "workspace/fetchConnectors",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<
        import("@/lib/types").ExternalConnector[]
      >(`/workspaces/${workspaceId}/connectors`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const createConnectorThunk = createAsyncThunk(
  "workspace/createConnector",
  async (
    payload: {
      workspaceId: string;
      name: string;
      connector_type: import("@/lib/types").ConnectorType;
      config: Record<string, unknown>;
    },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<import("@/lib/types").ExternalConnector>(
        `/workspaces/${payload.workspaceId}/connectors`,
        {
          name: payload.name,
          connector_type: payload.connector_type,
          config: payload.config,
        }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const syncConnectorThunk = createAsyncThunk(
  "workspace/syncConnector",
  async (connectorId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<import("@/lib/types").ConnectorSyncResult>(
        `/connectors/${connectorId}/sync`
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const deleteConnectorThunk = createAsyncThunk(
  "workspace/deleteConnector",
  async (connectorId: string, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/connectors/${connectorId}`);
      return connectorId;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

const workspaceSlice = createSlice({
  name: "workspace",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchWorkspaceThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchWorkspaceThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.current = a.payload;
      })
      .addCase(fetchWorkspaceThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load workspace.");
      })
      .addCase(updateWorkspaceThunk.fulfilled, (s, a) => {
        s.current = a.payload;
      })
      .addCase(fetchMembersThunk.fulfilled, (s, a) => {
        s.members = a.payload;
      })
      .addCase(addMemberThunk.fulfilled, (s, a) => {
        const idx = s.members.findIndex((m) => m.user_id === a.payload.user_id);
        if (idx >= 0) s.members[idx] = a.payload;
        else s.members.push(a.payload);
      })
      .addCase(removeMemberThunk.fulfilled, (s, a) => {
        s.members = s.members.filter((m) => m.user_id !== a.payload);
      })
      .addCase(fetchAnalyticsThunk.fulfilled, (s, a) => {
        s.analytics = a.payload;
      })
      .addCase(fetchWorkspaceConfigThunk.fulfilled, (s, a) => {
        s.config = a.payload;
      })
      .addCase(updateWorkspaceConfigThunk.fulfilled, (s, a) => {
        s.config = a.payload;
      })
      .addCase(archiveWorkspaceThunk.fulfilled, (s, a) => {
        s.current = a.payload;
      });
  },
});

export default workspaceSlice.reducer;
