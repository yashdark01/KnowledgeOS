import { createAsyncThunk, createSlice, type PayloadAction } from "@reduxjs/toolkit";
import { authClient, extractApiError } from "@/lib/axios";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  user: null,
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
      const { data } = await authClient.post<{ user: User }>("/register", payload);
      return data.user;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const loginThunk = createAsyncThunk(
  "auth/login",
  async (payload: { email: string; password: string }, { rejectWithValue }) => {
    try {
      const { data } = await authClient.post<{ user: User }>("/login", payload);
      return data.user;
    } catch (err) {
      return rejectWithValue(extractApiError(err));
    }
  }
);

export const logoutThunk = createAsyncThunk("auth/logout", async () => {
  await authClient.post("/logout");
});

export const fetchMeThunk = createAsyncThunk("auth/me", async (_, { rejectWithValue }) => {
  try {
    const { data } = await authClient.get<{ user: User }>("/me");
    return data.user;
  } catch (err) {
    return rejectWithValue(extractApiError(err));
  }
});

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    setUser(state, action: PayloadAction<User | null>) {
      state.user = action.payload;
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
        s.user = a.payload;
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
        s.user = a.payload;
      })
      .addCase(loginThunk.rejected, (s, a) => {
        s.loading = false;
        s.error = String(a.payload ?? "Login failed.");
      })
      .addCase(logoutThunk.fulfilled, (s) => {
        s.user = null;
        s.error = null;
      })
      .addCase(fetchMeThunk.fulfilled, (s, a) => {
        s.user = a.payload;
      })
      .addCase(fetchMeThunk.rejected, (s) => {
        s.user = null;
      });
  },
});

export const { setUser, clearAuthError } = authSlice.actions;
export default authSlice.reducer;
