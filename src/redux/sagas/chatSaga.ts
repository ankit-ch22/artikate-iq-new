/* eslint-disable @typescript-eslint/no-explicit-any */
import { call, put, takeLatest } from "redux-saga/effects";
import { createTopic, sendMessage, loadTopics, createChatSession } from "../../api/chatFeature";

export const Actions = {
  createNewTopic: "chat/createNewTopic/",
  sendMessage: "chat/sendMessage/",
  loadTopics: "chat/loadTopics/",
  createChatSession: "chat/createChatSession/",
};

// --- createTopic ---
function* createTopicSaga(action: any): Generator<any, void, any> {
  try {
    yield put({ type: Actions.createNewTopic + "pending" });
    const data = yield call(createTopic, action.payload);
    yield put({ type: Actions.createNewTopic + "fulfilled", payload: data });
  } catch (err: any) {
    yield put({
      type: Actions.createNewTopic + "rejected",
      payload: err?.response?.data?.message || err?.message || "Something went wrong",
    });
  }
}

// --- sendMessage ---
function* sendMessageSaga(action: any): Generator<any, void, any> {
  try {
    yield put({ type: Actions.sendMessage + "pending" });
    const data = yield call(sendMessage, action.payload);
    yield put({ type: Actions.sendMessage + "fulfilled", payload: data });
  } catch (err: any) {
    yield put({
      type: Actions.sendMessage + "rejected",
      payload: err?.response?.data?.message || err?.message || "Something went wrong",
    });
  }
}

// --- loadTopics ---
function* loadTopicsSaga(): Generator<any, void, any> {
  try {
    yield put({ type: Actions.loadTopics + "pending" });
    const data = yield call(loadTopics);
    console.log("loadTopicsSaga - API response:", data);
    yield put({ type: Actions.loadTopics + "fulfilled", payload: data });
  } catch (err: any) {
    console.error("loadTopicsSaga - Error:", err);
    yield put({
      type: Actions.loadTopics + "rejected",
      payload: err?.response?.data?.message || err?.message || "Failed to load topics",
    });
  }
}

// --- createChatSession ---
function* createChatSessionSaga(action: any): Generator<any, void, any> {
  try {
    console.log("createChatSessionSaga - Starting chat session creation with:", action.payload);
    yield put({ type: Actions.createChatSession + "pending" });
    const data = yield call(createChatSession, action.payload);
    console.log("createChatSessionSaga - Chat session created successfully:", data);
    yield put({ type: Actions.createChatSession + "fulfilled", payload: { ...data, topicId: action.payload?.topicId } });
  } catch (err: any) {
    console.error("createChatSessionSaga - Error creating chat session:", err);
    yield put({
      type: Actions.createChatSession + "rejected",
      payload: err?.response?.data?.message || err?.message || "Failed to create chat session",
    });
  }
}

export default function* chatSaga() {
  yield takeLatest(Actions.createNewTopic + "request", createTopicSaga);
  yield takeLatest(Actions.sendMessage + "request", sendMessageSaga);
  yield takeLatest(Actions.loadTopics + "request", loadTopicsSaga);
  yield takeLatest(Actions.createChatSession + "request", createChatSessionSaga);
}
