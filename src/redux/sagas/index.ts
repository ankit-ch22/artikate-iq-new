import { all } from "redux-saga/effects";
import authSaga from "./authSaga";
import chatSaga from "./chatSaga";
import cognitiveTestSaga from "./cognitiveTestSaga";


export default function* rootSaga() {
  yield all([
     ...authSaga(),
     ...cognitiveTestSaga(),
     ...chatSaga(),
  ]);
}
