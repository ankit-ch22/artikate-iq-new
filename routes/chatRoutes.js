import express from "express";
import {
  // New session-based endpoints
  createNewChatSession,
  sendMessage,
  getChatMessages,
  getUserChatSessions,
  closeChatSession,
  uploadPdfAndBrainMap,
  getFiles,
  deleteFiles,
  
  // Legacy endpoints
  createChat,
  getChatHistory,
  getChatById,
  deleteChat,
  getChatStats,
  syncFromFastAPI
} from "../controllers/chatController.js";
import { protect } from "../middlewares/authMiddleware.js";

const router = express.Router();

// Apply authentication middleware to all routes
router.use(protect);

// ===== NEW SESSION-BASED CHAT ENDPOINTS =====
// These match your FastAPI microservice functionality

// 1. Create new chat session (create-new-sub API)
// POST /api/chat/create-new-sub
router.post("/create-new-sub", createNewChatSession);

// 2. Send message and get AI response
// POST /api/chat/send-message
router.post("/send-message", sendMessage);

// 3. Get chat session messages
// GET /api/chat/messages/:sessionId
router.get("/messages/:sessionId", getChatMessages);

// 4. Get user's chat sessions
// GET /api/chat/sessions
router.get("/sessions", getUserChatSessions);

// 5. Close chat session
// PUT /api/chat/close/:sessionId
router.put("/close/:sessionId", closeChatSession);

// 6. Upload PDF and Brain Map (matches FastAPI upload-pdf-and-brain)
// POST /api/chat/upload-pdf-brain
router.post("/upload-pdf-brain", uploadPdfAndBrainMap);

// 7. Get files information (matches FastAPI /files endpoint)
// GET /api/chat/files
router.get("/files", getFiles);

// 8. Delete files (matches FastAPI DELETE /files endpoint)
// DELETE /api/chat/files
router.delete("/files", deleteFiles);

// ===== LEGACY ENDPOINTS (for backward compatibility) =====

// Create a new chat message
// POST /api/chat
router.post("/", createChat);

// Sync chat from FastAPI service
// POST /api/chat/sync
router.post("/sync", syncFromFastAPI);

// Get chat history for the authenticated user
// GET /api/chat
router.get("/", getChatHistory);

// Get chat statistics for the authenticated user
// GET /api/chat/stats
router.get("/stats", getChatStats);

// Get a specific chat by ID
// GET /api/chat/:chatId
router.get("/:chatId", getChatById);

// Delete a specific chat by ID
// DELETE /api/chat/:chatId
router.delete("/:chatId", deleteChat);

export default router;
