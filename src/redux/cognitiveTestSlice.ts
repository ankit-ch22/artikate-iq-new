/* eslint-disable @typescript-eslint/no-explicit-any */
import {
  createAction,
  createSlice,
  type PayloadAction,
} from "@reduxjs/toolkit";
import { Actions } from "./sagas/cognitiveTestSaga";

const initialState = {
  questionsPool: [],
  getQuestionsPoolState: "idle",
  getQuestionsPoolError: "",
  brainMapData: null,
  getBrainMapDataState: "idle",
  getBrainMapDataError: ""
};

export const startTest = createAction<any>(Actions.startTest + "request");
export const submitTest = createAction<any>(Actions.submitTest + "request");
export const loadBrainMapFromUser = createAction<any>("cognitiveTest/loadBrainMapFromUser");

const slice = createSlice({
  name: "cognitiveTestSlice",
  initialState,
  reducers: {
    loadBrainMapFromUser: (state, action) => {
      const userBrainMap = action.payload;
      // Accept both shapes:
      //   full test result: { ml: { persona_tags }, ... }
      //   DB-stored:        { dimensions: { ... }, ocs, tier }
      const isValid = userBrainMap && (
        (userBrainMap.ml && userBrainMap.ml.persona_tags) ||
        (userBrainMap.dimensions)
      );
      if (isValid) {
        state.brainMapData = userBrainMap;
        state.getBrainMapDataState = "fulfilled";
        state.getBrainMapDataError = "";
        localStorage.setItem("testResults", JSON.stringify(userBrainMap));
      }
    }
  },
  extraReducers(builder) {
    builder
      .addCase(Actions.startTest + "pending", (state) => {
        state.getQuestionsPoolState = "pending";
        state.getQuestionsPoolError = "";
      })
      .addCase(
        Actions.startTest + "fulfilled",
        (state, action: PayloadAction<any>) => {
          state.getQuestionsPoolState = "fulfilled";
          state.questionsPool = action.payload;
          localStorage.setItem("testToken", action.payload.testToken)
          state.getQuestionsPoolError = "";
        }
      )
      .addCase(
        Actions.startTest + "rejected",
        (state, action: PayloadAction<any>) => {
          state.getQuestionsPoolError = action.payload;
          state.getQuestionsPoolState = "rejected";
        }
      )
      .addCase(Actions.submitTest + "pending", (state) => {
        state.getBrainMapDataState = "pending";
        state.getBrainMapDataError = "";
      })
      .addCase(
        Actions.submitTest + "fulfilled",
        (state, action: PayloadAction<any>) => {
          state.getBrainMapDataState = "fulfilled";
          state.brainMapData = action.payload;
          state.getBrainMapDataError = "";
          
          // Persist test results to localStorage for use in chat sessions
          localStorage.setItem("testResults", JSON.stringify(action.payload));
        }
      )
      .addCase(
        Actions.submitTest + "rejected",
        (state, action: PayloadAction<any>) => {
          state.getBrainMapDataError = action.payload;
          state.getBrainMapDataState = "rejected";
        }
      );
  },
});

export default slice.reducer;
