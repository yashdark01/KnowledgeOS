import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { Workspace, WorkspaceAnalytics, WorkspaceMember } from "@/lib/types";

interface WorkspaceState {
  current: Workspace | null;
  members: WorkspaceMember[];
  analytics: WorkspaceAnalytics | null;
  loading: boolean;
  error: string | null;
}

const initialState: WorkspaceState = {
  current: null,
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
      });
  },
});

export default workspaceSlice.reducer;
