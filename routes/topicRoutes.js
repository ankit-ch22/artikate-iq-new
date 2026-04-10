import express from "express";
import {
  createTopic,
  getUserTopics,
  getTopicById,
  deleteTopic,
} from "../controllers/topicController.js";
import { uploadKnowledgeBase, handleUploadError } from "../utils/fileUpload.js";
import { protect } from "../middlewares/authMiddleware.js";

const router = express.Router();

// Apply authentication middleware to all routes
router.use(protect);

// Create a new topic with knowledge base
// POST /api/topics/create
router.post(
  "/create",
  uploadKnowledgeBase,
  handleUploadError,
  createTopic
);

// Get all topics for the authenticated user
// GET /api/topics
router.get("/", getUserTopics);

// Get a specific topic by ID
// GET /api/topics/:id
router.get("/:id", getTopicById);

// Delete a topic
// DELETE /api/topics/:id
router.delete("/:id", deleteTopic);

export default router;
