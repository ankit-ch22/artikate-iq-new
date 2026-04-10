import fs from "fs";
import jwt from "jsonwebtoken";
import path from "path";
import { fileURLToPath } from "url";
import Question from "../models/Question.js";
import TestAttempt from "../models/TestAttemptV2.js";
import TestSession from "../models/TestSession.js";
import User from "../models/User.js";
import mlService from "../services/mlService.js";
import prisma from "../prisma/client.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ---------------------------------------------------------------------------
// parseBrainMapResult — normalises ML service output into the 9-dim schema
// ---------------------------------------------------------------------------

const LEGACY_DIM_MAP = {
  "Working Memory":       "working_memory",
  "Analytical Reasoning": "logical_reasoning",
  "Processing Speed":     "processing_speed",
  "Emotional Regulation": "emotional_resilience",
  "Attention & Focus":    "attention_focus",
};

const ALL_DIMS = [
  "attention_focus", "working_memory", "logical_reasoning", "processing_speed",
  "verbal_comprehension", "quantitative_aptitude", "metacognition",
  "creativity_divergence", "emotional_resilience",
];

function parseBrainMapResult(mlResults) {
  if (mlResults.dimensions && typeof mlResults.dimensions === "object") {
    const dims = {};
    for (const key of ALL_DIMS) {
      const d = mlResults.dimensions[key] || {};
      dims[key] = {
        score:         d.score         ?? 50,
        confidence:    d.confidence    ?? 0,
        evidenceCount: d.evidenceCount ?? 0,
      };
    }
    return {
      dimensions:          dims,
      ocs:                 mlResults.ocs                  ?? 35,
      tier:                mlResults.tier                 ?? "Foundational",
      archetype:           mlResults.archetype_name       ?? "Balanced",
      archetypeConfidence: mlResults.archetype_confidence ?? 0,
    };
  }

  // persona_tags now uses snake_case keys directly (e.g. "working_memory")
  // LEGACY_DIM_MAP kept for any old display-name format still in DB
  const dims = {};
  for (const key of ALL_DIMS) {
    dims[key] = { score: 50, confidence: 0, evidenceCount: 0 };
  }

  if (mlResults.persona_tags) {
    for (const [tagKey, data] of Object.entries(mlResults.persona_tags)) {
      if (typeof data !== "object") continue;
      // Accept snake_case key directly, or map from legacy display name
      const dimKey = ALL_DIMS.includes(tagKey) ? tagKey : LEGACY_DIM_MAP[tagKey];
      if (!dimKey) continue;
      const marks    = data.marks_obtained  ?? 0;
      const total    = data.total_marks     ?? 1;
      const attempts = data.total_attempted ?? 0;
      dims[dimKey] = {
        score:         total > 0 ? Math.round((marks / total) * 100) : 0,
        confidence:    Math.min(1, attempts / 10),
        evidenceCount: attempts,
      };
    }
  }

  const OCS_WEIGHTS = {
    logical_reasoning: 0.14, attention_focus: 0.12, working_memory: 0.12,
    verbal_comprehension: 0.12, quantitative_aptitude: 0.12, metacognition: 0.10,
    emotional_resilience: 0.10, processing_speed: 0.10, creativity_divergence: 0.08,
  };
  let ocs = 0;
  for (const [key, w] of Object.entries(OCS_WEIGHTS)) {
    const d = dims[key];
    ocs += d.score * w;  // raw weighted average — confidence kept as metadata only
  }
  ocs = Math.round(ocs * 10) / 10;

  const tier = ocs >= 85 ? "Elite" : ocs >= 70 ? "Advanced" : ocs >= 50 ? "Developing" : "Foundational";

  return { dimensions: dims, ocs, tier, archetype: "Balanced", archetypeConfidence: 0 };
}

// Helper: Fisher-Yates shuffle
const shuffleArray = (array) => {
  const shuffled = [...array];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }
  return shuffled;
};

