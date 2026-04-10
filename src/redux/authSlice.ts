/* eslint-disable @typescript-eslint/no-explicit-any */
import { createAction, createSlice, type PayloadAction } from "@reduxjs/toolkit";

interface AuthState {
  isAuthenticated: boolean;
  user: any | null;
  loading: boolean;
  error: string | null;
}

const initialState: AuthState = {
  isAuthenticated: false,
  user: null,
  loading: false,
  error: null,
};

export const login = createAction<any>("LOGIN/request");

// Legacy aliases so LoginPage imports don't need changing
export const requestOtp = login;
export const verifyOtp = login;

const slice = createSlice({
  name: "authSlice",
  initialState,
  reducers: {
    logout: (state) => {
      state.isAuthenticated = false;
      state.user = null;
      state.error = null;
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      localStorage.removeItem("testResults");
      localStorage.removeItem("chat");
    },
  },
  extraReducers(builder) {
    builder
      .addCase("LOGIN/pending", (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase("LOGIN/fulfilled", (state, action) => {
        const payload = (action as unknown as PayloadAction<any>).payload;
        state.loading = false;
        state.user = payload.user;
        state.isAuthenticated = true;
        localStorage.setItem("user", JSON.stringify(payload.user));
      })
      .addCase("LOGIN/rejected", (state, action) => {
        state.loading = false;
        state.error = (action as unknown as PayloadAction<any>).payload;
      });
  },
});

export default slice.reducer;
export const { logout } = slice.actions;
