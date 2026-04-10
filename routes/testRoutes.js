import express from "express";
import {
  getUserTestHistory,
  seedQuestions,
  startTestStateless,
  submitAllAnswerOnce,
} from "../controllers/testController.js";
import { rateLimiter } from "../middlewares/rateLimitMiddleware.js";
import { verifyUserAuth } from "../middlewares/testAuthMiddleware.js";

const router = express.Router();

// Apply general rate limiting to all routes
router.use(rateLimiter());

/**
 * @swagger
 * /api/test/seed-questions:
 *   post:
 *     summary: Seed questions from JSON file (Admin only)
 *     tags: [Test Management]
 *     description: Loads questions from the JSON file into the database. Should only be run once.
 *     responses:
 *       201:
 *         description: Questions seeded successfully
 *         content:
 *           application/json:
 *             schema:
 *               type: object
 *               properties:
 *                 success:
 *                   type: boolean
 *                 message:
 *                   type: string
 *                 count:
 *                   type: number
 *       400:
 *         description: Questions already exist
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 *       500:
 *         description: Server error
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 */
router.post("/seed-questions", seedQuestions);

/**
 * @swagger
 * /api/test/start:
 *   post:
 *     summary: Start a new test session
 *     tags: [Test Sessions]
 *     security:
 *       - bearerAuth: []
 *     responses:
 *       201:
 *         description: Test session started successfully
 *         content:
 *           application/json:
 *             schema:
 *               type: object
 *               properties:
 *                 success:
 *                   type: boolean
 *                 message:
 *                   type: string
 *                 sessionId:
 *                   type: string
 *                 totalQuestions:
 *                   type: number
 *                 questionsPerDimension:
 *                   type: number
 *                 startedAt:
 *                   type: string
 *                   format: date-time
 *                 questions:
 *                   type: array
 *                   items:
 *                     $ref: '#/components/schemas/Question'
 *       400:
 *         description: User authentication required or other validation error
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 *       401:
 *         description: Unauthorized - Invalid or missing token
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 */
router.post("/start", verifyUserAuth, startTestStateless);

// Submit an answer for a question (requires session ownership + stricter rate limiting)
router.post("/submit-answer", verifyUserAuth, submitAllAnswerOnce);


/**
 * @swagger
 * /api/test/history/{userId}:
 *   get:
 *     summary: Get user's test history
 *     tags: [Test History]
 *     security:
 *       - bearerAuth: []
 *     parameters:
 *       - in: path
 *         name: userId
 *         required: true
 *         schema:
 *           type: string
 *         description: User ID to get history for
 *     responses:
 *       200:
 *         description: Test history retrieved successfully
 *         content:
 *           application/json:
 *             schema:
 *               type: object
 *               properties:
 *                 success:
 *                   type: boolean
 *                 testHistory:
 *                   type: array
 *                   items:
 *                     type: object
 *                     properties:
 *                       sessionId:
 *                         type: string
 *                       status:
 *                         type: string
 *                       startedAt:
 *                         type: string
 *                         format: date-time
 *                       completedAt:
 *                         type: string
 *                         format: date-time
 *                       score:
 *                         type: number
 *                       totalTimeTaken:
 *                         type: number
 *                       expiresAt:
 *                         type: string
 *                         format: date-time
 *       401:
 *         description: Unauthorized
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 *       403:
 *         description: Access denied - can only view own history
 *         content:
 *           application/json:
 *             schema:
 *               $ref: '#/components/schemas/Error'
 */
router.get("/history/:userId", verifyUserAuth, getUserTestHistory);

export default router;