// Helper: Get N random questions for a dimension using PostgreSQL RANDOM()
const getRandomQuestions = async (dimension, count) => {
  return prisma.$queryRaw`
    SELECT * FROM questions
    WHERE dimension = ${dimension} AND "isActive" = true
    ORDER BY RANDOM()
    LIMIT ${count}
  `;
};

// ---------------------------------------------------------------------------
// 1. Seed questions from JSON file
// ---------------------------------------------------------------------------
export const seedQuestions = async (req, res) => {
  try {
    const existingCount = await Question.count();
    if (existingCount > 0) {
      return res.status(400).json({
        success: false,
        message: `Questions already exist in database (${existingCount} questions found)`,
      });
    }

    const questionsPath = path.join(__dirname, "../data/questions.json");
    const questionsData = JSON.parse(fs.readFileSync(questionsPath, "utf8"));

    // Prisma createMany — map field names to schema (question_text → questionText etc.)
    await Question.createMany({
      data: questionsData.map(q => ({
        id:              q.id,
        dimension:       q.dimension,
        dims:            q.dims ?? null,
        type:            q.type,
        questionText:    q.question_text,
        questionSubText: q.question_sub_text ?? null,
        options:         q.options ?? null,
        correctAnswer:   q.correct_answer,
        maxTimeAllowed:  q.max_time_allowed ?? null,
        isActive:        true,
      })),
      skipDuplicates: true,
    });

    res.status(201).json({
      success: true,
      message: `Successfully seeded ${questionsData.length} questions`,
      count: questionsData.length,
    });
  } catch (error) {
    console.error("Error seeding questions:", error);
    res.status(500).json({ success: false, message: "Error seeding questions", error: error.message });
  }
};

// ---------------------------------------------------------------------------
// 2. Start a new test session
// ---------------------------------------------------------------------------
export const startTestStateless = async (req, res) => {
  try {
    const userId = req.userId;
    if (!userId) {
      return res.status(400).json({ success: false, message: "User authentication required" });
    }

    // All 9 dimensions with per-dim question counts
    // Dims with 10 questions get 2 each; dims with ≥3 get 2 each → 18 total
    const DIMENSION_QUOTAS = [
      { name: "Analytical Reasoning",    count: 2 },
      { name: "Working Memory",          count: 2 },
      { name: "Processing Speed",        count: 2 },
      { name: "Attention & Focus",       count: 2 },
      { name: "Emotional Regulation",    count: 2 },
      { name: "Creativity & Divergence", count: 2 },
      { name: "Metacognition",           count: 2 },
      { name: "Verbal Comprehension",    count: 2 },
      { name: "Quantitative Aptitude",   count: 2 },
    ];

    const selectedQuestions = [];

    for (const { name: dimension, count } of DIMENSION_QUOTAS) {
      const dimensionQuestions = await getRandomQuestions(dimension, count);

      if (dimensionQuestions.length < count) {
        return res.status(500).json({
          success: false,
          message: `Not enough questions available for dimension: ${dimension}`,
        });
      }

      selectedQuestions.push(...dimensionQuestions);
    }

    const shuffledQuestions = shuffleArray(selectedQuestions);

    const questionsSnapshot = shuffledQuestions.map(q => ({
      questionId:       q.id,
      dimension:        q.dimension,
      type:             q.type,
      // Raw SQL returns snake_case; Prisma ORM returns camelCase — handle both
      question_text:    q.question_text ?? q.questionText ?? null,
      question_sub_text: q.question_sub_text ?? q.questionSubText ?? null,
      options:          q.options ?? [],
      correct_answer:   q.correct_answer ?? q.correctAnswer,
      max_time_allowed: q.max_time_allowed ?? q.maxTimeAllowed ?? null,
    }));

    const expiresAt = new Date(Date.now() + 2 * 60 * 60 * 1000); // 2 hours

    const testSession = await TestSession.create({
      data: {
        userId,
        questions: questionsSnapshot,
        expiresAt,
      },
    });

    const questionsForResponse = questionsSnapshot.map(q => ({
      id:               q.questionId,
      dimension:        q.dimension,
      type:             q.type,
      question_text:    q.question_text,
      question_sub_text: q.question_sub_text,
      options:          q.options,
      correct_answer:   q.correct_answer,
      max_time_allowed: q.max_time_allowed,
    }));

    res.status(201).json({
      success: true,
      message: "Test session started successfully",
      sessionId: testSession.sessionId,
      totalQuestions: testSession.totalQuestions,
      questionsPerDimension: testSession.questionsPerDimension,
      startedAt: testSession.startedAt,
      questions: questionsForResponse,
    });
  } catch (error) {
    console.error("Error starting test:", error);
    res.status(500).json({ success: false, message: "Error starting test", error: error.message });
  }
};

