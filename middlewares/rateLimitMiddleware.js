// Simple in-memory rate limiting (for production, use Redis)
const rateLimitStore = new Map();

// Rate limiting middleware
export const rateLimiter = (windowMs = 60000, maxRequests = 100) => {
  return (req, res, next) => {
    const key = req.ip || req.connection.remoteAddress;
    const now = Date.now();
    
    if (!rateLimitStore.has(key)) {
      rateLimitStore.set(key, { count: 1, resetTime: now + windowMs });
    } else {
      const record = rateLimitStore.get(key);
      
      if (now > record.resetTime) {
        // Reset window
        record.count = 1;
        record.resetTime = now + windowMs;
      } else {
        record.count++;
      }
      
      if (record.count > maxRequests) {
        return res.status(429).json({
          success: false,
          message: "Too many requests. Please try again later.",
          retryAfter: Math.ceil((record.resetTime - now) / 1000)
        });
      }
    }
    
    next();
  };
};

// Specific rate limiter for answer submissions (more restrictive)
export const answerSubmissionLimiter = (req, res, next) => {
  const key = `${req.ip || req.connection.remoteAddress}_answers`;
  const now = Date.now();
  const windowMs = 10000; // 10 seconds
  const maxRequests = 5; // Max 5 answer submissions per 10 seconds
  
  if (!rateLimitStore.has(key)) {
    rateLimitStore.set(key, { count: 1, resetTime: now + windowMs });
  } else {
    const record = rateLimitStore.get(key);
    
    if (now > record.resetTime) {
      record.count = 1;
      record.resetTime = now + windowMs;
    } else {
      record.count++;
    }
    
    if (record.count > maxRequests) {
      return res.status(429).json({
        success: false,
        message: "Too many answer submissions. Please slow down.",
        retryAfter: Math.ceil((record.resetTime - now) / 1000)
      });
    }
  }
  
  next();
};

// Clean up old entries periodically (every 5 minutes)
setInterval(() => {
  const now = Date.now();
  for (const [key, record] of rateLimitStore.entries()) {
    if (now > record.resetTime) {
      rateLimitStore.delete(key);
    }
  }
}, 5 * 60 * 1000);
