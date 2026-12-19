import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { Tenant, Workspace } from "@/lib/types";

interface TenantState {
  tenants: Tenant[];
  workspaces: Workspace[];
  loading: boolean;
  error: string | null;
}

const initialState: TenantState = {
  tenants: [],
  workspaces: [],
  loading: false,
  error: null,
};

export const fetchTenantsThunk = createAsyncThunk("tenant/fetchAll", async (_, { rejectWithValue }) => {
  try {
    const { data } = await apiClient.get<Tenant[]>("/tenants");
    return data;
  } catch (err) {
    return rejectWithValue(extractApiError(err));
  }
});

export const createTenantThunk = createAsyncThunk(
  "tenant/create",
  async (payload: { name: string }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<Tenant>("/tenants", payload);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchWorkspacesThunk = createAsyncThunk(
  "tenant/fetchWorkspaces",
  async (tenantId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<Workspace[]>(`/tenants/${tenantId}/workspaces`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const createWorkspaceThunk = createAsyncThunk(
  "tenant/createWorkspace",
  async (
    payload: { tenantId: string; name: string; category: string; description?: string },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<Workspace>(
        `/tenants/${payload.tenantId}/workspaces`,
        {
          name: payload.name,
          category: payload.category,
          description: payload.description ?? "",
        }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

const tenantSlice = createSlice({
  name: "tenant",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchTenantsThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchTenantsThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.tenants = a.payload;
      })
      .addCase(fetchTenantsThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load tenants.");
      })
      .addCase(createTenantThunk.fulfilled, (s, a) => {
        s.tenants.unshift(a.payload);
      })
      .addCase(fetchWorkspacesThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchWorkspacesThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.workspaces = a.payload;
      })
      .addCase(fetchWorkspacesThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load workspaces.");
      })
      .addCase(createWorkspaceThunk.fulfilled, (s, a) => {
        s.workspaces.unshift(a.payload);
      });
  },
});

export default tenantSlice.reducer;
