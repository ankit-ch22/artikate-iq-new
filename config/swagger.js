import swaggerJsdoc from 'swagger-jsdoc';

const options = {
  definition: {
    openapi: '3.0.0',
    info: {
      title: 'Iqore API Documentation',
      version: '1.0.0',
      description: 'API documentation for the Iqore backend - IQ assessment and testing platform',
      contact: {
        name: 'Iqore Team',
        email: 'support@iqore.com'
      },
      license: {
        name: 'MIT',
        url: 'https://opensource.org/licenses/MIT'
      }
    },
    servers: [
      {
        url: 'http://localhost:5000',
        description: 'Development server'
      },
      {
        url: 'https://api.artikate.com',
        description: 'Production server'
      }
    ],
    components: {
      securitySchemes: {
        bearerAuth: {
          type: 'http',
          scheme: 'bearer',
          bearerFormat: 'JWT',
          description: 'JWT token obtained from login endpoint'
        }
      },
      schemas: {
        User: {
          type: 'object',
          properties: {
            id: { type: 'string' },
            email: { type: 'string', format: 'email' },
            name: { type: 'string' },
            createdAt: { type: 'string', format: 'date-time' }
          }
        },
        Question: {
          type: 'object',
          properties: {
            id: { type: 'number' },
            dimension: { 
              type: 'string',
              enum: ['Analytical Reasoning', 'Working Memory', 'Processing Speed', 'Attention & Focus', 'Emotional Regulation']
            },
            type: { 
              type: 'string',
              enum: ['mcq', 'text']
            },
            question_text: { type: 'string' },
            question_sub_text: { type: 'string' },
            options: {
              type: 'array',
              items: {
                type: 'object',
                properties: {
                  id: { type: 'string' },
                  content: { type: 'string' }
                }
              }
            },
            max_time_allowed: { type: 'number' }
          }
        },
        TestSession: {
          type: 'object',
          properties: {
            sessionId: { type: 'string' },
            userId: { type: 'string' },
            status: { 
              type: 'string',
              enum: ['in_progress', 'completed', 'abandoned']
            },
            totalQuestions: { type: 'number' },
            questionsPerDimension: { type: 'number' },
            startedAt: { type: 'string', format: 'date-time' },
            completedAt: { type: 'string', format: 'date-time' },
            expiresAt: { type: 'string', format: 'date-time' },
            score: { type: 'number' },
            dimensionScores: { type: 'object' },
            totalTimeTaken: { type: 'number' },
            questions: {
              type: 'array',
              items: { $ref: '#/components/schemas/Question' }
            },
            answers: {
              type: 'array',
              items: {
                type: 'object',
                properties: {
                  questionId: { type: 'number' },
                  user_answer: { type: 'object' },
                  time_taken_in_seconds: { type: 'number' },
                  isCorrect: { type: 'boolean' },
                  answeredAt: { type: 'string', format: 'date-time' }
                }
              }
            }
          }
        },
        Error: {
          type: 'object',
          properties: {
            success: { type: 'boolean' },
            message: { type: 'string' },
            error: { type: 'string' }
          }
        }
      }
    },
    security: [
      {
        bearerAuth: []
      }
    ]
  },
  apis: [
    './routes/*.js',
    './controllers/*.js',
    './models/*.js'
  ]
};

export const specs = swaggerJsdoc(options);
