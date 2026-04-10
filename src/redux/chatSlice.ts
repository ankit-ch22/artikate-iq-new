/* eslint-disable @typescript-eslint/no-explicit-any */
import {
  createAction,
  createSlice,
  type PayloadAction,
} from "@reduxjs/toolkit";
import { Actions } from "./sagas/chatSaga"; // adjust path if needed

// ---------- Types ----------
export type Topic = {
  sessionId: string; // topic ID (from backend _id)
  chatSessionId?: string; // chat session ID (UUID from chat session creation)
  topicName: string; // topic name
  testField: string; // knowledge base
  createdAt?: string; // ISO
  updatedAt?: string; // optional (if your API sends it later)
};

export type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  topicId: string; // stable key for UI/local storage
};

// ---------- State ----------
const initialState = {
  topics: [] as Topic[], // multi-session list
  currentTopicId: "" as string, // which topic is active
  messages: [] as Message[], // all messages across all topics

  // create topic
  createTopicState: "idle",
  createTopicError: "",

  // create chat session
  createChatSessionState: "idle",
  createChatSessionError: "",
 
  sendMessageState: "idle",
  sendMessageError: "",
  isThinking: false, // Loading state for AI response
};

// ---------- Request actions (match saga pattern) ----------
export const createNewTopicRequest = createAction<any>(
  Actions.createNewTopic + "request"
);
export const sendMessageRequest = createAction<any>(
  Actions.sendMessage + "request"
);
export const loadTopicsRequest = createAction<void>(
  Actions.loadTopics + "request"
);
export const createChatSessionRequest = createAction<any>(
  Actions.createChatSession + "request"
);

// ---------- Local helpers ----------
export const setActiveTopic = createAction<string>("chat/setActiveTopic");
export const removeTopicLocal = createAction<string>("chat/removeTopicLocal"); // takes sessionId
export const renameTopicLocal = createAction<{ sessionId: string; topicName: string }>(
  "chat/renameTopicLocal"
);
export const addMessage = createAction<Message>("chat/addMessage");
export const clearMessages = createAction<string>("chat/clearMessages"); // topicId

const upsertTopic = (arr: Topic[], t: Topic) => {
  const idx = arr.findIndex(x => x.sessionId === t.sessionId);
  if (idx >= 0) arr[idx] = { ...arr[idx], ...t };
  else arr.unshift(t);
};

