import axios from "axios";
import Topic from "../models/Topic.js";
import { extractTextFromPDF, validatePDF } from "../utils/pdfProcessor.js";
import { uploadToS3, deleteFromS3 } from "../utils/fileUpload.js";
import ErrorResponse from "../utils/errorResponse.js";

/**
 * Create a new topic with knowledge base
 * POST /api/topics/create
 */
export const createTopic = async (req, res, next) => {
  try {
    const { topicName } = req.body;
    const file = req.file;

    if (!topicName || !topicName.trim()) {
      return res.status(400).json({ success: false, message: "Topic name is required" });
    }
    if (!file) {
      return res.status(400).json({ success: false, message: "Knowledge base PDF file is required" });
    }

    // Check duplicate (Prisma unique constraint also enforces this, but check first for clean error)
    const existingTopic = await Topic.findFirst({
      where: { userId: req.user.userId, topicName: topicName.trim() },
    });
    if (existingTopic) {
      return res.status(400).json({ success: false, message: "Topic name already exists for this user" });
    }

    const isValidPDF = await validatePDF(file.buffer);
    if (!isValidPDF) {
      return res.status(400).json({ success: false, message: "Invalid PDF file or file contains no readable text" });
    }

    const s3Url = await uploadToS3(file, req.user.userId);

    const extractionResult = await extractTextFromPDF(file.buffer);
    if (!extractionResult.success) {
      return res.status(400).json({ success: false, message: "Failed to process PDF file", error: extractionResult.error });
    }

    const topic = await Topic.create({
      data: {
        userId:           req.user.userId,
        topicName:        topicName.trim(),
        knowledgeBasePath: s3Url,
        originalFileName: file.originalname,
        fileSize:         file.size,
        extractedText:    extractionResult.text,
        status:           "processing",
      },
    });

    // Trigger ML ingestion in background (non-blocking)
    const mlUrl = (process.env.FASTAPI_URL || 'http://iqore_ml_service:8010').replace(/\/+$/, '');
    axios.post(`${mlUrl}/ingest`, {
      content_source: s3Url,
      user_id: req.user.userId,
      topic_id: topic.id,
      content_type: "pdf",
    }).then(() => {
      Topic.update({ where: { id: topic.id }, data: { status: "completed" } }).catch(() => {});
    }).catch((err) => {
      console.error("[topicController] ML ingestion failed:", err.message);
      Topic.update({ where: { id: topic.id }, data: { status: "ingestion_failed" } }).catch(() => {});
    });

    res.status(201).json({
      success: true,
      message: "Topic created. Content ingestion started in background.",
      data: {
        id:               topic.id,
        topicName:        topic.topicName,
        originalFileName: topic.originalFileName,
        fileSize:         topic.fileSize,
        pages:            extractionResult.pages,
        status:           topic.status,
        knowledgeBaseUrl: topic.knowledgeBasePath,
        createdAt:        topic.createdAt,
      },
    });
  } catch (error) {
    console.error("Error creating topic:", error);

    // Prisma unique constraint violation
    if (error.code === "P2002") {
      return res.status(400).json({ success: false, message: "Topic name already exists for this user" });
    }

    res.status(500).json({ success: false, message: "Internal server error", error: error.message });
  }
};

/**
 * Get all topics for the authenticated user
 * GET /api/topics
 */
export const getUserTopics = async (req, res, next) => {
  try {
    const topics = await Topic.findMany({
      where: { userId: req.user.userId },
      orderBy: { createdAt: "desc" },
      select: {
        id:               true,
        topicName:        true,
        originalFileName: true,
        fileSize:         true,
        status:           true,
        knowledgeBasePath: true,
        createdAt:        true,
      },
    });

    res.status(200).json({ success: true, count: topics.length, data: topics });
  } catch (error) {
    console.error("Error fetching user topics:", error);
    res.status(500).json({ success: false, message: "Internal server error", error: error.message });
  }
};

/**
 * Get a specific topic by ID
 * GET /api/topics/:id
 */
export const getTopicById = async (req, res, next) => {
  try {
    const topic = await Topic.findFirst({
      where: { id: req.params.id, userId: req.user.userId },
    });

    if (!topic) {
      return res.status(404).json({ success: false, message: "Topic not found" });
    }

    res.status(200).json({
      success: true,
      data: {
        id:               topic.id,
        topicName:        topic.topicName,
        originalFileName: topic.originalFileName,
        fileSize:         topic.fileSize,
        status:           topic.status,
        knowledgeBaseUrl: topic.knowledgeBasePath,
        createdAt:        topic.createdAt,
        updatedAt:        topic.updatedAt,
      },
    });
  } catch (error) {
    console.error("Error fetching topic:", error);
    res.status(500).json({ success: false, message: "Internal server error", error: error.message });
  }
};

/**
 * Delete a topic
 * DELETE /api/topics/:id
 */
export const deleteTopic = async (req, res, next) => {
  try {
    const topic = await Topic.findFirst({
      where: { id: req.params.id, userId: req.user.userId },
    });

    if (!topic) {
      return res.status(404).json({ success: false, message: "Topic not found" });
    }

    try {
      await deleteFromS3(topic.knowledgeBasePath);
    } catch (error) {
      console.error("Error deleting file from S3:", error);
    }

    await Topic.delete({ where: { id: req.params.id } });

    res.status(200).json({ success: true, message: "Topic deleted successfully" });
  } catch (error) {
    console.error("Error deleting topic:", error);
    res.status(500).json({ success: false, message: "Internal server error", error: error.message });
  }
};
