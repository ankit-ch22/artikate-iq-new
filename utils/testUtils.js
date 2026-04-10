// Utility functions for test operations

/**
 * Check if a user's answer is correct
 * @param {Object|String} userAnswer - User's answer (object for MCQ, string for text)
 * @param {Object|String} correctAnswer - Correct answer
 * @param {String} questionType - Type of question ('mcq' or 'text')
 * @returns {Boolean} - Whether the answer is correct
 */
export const checkAnswer = (userAnswer, correctAnswer, questionType) => {
  if (!userAnswer) return false;

  if (questionType === "mcq") {
    return userAnswer.id === correctAnswer.id;
  } else {
    // For text questions, do case-insensitive comparison
    return userAnswer.toLowerCase().trim() === correctAnswer.toLowerCase().trim();
  }
};

/**
 * Calculate total score from answers
 * @param {Array} answers - Array of answer objects
 * @param {Number} totalQuestions - Total number of questions
 * @returns {Number} - Percentage score (0-100)
 */
export const calculateTotalScore = (answers, totalQuestions) => {
  const correctAnswers = answers.filter(answer => answer.isCorrect).length;
  return Math.round((correctAnswers / totalQuestions) * 100);
};

/**
 * Calculate dimension-wise scores
 * @param {Array} questions - Array of questions with dimension info
 * @param {Array} answers - Array of answers
 * @returns {Object} - Scores for each dimension
 */
export const calculateDimensionScores = (questions, answers) => {
  const dimensionScores = {};
  const dimensions = [
    "Analytical Reasoning",
    "Working Memory", 
    "Processing Speed",
    "Attention & Focus",
    "Emotional Regulation"
  ];

  for (const dimension of dimensions) {
    const dimensionQuestions = questions.filter(q => q.dimension === dimension);
    const dimensionAnswers = answers.filter(a => {
      const question = dimensionQuestions.find(q => q.questionId === a.questionId);
      return question && question.dimension === dimension;
    });
    
    const correctAnswers = dimensionAnswers.filter(a => a.isCorrect).length;
    dimensionScores[dimension] = Math.round((correctAnswers / 3) * 100);
  }

  return dimensionScores;
};

/**
 * Shuffle array using Fisher-Yates algorithm
 * @param {Array} array - Array to shuffle
 * @returns {Array} - Shuffled array
 */
export const shuffleArray = (array) => {
  const shuffled = [...array];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }
  return shuffled;
};

/**
 * Validate test session data
 * @param {Object} testSession - Test session object
 * @returns {Object} - Validation result with isValid and errors
 */
export const validateTestSession = (testSession) => {
  const errors = [];

  if (!testSession.userId) {
    errors.push("userId is required");
  }

  if (!testSession.questions || testSession.questions.length !== 15) {
    errors.push("Test must have exactly 15 questions");
  }

  if (testSession.questions) {
    const dimensions = testSession.questions.map(q => q.dimension);
    const uniqueDimensions = [...new Set(dimensions)];
    
    if (uniqueDimensions.length !== 5) {
      errors.push("Test must have questions from all 5 dimensions");
    }

    for (const dimension of uniqueDimensions) {
      const dimensionCount = dimensions.filter(d => d === dimension).length;
      if (dimensionCount !== 3) {
        errors.push(`Each dimension must have exactly 3 questions. ${dimension} has ${dimensionCount}`);
      }
    }
  }

  return {
    isValid: errors.length === 0,
    errors
  };
};
