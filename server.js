import cors from "cors";
import dotenv from "dotenv";
import express from "express";
import jwt from "jsonwebtoken";
import session from "express-session";
import path from "path";
import connectDB from "./config/db.js";
import errorHandler from "./middlewares/errorMiddleware.js";
import authRoutes from "./routes/authRoutes.js";
import chatRoutes from "./routes/chatRoutes.js";
import testRoutes from "./routes/testRoutes.js";
import topicRoutes from "./routes/topicRoutes.js";
//import chatRoutes from "./routes/chatRoutes.js";

dotenv.config();
connectDB();

const app = express();

// Debug environment configuration (safe values only)
console.log('[env] FASTAPI_URL:', process.env.FASTAPI_URL);

// Simplified CORS configuration
const corsOptions = {
  origin: function (origin, callback) {
    // Allow requests with no origin (like mobile apps or curl requests)
    if (!origin) return callback(null, true);
    
    const allowedOrigins = process.env.NODE_ENV === 'production' 
      ? [
          'https://artikate.com', 
          'https://www.artikate.com', 
          'https://iq.artikate.com',
          'https://main.d3pcr1ooqabm3v.amplifyapp.com',
          'https://main.d2z3gls6krjolo.amplifyapp.com',
          'http://localhost:5173',  // Add this for local development
          'http://localhost:5174',
          'http://127.0.0.1:5173',
          'http://127.0.0.1:5174'
        ] 
      : null; // dev: allow all localhost origins

    // In dev, allow any localhost/127.0.0.1 origin regardless of port
    if (!allowedOrigins) {
      const isLocalhost = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin);
      return callback(isLocalhost ? null : new Error('Not allowed by CORS'), isLocalhost);
    }

    if (allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      console.log('CORS blocked origin:', origin);
      callback(new Error('Not allowed by CORS'));
    }
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH'],
  allowedHeaders: [
    'Content-Type', 
    'Authorization', 
    'X-Requested-With',
    'Accept',
    'Origin',
    'Access-Control-Request-Method',
    'Access-Control-Request-Headers'
  ],
  optionsSuccessStatus: 200
};

// Apply CORS with error handling
try {
  app.use(cors(corsOptions));
  console.log('✅ CORS middleware applied successfully');
} catch (error) {
  console.error('❌ CORS middleware error:', error);
  // Fallback CORS configuration
  app.use((req, res, next) => {
    res.header('Access-Control-Allow-Origin', req.headers.origin || '*');
    res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS, PATCH');
    res.header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With, Accept, Origin, Access-Control-Request-Method, Access-Control-Request-Headers, Cache-Control, Pragma');
    res.header('Access-Control-Allow-Credentials', 'true');
    next();
  });
}

// Explicitly handle preflight for all routes (helps some proxies/CDNs)
app.options('*', cors(corsOptions));

// Remove conflicting preflight handler - let CORS middleware handle it

// Simplified CORS debugging middleware
app.use((req, res, next) => {
  if (req.method === 'OPTIONS') {
    console.log('🔄 OPTIONS request:', {
      url: req.url,
      origin: req.headers.origin,
      method: req.headers['access-control-request-method']
    });
  }
  next();
});

// Enhanced JSON parsing with error handling
app.use(
  express.json({
    limit: "10mb",
    verify: (req, res, buf) => {
      try {
        JSON.parse(buf);
      } catch (e) {
        res.status(400).json({
          success: false,
          message: "Invalid JSON format",
          error: e.message,
        });
        throw new Error("Invalid JSON");
      }
    },
  })
);
app.use(
  session({
    secret: process.env.SESSION_SECRET || 'your-fallback-session-secret-change-this-in-production',
    resave: true,
    saveUninitialized: true,
    cookie: { 
      secure: process.env.NODE_ENV === "production",
      httpOnly: true,
      sameSite: 'lax',
      maxAge: 10 * 60 * 1000 // 10 minutes
    },
    name: 'artikate.sid'
  })
);



// Basic health check route
app.get("/", (req, res) => {
  res.send("👋 LLM backend running");
});

// Enhanced health check with version info
app.get("/api/health", (req, res) => {
  res.json({
    status: "healthy",
    timestamp: new Date().toISOString(),
    version: "2.0.0-cors-fix",
    environment: process.env.NODE_ENV || "development",
    corsEnabled: true,
    origin: req.headers.origin
  });
});

// CORS test endpoint
app.get("/api/cors-test", (req, res) => {
  res.json({
    success: true,
    message: "CORS is working!",
    timestamp: new Date().toISOString(),
    origin: req.headers.origin,
    userAgent: req.headers['user-agent'],
    environment: process.env.NODE_ENV
  });
});

// CORS test endpoint for POST requests (to test preflight)
app.post("/api/cors-test", (req, res) => {
  res.json({
    success: true,
    message: "CORS POST is working!",
    timestamp: new Date().toISOString(),
    origin: req.headers.origin,
    body: req.body,
    environment: process.env.NODE_ENV
  });
});

// JWT Debug endpoint
app.post("/api/jwt-debug", (req, res) => {
  const token = req.headers.authorization?.replace('Bearer ', '');
  
  if (!token) {
    return res.status(401).json({
      success: false,
      message: "No token provided"
    });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    
    res.json({
      success: true,
      message: "Token is valid",
      decoded: decoded,
      hasJwtSecret: !!process.env.JWT_SECRET,
      jwtSecretLength: process.env.JWT_SECRET?.length || 0
    });
  } catch (error) {
    res.status(401).json({
      success: false,
      message: "Token validation failed",
      error: error.message,
      errorName: error.name,
      hasJwtSecret: !!process.env.JWT_SECRET,
      jwtSecretLength: process.env.JWT_SECRET?.length || 0
    });
  }
});

// Remove specific auth OPTIONS handler - let CORS middleware handle it

// Auth routes
app.use("/api/auth", authRoutes);

// Test routes
app.use("/api/test", testRoutes);

// Topic routes
app.use("/api/topics", topicRoutes);

// Chat routes
app.use("/api/chats", chatRoutes);

// Serve static files from the public directory (after API routes)
app.use(express.static(path.join(process.cwd(), "public")));

// Error handling middleware (should be last)
app.use(errorHandler);

const PORT = process.env.PORT || 5000;

// Enhanced server startup with production logging
const server = app.listen(PORT, () => {
  console.log(`🚀 Server running on port ${PORT}`);
  console.log(`🌍 Environment: ${process.env.NODE_ENV || "development"}`);

  // Production environment check
  if (process.env.NODE_ENV === "production") {
    console.log("🔒 Production mode enabled");
    console.log("📋 Environment variables check:");
    console.log(
      `   DATABASE_URL: ${process.env.DATABASE_URL ? "✅ SET" : "❌ MISSING"}`
    );
    console.log(
      `   JWT_SECRET: ${process.env.JWT_SECRET ? "✅ SET" : "❌ MISSING"}`
    );
    console.log(
      `   SESSION_SECRET: ${
        process.env.SESSION_SECRET ? "✅ SET" : "❌ MISSING"
      }`
    );
  }
});

// Enhanced error handling for production
server.on("error", (error) => {
  console.error("❌ Server error:", error);
  if (error.code === "EADDRINUSE") {
    console.error("Port is already in use. Please try a different port.");
  }
});

process.on("unhandledRejection", (err) => {
  console.error("❌ Unhandled Rejection:", err);
});

process.on("uncaughtException", (err) => {
  console.error("❌ Uncaught Exception:", err);
  process.exit(1);
});
