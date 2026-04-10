import { combineReducers, configureStore } from "@reduxjs/toolkit";
import createSagaMiddleware from "redux-saga";
import authSlice from "./authSlice";
import chatSlice from "./chatSlice";
import cognitiveTestSlice from "./cognitiveTestSlice";
import rootSaga from "./sagas/index";

const persistedAuth = JSON.parse(localStorage.getItem("user") || "false");
const persistedChat = JSON.parse(localStorage.getItem("chat") || "{}");
const hydratedMessages = Array.isArray(persistedChat.messages)
  ? persistedChat.messages.map((m: any) => m.topicId ? m : { ...m, topicId: m.sessionId })
  : [];
const persistedTestResults = JSON.parse(localStorage.getItem("testResults") || "{}");

// Check if user has brainMap data from login response
const userBrainMapData = persistedAuth?.brainMap;
const hasUserBrainMap = userBrainMapData && 
  userBrainMapData.ml && 
  userBrainMapData.ml.persona_tags && 
  Object.keys(userBrainMapData.ml.persona_tags).length > 0;

// Create saga middleware
const sagaMiddleware = createSagaMiddleware();

const rootReducer = combineReducers({
  auth: authSlice,
  cognitiveTest: cognitiveTestSlice,
  chat: chatSlice
});

const store = configureStore({
  reducer: rootReducer,
  preloadedState: {
    auth: {
      isAuthenticated: persistedAuth ? true : false,
      user: persistedAuth,
      loading: false,
      error: null,
    },
    cognitiveTest: {
      questionsPool: [],
      getQuestionsPoolState: "idle" as const,
      getQuestionsPoolError: "",
      brainMapData: hasUserBrainMap ? userBrainMapData : (persistedTestResults.results || persistedTestResults),
      getBrainMapDataState: (hasUserBrainMap || (persistedTestResults.results || persistedTestResults)) ? "fulfilled" as const : "idle" as const,
      getBrainMapDataError: "",
    },
    chat: {
      topics: persistedChat.topics || [],
      currentTopicId: persistedChat.currentTopicId || "",
      messages: hydratedMessages,
      createTopicState: "idle",
      createTopicError: "",
      createChatSessionState: "idle",
      createChatSessionError: "",
      sendMessageState: "idle",
      sendMessageError: "",
      isThinking: false,
    },
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({ thunk: false }).concat(sagaMiddleware),
});

// Run saga middleware
sagaMiddleware.run(rootSaga);

export default store;
