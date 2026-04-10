import TestSession from "../models/TestSession.js";
import jwt from "jsonwebtoken";

// Middleware to verify user owns the test session
// export const verifyTestSessionOwnership = async (req, res, next) => {
//   try {
//     const token = req.headers.authorization?.replace('Bearer ', '');
    
//     if (!token) {
//       return res.status(401).json({
//         success: false,
//         message: "Access token required"
//       });
//     }

//     // Verify JWT token
//     const decoded = jwt.verify(token, process.env.JWT_SECRET);
//     const userId = decoded.userId;

//     // Get sessionId from params or body
//     const sessionId = req.params.sessionId || req.body.sessionId;
    
//     if (!sessionId) {
//       return res.status(400).json({
//         success: false,
//         message: "Session ID required"
//       });
//     }

//     // Find test session and verify ownership
//     const testSession = await TestSession.findOne({ sessionId });
    
//     if (!testSession) {
//       return res.status(404).json({
//         success: false,
//         message: "Test session not found"
//       });
//     }

//     if (testSession.userId !== userId) {
//       return res.status(403).json({
//         success: false,
//         message: "Access denied: You don't own this test session"
//       });
//     }

//     // Add test session to request for use in controllers
//     req.testSession = testSession;
//     req.userId = userId;
//     next();
//   } catch (error) {
//     if (error.name === 'JsonWebTokenError') {
//       return res.status(401).json({
//         success: false,
//         message: "Invalid token"
//       });
//     }
    
//     console.error("Test auth middleware error:", error);
//     res.status(500).json({
//       success: false,
//       message: "Authentication error"
//     });
//   }
// };

// Middleware to verify user authentication for test operations
export const verifyUserAuth = async (req, res, next) => {
  console.log('🚀 verifyUserAuth middleware called for:', req.url);
  
  try {
    const authHeader = req.headers.authorization;
    console.log('📋 Auth header:', authHeader ? 'Present' : 'Missing');
    
    const token = authHeader?.replace('Bearer ', '');
    console.log('🔑 Token extracted:', token ? `${token.substring(0, 20)}...` : 'None');
    
    if (!token) {
      console.log('❌ No token found, returning 401');
      return res.status(401).json({
        success: false,
        message: "Access token required"
      });
    }

    console.log('🔍 Verifying token with JWT_SECRET...');
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    console.log('✅ Token verified successfully:', {
      userId: decoded.userId,
      id: decoded.id,
      exp: new Date(decoded.exp * 1000).toISOString(),
      iat: new Date(decoded.iat * 1000).toISOString()
    });
    
    req.userId = decoded.userId;
    console.log('✅ Setting req.userId to:', req.userId);
    console.log('✅ Calling next() to continue to controller');
    next();
  } catch (error) {
    console.error("❌ User auth middleware error:", {
      errorName: error.name,
      errorMessage: error.message,
      hasJwtSecret: !!process.env.JWT_SECRET,
      jwtSecretLength: process.env.JWT_SECRET?.length,
      token: token ? `${token.substring(0, 20)}...` : 'None'
    });
    
    if (error.name === 'JsonWebTokenError') {
      console.log('❌ JWT Error, returning 401');
      return res.status(401).json({
        success: false,
        message: "Invalid token",
        error: error.message
      });
    }
    
    console.log('❌ Other error, returning 500');
    res.status(500).json({
      success: false,
      message: "Authentication error",
      error: error.message
    });
  }
};
