import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { AuditEvent, UsageSummary } from "@/lib/types";

interface AuditState {
  events: AuditEvent[];
  usage: UsageSummary | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuditState = {
  events: [],
  usage: null,
  loading: false,
  error: null,
};

export const fetchAuditEventsThunk = createAsyncThunk(
  "audit/fetch",
  async (
    payload: { tenantId: string; action?: string; workspaceId?: string },
    { rejectWithValue }
  ) => {
    try {
      const params: Record<string, string> = {};
      if (payload.action) params.action = payload.action;
      if (payload.workspaceId) params.workspace_id = payload.workspaceId;
      const { data } = await apiClient.get<AuditEvent[]>(
        `/tenants/${payload.tenantId}/audit-events`,
        { params }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchUsageSummaryThunk = createAsyncThunk(
  "audit/fetchUsage",
  async (tenantId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<UsageSummary>(`/tenants/${tenantId}/usage`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

const auditSlice = createSlice({
  name: "audit",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchAuditEventsThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchAuditEventsThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.events = a.payload;
      })
      .addCase(fetchAuditEventsThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load audit events.");
      })
      .addCase(fetchUsageSummaryThunk.fulfilled, (s, a) => {
        s.usage = a.payload;
      });
  },
});

export default auditSlice.reducer;
