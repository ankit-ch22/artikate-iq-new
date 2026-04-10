// services/mlService.js
import axios from 'axios';
import https from 'https';

class MLService {
  constructor() {
    this.baseURL = process.env.ML_SERVICE_URL || process.env.FASTAPI_URL || 'http://iqore_ml_service:8010';
    this.timeout = 120000; // 120 seconds timeout for LLM calls
    
    // Create axios instance with SSL configuration
    this.axiosInstance = axios.create({
      timeout: this.timeout,
      httpsAgent: new https.Agent({
        rejectUnauthorized: process.env.NODE_ENV === 'production', // Only reject in production
        secureProtocol: 'TLSv1_2_method',
        // Additional SSL options for better compatibility
        ciphers: 'ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS',
        honorCipherOrder: true
      })
    });
  }

  /**
   * Send user responses to ML microservice for analysis
   * @param {Array} questions - Array of question objects with user responses
   * @returns {Object} - ML analysis results
   */
  async analyzeResponses(questions) {
    try {
      console.log(`[ML Service] Sending ${questions.length} questions for analysis`);
      
      // Transform the questions to match the expected format for the ML service
      const transformedQuestions = questions.map(q => ({
        id: q.id, // Keep as-is (can be int or string)
        dimension: q.dimension,
        type: q.type,
        question_text: q.question_text,
        question_sub_text: q.question_sub_text || null,
        options: q.options || [],
        correct_answer: q.correct_answer,
        user_answer: q.user_answer,
        time_taken_in_seconds: q.time_taken_in_seconds || 0,
        max_time_allowed: q.max_time_allowed ? String(q.max_time_allowed) : null
      }));

      const response = await this.axiosInstance.post(
        `${this.baseURL}/analyze`,
        transformedQuestions,
        {
          headers: {
            'Content-Type': 'application/json'
          }
        }
      );

      console.log(`[ML Service] Analysis completed successfully`);
      return response.data;

    } catch (error) {
      console.error(`[ML Service] Error during analysis:`, error.message);
      
      if (error.code === 'ECONNREFUSED') {
        throw new Error('ML service is not available. Please check if the service is running.');
      }
      
      if (error.code === 'ECONNABORTED') {
        throw new Error('ML service request timed out. Please try again.');
      }
      
      // Handle SSL/TLS specific errors
      if (error.code === 'EPROTO' || error.code === 'ECONNRESET' || error.message.includes('SSL') || error.message.includes('TLS')) {
        console.error(`[ML Service] SSL/TLS Error:`, error.message);
        throw new Error('SSL/TLS connection error. Please check ML service SSL configuration.');
      }
      
      if (error.response) {
        // ML service returned an error response
        const errorMessage = error.response.data?.detail || error.response.data?.message || 'ML service returned an error';
        throw new Error(`ML service error: ${errorMessage}`);
      }
      
      throw new Error(`Failed to analyze responses: ${error.message}`);
    }
  }

  /**
   * Health check for ML service
   * @returns {Object} - Service health status
   */
  async healthCheck() {
    try {
      const response = await this.axiosInstance.get(`${this.baseURL}/health`, {
        timeout: 5000
      });
      return {
        status: 'healthy',
        data: response.data
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        error: error.message
      };
    }
  }

  /**
   * Validate JSON structure without processing
   * @param {Array} questions - Questions to validate
   * @returns {Object} - Validation result
   */
  async validateQuestions(questions) {
    try {
      const response = await this.axiosInstance.post(
        `${this.baseURL}/validate`,
        questions,
        {
          timeout: 10000,
          headers: {
            'Content-Type': 'application/json'
          }
        }
      );
      return response.data;
    } catch (error) {
      console.error(`[ML Service] Validation error:`, error.message);
      return {
        status: 'invalid',
        error: error.message
      };
    }
  }
}

// Export singleton instance
export default new MLService();
