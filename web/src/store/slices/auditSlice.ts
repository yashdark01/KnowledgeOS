import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { AuditEvent } from "@/lib/types";

interface AuditState {
  events: AuditEvent[];
  loading: boolean;
  error: string | null;
}

const initialState: AuditState = {
  events: [],
  loading: false,
  error: null,
};

export const fetchAuditEventsThunk = createAsyncThunk(
  "audit/fetch",
  async (tenantId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<AuditEvent[]>(`/tenants/${tenantId}/audit-events`);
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
      });
  },
});

export default auditSlice.reducer;