// ---------------------------------------------------------------------------
// 3. Submit all answers at once
// ---------------------------------------------------------------------------
export const submitAllAnswerOnce = async (req, res) => {
  const startTime = Date.now();
  console.log(`[${new Date().toISOString()}] submitAllAnswerOnce CONTROLLER CALLED - V2`);

  try {
    const timeoutPromise = new Promise((_, reject) => {
      setTimeout(() => reject(new Error("Operation timeout after 120 seconds")), 120000);
    });

    const mainOperation = async () => {
      const { answers } = req.body;
      if (!Array.isArray(answers)) {
        return res.status(400).json({ success: false, message: "answers[] is required" });
      }

      const token = req.headers.authorization?.replace("Bearer ", "");
      if (!token) {
        return res.status(401).json({ success: false, message: "Authorization token required" });
      }

      let payload;
      try {
        payload = jwt.verify(token, process.env.JWT_SECRET);
      } catch {
        return res.status(401).json({ success: false, message: "Invalid or expired token" });
      }

      if (req.userId !== payload.userId) {
        return res.status(403).json({ success: false, message: "Token does not belong to this user" });
      }

      // Fetch questions — Prisma uses `id: { in: [...] }` instead of $in
      const qids = answers.map(a => a.questionId);
      const qs = await Question.findMany({
        where: { id: { in: qids }, isActive: true },
      });

      const byId = new Map(qs.map(q => [q.id, q]));

      // Basic validation
      for (const a of answers) {
        const q = byId.get(a.questionId);
        if (!q) return res.status(404).json({ success: false, message: `Question ${a.questionId} not found` });

        const t = a.timeTakenInSeconds ?? null;
        if (t != null) {
          if (t < 0) return res.status(400).json({ success: false, message: "Time taken cannot be negative" });
          if (q.maxTimeAllowed && t > q.maxTimeAllowed) {
            return res.status(400).json({ success: false, message: `Time taken (${t}s) exceeds maximum (${q.maxTimeAllowed}s)` });
          }
        }
      }

      // Build items for ML service
      const items = answers.map(a => {
        const q = byId.get(a.questionId);
        return {
          id:                     q.id,
          dimension:              q.dimension,
          dims:                   q.dims ?? null,          // weighted secondary dims for scoring
          type:                   q.type,
          question_text:          q.questionText,
          question_sub_text:      q.questionSubText ?? null,
          options:                q.options ?? [],
          user_answer:            a.userAnswer,
          correct_answer:         q.correctAnswer,
          time_taken_in_seconds:  a.timeTakenInSeconds ?? 0,
          max_time_allowed:       q.maxTimeAllowed ?? null,
        };
      });

      // Call ML microservice
      let mlResults = null;
      try {
        mlResults = await mlService.analyzeResponses(items);
      } catch (mlError) {
        console.error("ML evaluation failed:", mlError.message);
        return res.status(500).json({
          success: false,
          message: "ML analysis service is currently unavailable. Please try again later.",
          error: mlError.message,
        });
      }

      // Count correct answers in Node (correct_answer may be object or string)
      const extractAnswerId = (val) => {
        if (val && typeof val === "object") return String(val.id ?? val.content ?? "").trim().toLowerCase();
        return String(val ?? "").trim().toLowerCase();
      };
      let totalCorrect = 0;
      for (const item of items) {
        const correct = extractAnswerId(item.correct_answer);
        const answered = extractAnswerId(item.user_answer);
        if (correct && answered && correct === answered) totalCorrect++;
      }

      const questionsPayload = qs.map(q => ({ id: q.id, dimension: q.dimension, type: q.type }));
      const brainMapUpdate = parseBrainMapResult(mlResults);

      // Save test attempt
      const attempt = await TestAttempt.create({
        data: {
          userId:               req.userId,
          questions:            questionsPayload,
          answers:              items.map(item => ({
            questionId:            item.id,
            userAnswer:            item.user_answer,
            time_taken_in_seconds: item.time_taken_in_seconds,
          })),
          totalQuestions:       qids.length,
          score:                mlResults.total_score ?? brainMapUpdate.ocs,
          totalTimeTaken:       items.reduce((t, i) => t + (i.time_taken_in_seconds || 0), 0),
          completedAt:          new Date(),
          mlTotalScore:         mlResults.total_score ?? null,
          mlStrongestDimension: mlResults.strongest_dimension ?? null,
          mlWeakestDimension:   mlResults.weakest_dimension ?? null,
          mlPersonaTags:        mlResults.persona_tags ?? null,
          mlSummary:            mlResults.summary ?? null,
          mlInsights:           mlResults.insights ?? [],
        },
      });

      // Update User.brainMap
      try {
        await User.update({
          where: { userId: req.userId },
          data: { brainMap: { ...brainMapUpdate, updatedAt: new Date().toISOString() } },
        });
      } catch (e) {
        console.error("Failed to update User.brainMap:", e);
        // Non-critical — don't fail the request
      }

      // Build dimensionScores map for frontend BrainMap component
      const dimensionScores = {};
      if (brainMapUpdate.dimensions) {
        for (const [dim, val] of Object.entries(brainMapUpdate.dimensions)) {
          dimensionScores[dim] = typeof val === "object" ? (val.score ?? 0) : val;
        }
      }

      return res.status(200).json({
        success: true,
        message: "Answers submitted and analyzed by ML service",
        results: {
          attemptId:      attempt.attemptId,
          totalScore:     brainMapUpdate.ocs,
          totalCorrect,
          totalQuestions: qids.length,
          totalTimeTaken: items.reduce((t, i) => t + (i.time_taken_in_seconds || 0), 0),
          dimensionScores,
          brainMap: {
            ocs:        brainMapUpdate.ocs,
            tier:       brainMapUpdate.tier,
            archetype:  brainMapUpdate.archetype,
            dimensions: brainMapUpdate.dimensions,
          },
          answers: items.map(item => ({
            questionId:            item.id,
            userAnswer:            item.user_answer,
            time_taken_in_seconds: item.time_taken_in_seconds,
          })),
          ml: {
            total_score:         mlResults.total_score,
            strongest_dimension: mlResults.strongest_dimension,
            weakest_dimension:   mlResults.weakest_dimension,
            persona_tags:        mlResults.persona_tags,
            summary:             mlResults.summary,
            insights:            mlResults.insights || [],
          },
        },
      });
    };

    await Promise.race([mainOperation(), timeoutPromise]);
  } catch (error) {
    const duration = Date.now() - startTime;
    console.error(`[${duration}ms] Error in submitAllAnswerOnce:`, error);
    if (!res.headersSent) {
      res.status(500).json({ success: false, message: "Error submitting answer", error: error.message, duration: `${duration}ms` });
    }
  }
};

