import axios from 'axios';
import Chat from '../models/Chat.js';

/**
 * Chat ML Service Wrapper
 *
 * Handles:
 * 1. Retrieving chat history from database
 * 2. Formatting chat context for ML service
 * 3. Sending full conversation history to ML service
 * 4. Error handling and fallbacks
 */
class ChatMLWrapper {
  constructor() {
    const rawUrl = process.env.FASTAPI_URL || 'http://localhost:8010';
    this.mlServiceURL = rawUrl.replace(/\/+$/, '');
    this.maxHistoryLength = 50;
    this.requestTimeout = 360000; // 6 min — Ollama on CPU needs time
  }

  formatMessagesForML(messages, userId, topicId) {
    if (!messages || !Array.isArray(messages)) return [];

    return messages
      .slice(-this.maxHistoryLength)
      .map(msg => ({
        role: msg.role || 'user',
        content: msg.content || '',
        user_id: userId,
        topic_id: topicId,
        timestamp: msg.timestamp ? new Date(msg.timestamp).toISOString() : new Date().toISOString(),
      }))
      .filter(msg => msg.content && msg.content.trim().length > 0);
  }

  // Prisma: findFirst replaces Mongoose findOne
  async getChatHistory(sessionId, userId) {
    try {
      const chatSession = await Chat.findFirst({
        where: { sessionId, userId, status: 'active' },
        select: { messages: true, sessionId: true, subName: true, testField: true },
      });
      return chatSession;
    } catch (error) {
      console.error('[ChatMLWrapper] Error retrieving chat history:', error);
      return null;
    }
  }

  prepareChatContext(currentMessage, chatHistory, userId, topicId) {
    const contextMessages = [];

    if (chatHistory && Array.isArray(chatHistory.messages) && chatHistory.messages.length > 0) {
      const historicalMessages = this.formatMessagesForML(chatHistory.messages, userId, topicId);
      contextMessages.push(...historicalMessages);
    }

    contextMessages.push({
      role: 'user',
      content: currentMessage,
      user_id: userId,
      topic_id: topicId,
      timestamp: new Date().toISOString(),
    });

    return contextMessages;
  }

  async checkServiceHealth() {
    try {
      const response = await axios.get(`${this.mlServiceURL}/health`, { timeout: 5000 });
      return response.status === 200;
    } catch (error) {
      console.warn(`[ChatMLWrapper] Health check failed: ${error.message}`);
      return false;
    }
  }

  async sendMessageWithContext({ sessionId, userId, message, topicId, brainMap = null }, options = {}) {
    const {
      includeHistory = true,
      enableAnalytics = true,
    } = options;

    try {
      await this.checkServiceHealth();

      let chatHistory = null;
      if (includeHistory) {
        chatHistory = await this.getChatHistory(sessionId, userId);
        console.log(`[ChatMLWrapper] Retrieved ${chatHistory?.messages?.length || 0} historical messages`);
      }

      const chatContext = this.prepareChatContext(message, chatHistory, userId, topicId);
      console.log(`[ChatMLWrapper] Sending ${chatContext.length} messages to ML service`);

      const response = await axios.post(
        `${this.mlServiceURL}/chat`,
        {
          user_id: userId,
          topic_id: topicId,
          messages: chatContext.map(m => ({ role: m.role, content: m.content })),
          brain_map: brainMap ?? undefined,
        },
        { headers: { 'Content-Type': 'application/json' }, timeout: this.requestTimeout }
      );

      let aiResponse = response.data?.content || response.data?.response;

      if (aiResponse && typeof aiResponse === 'string' && aiResponse.includes('Based on your question about')) {
        throw new Error('ML service returned generic fallback response.');
      }

      if (!aiResponse || (typeof aiResponse === 'string' && aiResponse.trim().length === 0)) {
        aiResponse = 'Sorry, I received an empty response from the service. Please try again.';
      }

      if (enableAnalytics) {
        this.trackChatAnalytics({ sessionId, userId, messageCount: chatContext.length, timestamp: new Date() });
      }

      return {
        success: true,
        content: aiResponse,
        messageId: response.data?.messageId,
        userId: response.data?.user_id || userId,
        contextSize: chatContext.length,
        rawResponse: response.data,
      };
    } catch (error) {
      console.error('[ChatMLWrapper] Error calling ML service:', error.message);

      let errorMessage = error.message;
      if (error.response?.data?.detail) errorMessage = error.response.data.detail;
      else if (error.response?.data?.message) errorMessage = error.response.data.message;

      if (includeHistory && error.response?.status >= 400 && error.response?.status < 500) {
        console.log('[ChatMLWrapper] Retrying with current message only (no history)');
        return this.sendMessageWithContext(
          { sessionId, userId, message, topicId },
          { includeHistory: false, enableAnalytics }
        );
      }

      let userFriendlyMessage = `I encountered an error while processing your question: ${errorMessage}`;
      if (error.response?.status === 404) {
        userFriendlyMessage = `The ML service endpoint was not found. Please check that the service is running on ${this.mlServiceURL}.`;
      } else if (!error.response) {
        userFriendlyMessage = `Cannot connect to ML service at ${this.mlServiceURL}. Error: ${errorMessage}`;
      }

      throw { success: false, error: errorMessage, statusCode: error.response?.status || 500, fallbackMessage: userFriendlyMessage };
    }
  }

  async trackChatAnalytics(metrics) {
    try {
      console.log('[ChatMLWrapper] Analytics tracked:', {
        sessionId: metrics.sessionId,
        messageCount: metrics.messageCount,
        timestamp: metrics.timestamp,
      });
    } catch (error) {
      console.warn('[ChatMLWrapper] Analytics tracking failed:', error.message);
    }
  }
}

export default new ChatMLWrapper();
