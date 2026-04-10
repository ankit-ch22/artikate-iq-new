/**
 * Utility functions to check if user has completed cognitive test
 */

export interface TestCompletionData {
  hasCompletedTest: boolean;
  brainMapData: any;
  testResults: any;
}

/**
 * Check if user has completed cognitive test based on available data
 * @param brainMapData - Brain map data from Redux state
 * @param testResults - Test results from localStorage
 * @returns TestCompletionData object
 */
export const checkTestCompletion = (brainMapData?: any, testResults?: any): TestCompletionData => {
  // Check Redux state first
  const hasBrainMapData = brainMapData && 
    brainMapData.results && 
    brainMapData.results.ml && 
    brainMapData.results.ml.persona_tags;

  // Check localStorage as fallback
  const persistedResults = testResults || JSON.parse(localStorage.getItem("testResults") || "{}");
  const hasPersistedResults = persistedResults && 
    persistedResults.results && 
    persistedResults.results.ml && 
    persistedResults.results.ml.persona_tags;

  const hasCompletedTest = hasBrainMapData || hasPersistedResults;
  
  return {
    hasCompletedTest,
    brainMapData: brainMapData || persistedResults,
    testResults: persistedResults
  };
};

/**
 * Check if user has completed test from Redux state only
 * @param state - Redux state
 * @returns boolean
 */
export const hasCompletedTestFromState = (state: any): boolean => {
  const brainMapData = state?.cognitiveTest?.brainMapData;
  const brainMapState = state?.cognitiveTest?.getBrainMapDataState;
  
  return brainMapState === "fulfilled" && 
         brainMapData && 
         brainMapData.results && 
         brainMapData.results.ml && 
         brainMapData.results.ml.persona_tags;
};

/**
 * Check if user has completed test from login response (brainMap from database)
 * @param user - User object from login response
 * @returns boolean
 */
export const hasCompletedTestFromUser = (user: any): boolean => {
  if (!user || !user.brainMap) {
    return false;
  }
  
  // Check if brainMap has the required ML data structure
  const brainMap = user.brainMap;
  
  // Check for ML data structure
  if (brainMap.ml && 
      brainMap.ml.persona_tags && 
      Object.keys(brainMap.ml.persona_tags).length > 0) {
    return true;
  }
  
  // Also check for legacy structure (direct persona_tags)
  if (brainMap.persona_tags && 
      Object.keys(brainMap.persona_tags).length > 0) {
    return true;
  }
  
  return false;
};

/**
 * Get the appropriate redirect path for authenticated user
 * @param state - Redux state
 * @returns string - redirect path
 */
export const getRedirectPath = (state: any): string => {
  const isAuthenticated = state?.auth?.isAuthenticated;
  const user = state?.auth?.user;
  
  if (!isAuthenticated) {
    return "/login";
  }
  
  // First priority: Check brainMap from login response (database)
  if (hasCompletedTestFromUser(user)) {
    return "/chat";
  }
  
  // Second priority: Check Redux state (if brainMap was loaded from localStorage)
  if (hasCompletedTestFromState(state)) {
    return "/chat";
  }
  
  // Third priority: Check localStorage as fallback
  try {
    const persistedResults = JSON.parse(localStorage.getItem("testResults") || "{}");
    if (persistedResults && 
        persistedResults.results && 
        persistedResults.results.ml && 
        persistedResults.results.ml.persona_tags) {
      return "/chat";
    }
  } catch (error) {
    console.warn("Error parsing test results from localStorage:", error);
  }
  
  // Default to cognitive test if not completed
  return "/cognitive-test";
};