const slice = createSlice({
  name: "chatSlice",
  initialState,
  reducers: {},
  extraReducers(builder) {
    // ----- Local only -----
    builder
      .addCase(setActiveTopic, (state, action) => {
        state.currentTopicId = action.payload || "";
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      })
      .addCase(removeTopicLocal, (state, action) => {
        const sid = action.payload;
        state.topics = state.topics.filter(t => t.sessionId !== sid);
        if (state.currentTopicId === sid) {
          state.currentTopicId = state.topics[0]?.sessionId ?? "";
        }
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      })
      .addCase(renameTopicLocal, (state, action) => {
        const { sessionId, topicName } = action.payload;
        const t = state.topics.find(x => x.sessionId === sessionId);
        if (t) t.topicName = topicName;
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      })
      .addCase(addMessage, (state, action) => {
        state.messages.push(action.payload);
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      })
      .addCase(clearMessages, (state, action) => {
        const topicId = action.payload;
        state.messages = state.messages.filter(m => m.topicId !== topicId);
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      });

    // ----- createNewTopic lifecycle -----
    builder
      .addCase(Actions.createNewTopic + "pending", (state) => {
        state.createTopicState = "pending";
        state.createTopicError = "";
        // Reset chat session state when creating a new topic
        state.createChatSessionState = "idle";
        state.createChatSessionError = "";
      })
      .addCase(
        Actions.createNewTopic + "fulfilled",
        (state, action: PayloadAction<any>) => {
          state.createTopicState = "fulfilled";
          state.createTopicError = "";

          // Expected API payload from backend:
          // {
          //   success: true,
          //   message: "Topic created successfully",
          //   data: {
          //     id: "68dcdd33fb22682838e22e67",
          //     topicName: "phy_works",
          //     knowledgeBaseUrl: "https://iqore-pdf.s3.us-east-1.amazonaws.com/...",
          //     createdAt: "2025-10-01T07:50:11.420Z"
          //   }
          // }
          const p = action.payload?.data || action.payload || {};
          console.log("Create topic response:", action.payload);
          
          const topic: Topic = {
            sessionId: p.id || "",
            topicName: p.topicName || "",
            testField: p.knowledgeBaseUrl || "",
            createdAt: p.createdAt || new Date().toISOString(),
          };
          
          console.log("Created topic:", topic);

          // Upsert into topics and make active
          upsertTopic(state.topics, topic);
          state.currentTopicId = topic.sessionId;
          
          localStorage.setItem("chat", JSON.stringify({
            topics: state.topics,
            currentTopicId: state.currentTopicId,
            messages: state.messages,
          }));
          
          // Note: Chat session creation will be handled by the component
          // after topic creation is successful
        }
      )
      .addCase(
        Actions.createNewTopic + "rejected",
        (state, action: PayloadAction<any>) => {
          state.createTopicError = (action.payload as string) || "Failed to create topic";
          state.createTopicState = "rejected";
        }
      );

    // ----- sendMessage lifecycle (no message storage yet) -----
    builder
      .addCase(Actions.sendMessage + "pending", (state) => {
        state.sendMessageState = "pending";
        state.sendMessageError = "";
        state.isThinking = true;
      })
      .addCase(Actions.sendMessage + "fulfilled", (state, action: PayloadAction<any>) => {
        console.log("SendMessage fulfilled triggered!");
        state.sendMessageState = "fulfilled";
        state.sendMessageError = "";
        state.isThinking = false;
        
        // Add assistant's response to messages
        const response = action.payload;
        console.log("SendMessage fulfilled - response:", response);
        console.log("Response.response:", response?.response);
        console.log("Response.message:", response?.message);
        
        if (response && response.response) {
          console.log("Adding assistant message with content:", response.response);
          const assistantMessage = {
            id: `assistant-${Date.now()}`,
            role: "assistant" as const,
            content: response.response, // Use the AI's actual response
            timestamp: new Date().toISOString(),
            topicId: state.currentTopicId, // Always use stable topic id for UI/storage
          };
          state.messages.push(assistantMessage);
          console.log("Assistant message added. Total messages:", state.messages.length);
          console.log("Assistant message topicId:", assistantMessage.topicId);
          console.log("Current topicId:", state.currentTopicId);
          
          localStorage.setItem("chat", JSON.stringify({
            topics: state.topics,
            currentTopicId: state.currentTopicId,
            messages: state.messages,
          }));
        } else {
          console.log("No response.response found, response object:", response);
        }
      })
      .addCase(
        Actions.sendMessage + "rejected",
        (state, action: PayloadAction<any>) => {
          state.sendMessageError = (action.payload as string) || "Failed to send";
          state.sendMessageState = "rejected";
          state.isThinking = false;
        }
      );

    // ----- loadTopics lifecycle -----
    builder
      .addCase(Actions.loadTopics + "pending", () => {
        // No loading state needed for this
      })
      .addCase(Actions.loadTopics + "fulfilled", (state, action: PayloadAction<any>) => {
        const data = action.payload?.data || [];
        console.log("Loaded topics from backend:", data);
        
        // Transform backend data to frontend format
        // GET /api/topics returns topics with _id field
        const topics = data.map((topic: any) => ({
          sessionId: topic._id || topic.id, // GET endpoint returns _id
          topicName: topic.topicName || "Untitled topic",
          testField: topic.knowledgeBasePath || "",
          createdAt: topic.createdAt,
        }));
        
        console.log("Transformed topics:", topics);
        state.topics = topics;
        
        // Set first topic as active if no current session
        if (!state.currentTopicId && topics.length > 0) {
          state.currentTopicId = topics[0].sessionId;
        }
        
        localStorage.setItem("chat", JSON.stringify({
          topics: state.topics,
          currentTopicId: state.currentTopicId,
          messages: state.messages,
        }));
      })
      .addCase(Actions.loadTopics + "rejected", (_, action: PayloadAction<any>) => {
        console.error("Failed to load topics:", action.payload);
        // Don't clear existing topics on error
      });

    // ----- createChatSession lifecycle -----
    builder
      .addCase(Actions.createChatSession + "pending", (state) => {
        state.createChatSessionState = "pending";
        state.createChatSessionError = "";
      })
      .addCase(Actions.createChatSession + "fulfilled", (state, action: PayloadAction<any>) => {
        state.createChatSessionState = "fulfilled";
        state.createChatSessionError = "";
        
        // Update the current session ID with the chat session ID
        const chatSessionId = action.payload?.sessionId || action.payload?.data?.sessionId;
        const topicIdFromAction = action.payload?.topicId;

        if (chatSessionId) {
          // Update the corresponding topic with the chat session ID
          const targetTopicId = topicIdFromAction || state.currentTopicId;
          const currentTopic = state.topics.find(t => t.sessionId === targetTopicId);
          if (currentTopic) {
            currentTopic.chatSessionId = chatSessionId;
            console.log("Updated topic with chat session ID:", currentTopic.topicName, chatSessionId);
          } else {
            console.warn("No matching topic found to attach chatSessionId", { targetTopicId, chatSessionId });
          }
          
          localStorage.setItem("chat", JSON.stringify({
            topics: state.topics,
            currentTopicId: state.currentTopicId,
            messages: state.messages,
          }));
        }
        
        console.log("Chat session created successfully:", action.payload);
      })
      .addCase(Actions.createChatSession + "rejected", (state, action: PayloadAction<any>) => {
        state.createChatSessionState = "rejected";
        state.createChatSessionError = (action.payload as string) || "Failed to create chat session";
        console.error("Failed to create chat session:", action.payload);
      });
  },
});

export default slice.reducer;

// ---------- Selectors (optional) ----------
export const selectTopics = (s: any) => s.chat.topics as Topic[];
export const selectCurrentTopicId = (s: any) => s.chat.currentTopicId as string;
export const selectCurrentTopic = (s: any) =>
  (s.chat.topics as Topic[]).find(t => t.sessionId === s.chat.currentTopicId) || null;
