import Chat from '../models/Chat.js';
import User from '../models/User.js';
import asyncHandler from '../utils/asyncHandler.js';
import axios from 'axios';
import { v4 as uuidv4 } from 'uuid';
import chatMLWrapper from '../services/chatMLWrapper.js';

// ---------------------------------------------------------------------------
// Legacy endpoint — single message create
// ---------------------------------------------------------------------------
export const createChat = asyncHandler(async (req, res) => {
  try {
    const { topic, fastApiId } = req.body;
    const userId = req.headers.authorization?.replace('Bearer ', '') || req.user?.id;

    if (!topic) return res.status(400).json({ success: false, message: 'Topic is required' });
    if (!userId) return res.status(401).json({ success: false, message: 'Bearer token is required' });

    let fastApiData = null;
    try {
      const fastApiResponse = await axios.get(`${process.env.FASTAPI_URL}/chat`, {
        headers: { Authorization: `Bearer ${userId}`, 'Content-Type': 'application/json' },
        params: { topic, fastApiId },
      });
      fastApiData = fastApiResponse.data;
    } catch (fastApiError) {
      console.warn('Failed to fetch from FastAPI service:', fastApiError.message);
    }

    const newChat = await Chat.create({
      data: {
        userId,
        topic,
        role: fastApiData?.role || 'user',
        content: fastApiData?.content || 'Message from FastAPI service',
        fastApiId: fastApiId || fastApiData?.id || null,
      },
    });

    res.status(201).json({ success: true, message: 'Chat message created successfully', data: newChat });
  } catch (error) {
    console.error('Error in createChat:', error);
    res.status(500).json({ success: false, message: 'Failed to create chat message', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// Legacy — paginated chat history
// ---------------------------------------------------------------------------
export const getChatHistory = asyncHandler(async (req, res) => {
  try {
    const userId = req.headers.authorization?.replace('Bearer ', '') || req.user?.id;
    const { page = 1, limit = 50, topic } = req.query;

    if (!userId) return res.status(401).json({ success: false, message: 'Bearer token is required' });

    const where = { userId };
    if (topic) where.topic = topic;

    const skip = (page - 1) * limit;

    const [chats, total] = await Promise.all([
      Chat.findMany({ where, orderBy: { createdAt: 'desc' }, skip, take: parseInt(limit) }),
      Chat.count({ where }),
    ]);

    res.status(200).json({
      success: true,
      data: chats,
      pagination: {
        currentPage: parseInt(page),
        totalPages: Math.ceil(total / limit),
        totalItems: total,
        itemsPerPage: parseInt(limit),
      },
    });
  } catch (error) {
    console.error('Error in getChatHistory:', error);
    res.status(500).json({ success: false, message: 'Failed to retrieve chat history', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// Legacy — get chat by id
// ---------------------------------------------------------------------------
export const getChatById = asyncHandler(async (req, res) => {
  try {
    const { chatId } = req.params;
    const userId = req.headers.authorization?.replace('Bearer ', '') || req.user?.id;

    if (!userId) return res.status(401).json({ success: false, message: 'Bearer token is required' });

    const chat = await Chat.findFirst({ where: { id: chatId, userId } });
    if (!chat) return res.status(404).json({ success: false, message: 'Chat not found' });

    res.status(200).json({ success: true, data: chat });
  } catch (error) {
    console.error('Error in getChatById:', error);
    res.status(500).json({ success: false, message: 'Failed to retrieve chat', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// Legacy — delete chat
// ---------------------------------------------------------------------------
export const deleteChat = asyncHandler(async (req, res) => {
  try {
    const { chatId } = req.params;
    const userId = req.headers.authorization?.replace('Bearer ', '') || req.user?.id;

    if (!userId) return res.status(401).json({ success: false, message: 'Bearer token is required' });

    const chat = await Chat.findFirst({ where: { id: chatId, userId } });
    if (!chat) return res.status(404).json({ success: false, message: 'Chat not found' });

    await Chat.delete({ where: { id: chatId } });

    res.status(200).json({ success: true, message: 'Chat deleted successfully', data: chat });
  } catch (error) {
    console.error('Error in deleteChat:', error);
    res.status(500).json({ success: false, message: 'Failed to delete chat', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// Legacy — chat stats (aggregation replaced with Prisma groupBy)
// ---------------------------------------------------------------------------
export const getChatStats = asyncHandler(async (req, res) => {
  try {
    const userId = req.headers.authorization?.replace('Bearer ', '') || req.user?.id;
    if (!userId) return res.status(401).json({ success: false, message: 'Bearer token is required' });

    const totalChats = await Chat.count({ where: { userId } });
    const topics = await Chat.findMany({
      where: { userId },
      select: { topic: true },
      distinct: ['topic'],
    });

    res.status(200).json({
      success: true,
      data: { totalChats, uniqueTopics: topics.length },
    });
  } catch (error) {
    console.error('Error in getChatStats:', error);
    res.status(500).json({ success: false, message: 'Failed to retrieve chat statistics', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 1. Create new chat session
// ---------------------------------------------------------------------------
export const createNewChatSession = asyncHandler(async (req, res) => {
  try {
    const { subName, testField, pdfUrl, brainMap, topicId } = req.body;
    const userId = req.user?.userId || req.user?.id;

    if (!subName || !testField) {
      return res.status(400).json({ success: false, message: 'subName and testField are required' });
    }
    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    const sessionId = uuidv4();

    if (pdfUrl) {
      if (!topicId) return res.status(400).json({ success: false, message: 'topicId is required for topic isolation' });

      const fastApiBaseUrl = (process.env.FASTAPI_URL || '').replace(/\/+$/, '');
      let fastApiPayload = { pdf_url: pdfUrl, user_id: userId, topic_id: topicId.toString() };

      if (brainMap && typeof brainMap === 'object') {
        const requiredFields = ['total_score', 'total_attempted', 'total_incorrect', 'strongest_dimension', 'weakest_dimension', 'persona_tags', 'summary'];
        if (requiredFields.every(f => Object.prototype.hasOwnProperty.call(brainMap, f))) {
          fastApiPayload.brain_map = brainMap;
        }
      }

      try {
        await axios.post(`${fastApiBaseUrl}/upload-pdf-and-brain`, fastApiPayload);
      } catch (fastApiError) {
        console.error('[createNewChatSession] Failed to upload to ML service:', fastApiError.message);
        // Non-blocking — continue creating session
      }
    }

    const chatTopicId = topicId || sessionId;

    const newChat = await Chat.create({
      data: {
        userId,
        sessionId,
        subName,
        testField,
        topic: chatTopicId.toString(),
        role: 'system',
        content: `Chat session created for ${subName} - ${testField}`,
        status: 'active',
        messages: [],
      },
    });

    res.status(201).json({
      success: true,
      message: 'Chat session created successfully',
      sessionId: newChat.sessionId,
      subName: newChat.subName,
      testField: newChat.testField,
      createdAt: newChat.createdAt,
    });
  } catch (error) {
    console.error('Error in createNewChatSession:', error);
    res.status(500).json({ success: false, message: 'Failed to create chat session', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 2. Send message and get AI response
// ---------------------------------------------------------------------------
export const sendMessage = asyncHandler(async (req, res) => {
  try {
    const { sessionId, message } = req.body;
    const userId = req.user?.userId || req.user?.id;

    if (!sessionId || !message) {
      return res.status(400).json({ success: false, message: 'sessionId and message are required' });
    }
    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    // Find session — try sessionId first, then topic (legacy)
    let chatSession = await Chat.findFirst({
      where: { sessionId, userId, status: 'active' },
    });

    if (!chatSession) {
      chatSession = await Chat.findFirst({
        where: { userId, status: 'active', OR: [{ sessionId }, { topic: sessionId }] },
      });
    }

    // Auto-create session if none found
    if (!chatSession) {
      const newSessionId = uuidv4();
      chatSession = await Chat.create({
        data: {
          userId,
          sessionId: newSessionId,
          subName: 'Auto-created Session',
          testField: 'General',
          role: 'system',
          content: `Chat session auto-created for topic ${sessionId}`,
          status: 'active',
          messages: [],
        },
      });
    }

    const topicId = chatSession.topic || chatSession.testField;
    if (!topicId) {
      return res.status(400).json({ success: false, message: 'Topic ID is required.' });
    }

    // Fetch user's brain map for personalised response depth
    let brainMap = null;
    try {
      const userRecord = await User.findFirst({ where: { userId }, select: { brainMap: true } });
      brainMap = userRecord?.brainMap ?? null;
    } catch (_) { /* non-critical */ }

    // Build updated messages array (JSON column)
    const currentMessages = Array.isArray(chatSession.messages) ? chatSession.messages : [];
    const userMessage = { role: 'user', content: message, timestamp: new Date().toISOString() };
    const updatedMessages = [...currentMessages, userMessage];

    let aiResponse = 'Sorry, I encountered an error. Please try again.';
    try {
      const mlServiceResponse = await chatMLWrapper.sendMessageWithContext(
        { sessionId: chatSession.sessionId, userId, message, topicId: topicId.toString(), brainMap },
        { includeHistory: true, enableAnalytics: true }
      );
      if (mlServiceResponse.success && mlServiceResponse.content) {
        aiResponse = mlServiceResponse.content;
      }
    } catch (mlError) {
      console.error('[sendMessage] ML service error:', mlError);
      aiResponse = mlError.fallbackMessage || `I encountered an error: ${mlError.error || 'Unknown error'}`;
    }

    const assistantMessage = { role: 'assistant', content: aiResponse, timestamp: new Date().toISOString() };
    const finalMessages = [...updatedMessages, assistantMessage];

    await Chat.update({
      where: { id: chatSession.id },
      data: { messages: finalMessages },
    });

    res.status(200).json({
      success: true,
      message: 'Message sent successfully',
      response: aiResponse,
      sessionId: chatSession.sessionId,
    });
  } catch (error) {
    console.error('Error in sendMessage:', error);
    res.status(500).json({ success: false, message: 'Failed to send message', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 3. Get chat session messages
// ---------------------------------------------------------------------------
export const getChatMessages = asyncHandler(async (req, res) => {
  try {
    const { sessionId } = req.params;
    const userId = req.user?.id || req.headers.authorization?.replace('Bearer ', '');

    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    const chatSession = await Chat.findFirst({ where: { sessionId, userId } });
    if (!chatSession) return res.status(404).json({ success: false, message: 'Chat session not found' });

    res.status(200).json({
      success: true,
      sessionId: chatSession.sessionId,
      subName: chatSession.subName,
      testField: chatSession.testField,
      status: chatSession.status,
      messages: chatSession.messages,
      createdAt: chatSession.createdAt,
      updatedAt: chatSession.updatedAt,
    });
  } catch (error) {
    console.error('Error in getChatMessages:', error);
    res.status(500).json({ success: false, message: 'Failed to retrieve chat messages', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 4. Get user's chat sessions
// ---------------------------------------------------------------------------
export const getUserChatSessions = asyncHandler(async (req, res) => {
  try {
    const userId = req.user?.id || req.headers.authorization?.replace('Bearer ', '');
    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    const chatSessions = await Chat.findMany({
      where: { userId, sessionId: { not: null }, status: 'active' },
      orderBy: { updatedAt: 'desc' },
      select: {
        sessionId: true,
        subName: true,
        testField: true,
        status: true,
        messages: true,
        createdAt: true,
        updatedAt: true,
      },
    });

    const sessionsWithCount = chatSessions.map(session => ({
      sessionId:    session.sessionId,
      subName:      session.subName,
      testField:    session.testField,
      status:       session.status,
      messageCount: Array.isArray(session.messages) ? session.messages.length : 0,
      createdAt:    session.createdAt,
      updatedAt:    session.updatedAt,
    }));

    res.status(200).json({ success: true, chatSessions: sessionsWithCount });
  } catch (error) {
    console.error('Error in getUserChatSessions:', error);
    res.status(500).json({ success: false, message: 'Failed to retrieve user chat sessions', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 5. Close chat session
// ---------------------------------------------------------------------------
export const closeChatSession = asyncHandler(async (req, res) => {
  try {
    const { sessionId } = req.params;
    const userId = req.user?.id || req.headers.authorization?.replace('Bearer ', '');
    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    const chatSession = await Chat.findFirst({ where: { sessionId, userId } });
    if (!chatSession) return res.status(404).json({ success: false, message: 'Chat session not found' });

    await Chat.update({ where: { id: chatSession.id }, data: { status: 'closed' } });

    res.status(200).json({ success: true, message: 'Chat session closed successfully', sessionId });
  } catch (error) {
    console.error('Error in closeChatSession:', error);
    res.status(500).json({ success: false, message: 'Failed to close chat session', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 6. Upload PDF and Brain Map (proxy to FastAPI)
// ---------------------------------------------------------------------------
export const uploadPdfAndBrainMap = asyncHandler(async (req, res) => {
  try {
    const { pdfUrl, brainMap, topicId } = req.body;
    const userId = req.user?.id || req.headers.authorization?.replace('Bearer ', '');

    if (!pdfUrl || !brainMap) {
      return res.status(400).json({ success: false, message: 'pdfUrl and brainMap are required' });
    }
    if (!userId) return res.status(401).json({ success: false, message: 'User authentication required' });

    try {
      const fastApiResponse = await axios.post(`${process.env.FASTAPI_URL}/upload-pdf-and-brain`, {
        pdf_url: pdfUrl, brain_map: brainMap, topic_id: topicId || undefined,
      });
      res.status(200).json({ success: true, message: 'PDF and brain map uploaded successfully', data: fastApiResponse.data });
    } catch (fastApiError) {
      res.status(500).json({ success: false, message: 'Failed to upload to FastAPI service', error: fastApiError.message });
    }
  } catch (error) {
    console.error('Error in uploadPdfAndBrainMap:', error);
    res.status(500).json({ success: false, message: 'Failed to upload PDF and brain map', error: error.message });
  }
});

// ---------------------------------------------------------------------------
// 7 & 8. Files proxy endpoints
// ---------------------------------------------------------------------------
export const getFiles = asyncHandler(async (req, res) => {
  try {
    const fastApiResponse = await axios.get(`${process.env.FASTAPI_URL}/files`);
    res.status(200).json({ success: true, data: fastApiResponse.data });
  } catch (fastApiError) {
    res.status(500).json({ success: false, message: 'Failed to retrieve files from FastAPI service', error: fastApiError.message });
  }
});

export const deleteFiles = asyncHandler(async (req, res) => {
  try {
    const fastApiResponse = await axios.delete(`${process.env.FASTAPI_URL}/files`);
    res.status(200).json({ success: true, data: fastApiResponse.data });
  } catch (fastApiError) {
    res.status(500).json({ success: false, message: 'Failed to delete files from FastAPI service', error: fastApiError.message });
  }
});

// ---------------------------------------------------------------------------
// Legacy — sync from FastAPI
// ---------------------------------------------------------------------------
export const syncFromFastAPI = asyncHandler(async (req, res) => {
  try {
    const { topic, fastApiId } = req.body;
    const userId = req.user?.id || req.headers.authorization?.replace('Bearer ', '');

    if (!userId || !topic) {
      return res.status(400).json({ success: false, message: 'Bearer token and topic are required' });
    }

    const existingChat = await Chat.findFirst({ where: { userId, topic, fastApiId } });
    if (existingChat) {
      return res.status(200).json({ success: true, message: 'Chat already exists', data: existingChat });
    }

    try {
      const fastApiResponse = await axios.get(`${process.env.FASTAPI_URL}/chat`, {
        headers: { Authorization: `Bearer ${userId}`, 'Content-Type': 'application/json' },
        params: { topic, fastApiId },
      });
      const fastApiData = fastApiResponse.data;
      const newChat = await Chat.create({
        data: {
          userId, topic,
          role: fastApiData.role || 'user',
          content: fastApiData.content || 'Message from FastAPI',
          fastApiId: fastApiId || fastApiData.id,
        },
      });
      res.status(201).json({ success: true, message: 'Chat synced from FastAPI successfully', data: newChat });
    } catch (fastApiError) {
      res.status(500).json({ success: false, message: 'Failed to fetch from FastAPI service', error: fastApiError.message });
    }
  } catch (error) {
    console.error('Error in syncFromFastAPI:', error);
    res.status(500).json({ success: false, message: 'Failed to sync from FastAPI', error: error.message });
  }
});