// ---------------------------------------------------------------------------
// 4. Complete test and get results
// ---------------------------------------------------------------------------
export const completeTest = async (req, res) => {
  try {
    const testSession = req.testSession;

    if (testSession.status === "completed") {
      return res.status(400).json({ success: false, message: "Test already completed" });
    }

    const answers = testSession.answers ?? [];
    const questions = testSession.questions ?? [];

    const totalCorrect = answers.filter(a => a.isCorrect).length;
    const totalScore = Math.round((totalCorrect / testSession.totalQuestions) * 100);

    const dimensions = ["Analytical Reasoning", "Working Memory", "Processing Speed", "Attention & Focus", "Emotional Regulation"];
    const dimensionScores = {};
    for (const dimension of dimensions) {
      const dimQs = questions.filter(q => q.dimension === dimension);
      const dimAs = answers.filter(a => dimQs.find(q => q.questionId === a.questionId));
      const correct = dimAs.filter(a => a.isCorrect).length;
      dimensionScores[dimension] = Math.round((correct / 3) * 100);
    }

    const totalTimeTaken = answers.reduce((t, a) => t + (a.time_taken_in_seconds || 0), 0);

    const updated = await TestSession.update({
      where: { id: testSession.id },
      data: {
        status:         "completed",
        completedAt:    new Date(),
        score:          totalScore,
        dimensionScores,
        totalTimeTaken,
      },
    });

    res.status(200).json({
      success: true,
      message: "Test completed successfully",
      results: {
        sessionId:      updated.sessionId,
        totalScore,
        totalCorrect,
        totalQuestions: testSession.totalQuestions,
        dimensionScores,
        totalTimeTaken,
        completedAt:    updated.completedAt,
        answers: answers.map(a => ({
          questionId:        a.questionId,
          isCorrect:         a.isCorrect,
          timeTakenInSeconds: a.time_taken_in_seconds,
        })),
      },
    });
  } catch (error) {
    console.error("Error completing test:", error);
    res.status(500).json({ success: false, message: "Error completing test", error: error.message });
  }
};

