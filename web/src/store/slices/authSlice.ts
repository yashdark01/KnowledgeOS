import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiClient, extractApiError, getStoredToken, setStoredToken } from "@/lib/axios";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  token: string | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  user: null,
  token: null,
  loading: false,
  error: null,
};

export const registerThunk = createAsyncThunk(
  "auth/register",
  async (
    payload: { email: string; password: string; full_name: string },
    { rejectWithValue }
  ) => {
    try {
      const { data } = await apiClient.post<{ access_token: string; user: User }>(
        "/auth/register",
        payload
      );
      setStoredToken(data.access_token);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const loginThunk = createAsyncThunk(
  "auth/login",
  async (payload: { email: string; password: string }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post<{ access_token: string; user: User }>(
        "/auth/login",
        payload
      );
      setStoredToken(data.access_token);
      return data;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const fetchMeThunk = createAsyncThunk("auth/me", async (_, { rejectWithValue }) => {
  try {
    const token = getStoredToken();
    if (!token) return rejectWithValue("Not authenticated");
    const { data } = await apiClient.get<User>("/auth/me");
    return { user: data, token };
  } catch (err) {
    return rejectWithValue(extractApiError(err));
  }
});

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    logout(state) {
      state.user = null;
      state.token = null;
      state.error = null;
      setStoredToken(null);
    },
    clearAuthError(state) {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(registerThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(registerThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.user = a.payload.user;
        s.token = a.payload.access_token;
      })
      .addCase(registerThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Registration failed.");
      })
      .addCase(loginThunk.pending, (s) => {
        s.loading = true;
        s.error = null;
      })
      .addCase(loginThunk.fulfilled, (s, a) => {
        s.loading = false;
        s.user = a.payload.user;
        s.token = a.payload.access_token;
      })
      .addCase(loginThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Login failed.");
      })
      .addCase(fetchMeThunk.fulfilled, (s, a) => {
        s.user = a.payload.user;
        s.token = a.payload.token;
      })
      .addCase(fetchMeThunk.rejected, (s) => {
        s.user = null;
        s.token = null;
      });
  },
});

export const { logout, clearAuthError } = authSlice.actions;
export default authSlice.reducer;
