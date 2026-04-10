/* eslint-disable @typescript-eslint/no-explicit-any */
import { call, put, takeLatest } from "redux-saga/effects";
import { loginWithEmail } from "../../api/auth";

export const Actions = {
  login: "LOGIN/",
  // Aliases so authSlice action string references resolve correctly
  requestOtp: "LOGIN/",
  verifyOtp: "LOGIN/",
};

function* handleLogin(action: any): Generator<any, void, any> {
  try {
    yield put({ type: "LOGIN/pending" });
    const data = yield call(loginWithEmail, action.payload);

    // If a different user was previously logged in, clear their stale data
    const prevUser = JSON.parse(localStorage.getItem("user") || "null");
    if (prevUser && prevUser.userId && prevUser.userId !== data?.user?.userId) {
      localStorage.removeItem("testResults");
      localStorage.removeItem("chat");
    }

    if (data?.token) {
      localStorage.setItem("token", data.token);
    }
    yield put({ type: "LOGIN/fulfilled", payload: data });
  } catch (err: any) {
    yield put({
      type: "LOGIN/rejected",
      payload: err.response?.data?.message || "Login failed",
    });
  }
}

export default function* authSaga() {
  yield takeLatest("LOGIN/request", handleLogin);
}