// ---------------------------------------------------------------------------
// 5. Get test session details
// ---------------------------------------------------------------------------
export const getTestSession = async (req, res) => {
  try {
    const testSession = req.testSession;
    res.status(200).json({
      success: true,
      testSession: {
        sessionId:             testSession.sessionId,
        status:                testSession.status,
        totalQuestions:        testSession.totalQuestions,
        questionsPerDimension: testSession.questionsPerDimension,
        startedAt:             testSession.startedAt,
        completedAt:           testSession.completedAt,
        score:                 testSession.score,
        dimensionScores:       testSession.dimensionScores,
        totalTimeTaken:        testSession.totalTimeTaken,
        questions:             testSession.questions,
        answers:               testSession.answers,
      },
    });
  } catch (error) {
    console.error("Error getting test session:", error);
    res.status(500).json({ success: false, message: "Error getting test session", error: error.message });
  }
};

// ---------------------------------------------------------------------------
// 6. Get user's test history
// ---------------------------------------------------------------------------
export const getUserTestHistory = async (req, res) => {
  try {
    const userId = req.userId;
    const requestedUserId = req.params.userId;

    if (userId !== requestedUserId) {
      return res.status(403).json({ success: false, message: "Access denied: You can only view your own test history" });
    }

    const testSessions = await TestSession.findMany({
      where: { userId },
      orderBy: { startedAt: "desc" },
      select: {
        sessionId:      true,
        status:         true,
        startedAt:      true,
        completedAt:    true,
        score:          true,
        totalTimeTaken: true,
        expiresAt:      true,
      },
    });

    res.status(200).json({ success: true, testHistory: testSessions });
  } catch (error) {
    console.error("Error getting user test history:", error);
    res.status(500).json({ success: false, message: "Error getting user test history", error: error.message });
  }
};
