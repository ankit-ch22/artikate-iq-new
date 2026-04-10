import { startTest, submitTest } from '../../api/cognitiveTest';
/* eslint-disable @typescript-eslint/no-explicit-any */
import { call, put, takeLatest } from "redux-saga/effects";

export const Actions = {
  startTest: "start-test/",
  submitTest: "submit-test/"
};

function* startTestSaga(action: any): Generator<any, void, any> {
  try {
    yield put({ type: Actions.startTest + "pending" });
    const data = yield call(startTest, action.payload);
    yield put({ type: Actions.startTest + "fulfilled", payload: data });
    
  } catch (err: any) {
    yield put({
      type: Actions.startTest + "rejected",
      payload: err.response?.data?.message || "Something went wrong",
    });
  }
}

function* submitTestSaga(action: any): Generator<any, void, any> {
  try {
    yield put({ type: Actions.submitTest + "pending" });
    console.log(action.payload)
    const data = yield call(submitTest, action.payload);
    yield put({ type: Actions.submitTest + "fulfilled", payload: data });
  } catch (err: any) {
    yield put({
      type: Actions.submitTest + "rejected",
      payload: err.response?.data?.message || "Something went wrong",
    });
  }
}

export default function* cognitiveTestSaga() {
  yield takeLatest(Actions.startTest + "request", startTestSaga);
    yield takeLatest(Actions.submitTest + "request", submitTestSaga);
}
