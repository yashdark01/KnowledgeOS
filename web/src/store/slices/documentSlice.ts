import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { DocumentRecord } from "@/lib/types";

interface DocumentState {
  items: DocumentRecord[];
  loading: boolean;
  error: string | null;
}

const initialState: DocumentState = {
  items: [],
  loading: false,
  error: null,
};

export const fetchDocumentsThunk = createAsyncThunk(
  "documents/fetchAll",
  async (workspaceId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<DocumentRecord[]>(
        `/workspaces/${workspaceId}/documents`
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const registerDocumentThunk = createAsyncThunk(
  "documents/register",
  async (
    payload: { workspaceId: string; filename: string; mime_type: string; content: string },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<DocumentRecord>(
        `/workspaces/${payload.workspaceId}/documents`,
        {
          filename: payload.filename,
          mime_type: payload.mime_type,
          content: payload.content,
        }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const retryDocumentThunk = createAsyncThunk(
  "documents/retry",
  async (documentId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<DocumentRecord>(`/documents/${documentId}/retry`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const reprocessDocumentThunk = createAsyncThunk(
  "documents/reprocess",
  async (documentId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<DocumentRecord>(`/documents/${documentId}/reprocess`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const deleteDocumentThunk = createAsyncThunk(
  "documents/delete",
  async (documentId: string, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/documents/${documentId}`);
      return documentId;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

const documentSlice = createSlice({
  name: "documents",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchDocumentsThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(fetchDocumentsThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.items = a.payload;
      })
      .addCase(fetchDocumentsThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Failed to load documents.");
      })
      .addCase(registerDocumentThunk.fulfilled, (s, a) => {
        s.items.unshift(a.payload);
      })
      .addCase(retryDocumentThunk.fulfilled, (s, a) => {
        const idx = s.items.findIndex((d) => d.document_id === a.payload.document_id);
        if (idx >= 0) s.items[idx] = a.payload;
      })
      .addCase(reprocessDocumentThunk.fulfilled, (s, a) => {
        const idx = s.items.findIndex((d) => d.document_id === a.payload.document_id);
        if (idx >= 0) s.items[idx] = a.payload;
      })
      .addCase(deleteDocumentThunk.fulfilled, (s, a) => {
        s.items = s.items.filter((d) => d.document_id !== a.payload);
      });
  },
});

export default documentSlice.reducer;
