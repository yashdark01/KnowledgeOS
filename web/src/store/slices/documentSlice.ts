import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError } from "@/lib/axios";
import type { BulkUploadResponse, DocumentRecord, DocumentVersion } from "@/lib/types";

interface DocumentState {
  items: DocumentRecord[];
  versions: DocumentVersion[];
  loading: boolean;
  error: string | null;
}

const initialState: DocumentState = {
  items: [],
  versions: [],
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

export const uploadDocumentFileThunk = createAsyncThunk(
  "documents/uploadFile",
  async (payload: { workspaceId: string; file: File }, { rejectWithValue }) => {
    try {
      const form = new FormData();
      form.append("file", payload.file);
      const { data } = await apiClient.post<DocumentRecord>(
        `/workspaces/${payload.workspaceId}/documents/upload`,
        form,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const bulkUploadDocumentsThunk = createAsyncThunk(
  "documents/bulkUpload",
  async (payload: { workspaceId: string; files: File[] }, { rejectWithValue }) => {
    try {
      const form = new FormData();
      for (const file of payload.files) {
        form.append("files", file);
      }
      const { data } = await apiClient.post<BulkUploadResponse>(
        `/workspaces/${payload.workspaceId}/documents/bulk-upload`,
        form,
        { headers: { "Content-Type": "multipart/form-data" } }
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

export const fetchDocumentVersionsThunk = createAsyncThunk(
  "documents/fetchVersions",
  async (documentId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<DocumentVersion[]>(`/documents/${documentId}/versions`);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchDocumentStatusThunk = createAsyncThunk(
  "documents/fetchStatus",
  async (documentId: string, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get<{
        document_id: string;
        status: string;
        version: number;
        error_message: string;
        updated_at: string;
      }>(`/documents/${documentId}/status`);
      return data;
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
      .addCase(uploadDocumentFileThunk.fulfilled, (s, a) => {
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
      })
      .addCase(fetchDocumentVersionsThunk.fulfilled, (s, a) => {
        s.versions = a.payload;
      })
      .addCase(fetchDocumentStatusThunk.fulfilled, (s, a) => {
        const idx = s.items.findIndex((d) => d.document_id === a.payload.document_id);
        if (idx >= 0) {
          s.items[idx] = {
            ...s.items[idx],
            status: a.payload.status,
            version: a.payload.version,
            error_message: a.payload.error_message,
            updated_at: a.payload.updated_at,
          };
        }
      });
  },
});

export default documentSlice.reducer;
