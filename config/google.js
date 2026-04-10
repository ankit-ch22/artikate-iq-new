import dotenv from 'dotenv';

dotenv.config();

// Validate required environment variables
const validateConfig = () => {
  const required = ['CLIENT_ID', 'CLIENT_SECRET'];
  const missing = required.filter(key => !process.env[key]);
  
  if (missing.length > 0) {
    console.warn(`⚠️  Missing Google OAuth environment variables: ${missing.join(', ')}`);
    return false;
  }
  return true;
};

const config = {
  clientId: process.env.CLIENT_ID,
  clientSecret: process.env.CLIENT_SECRET,
  redirectUri: process.env.GOOGLE_REDIRECT_URI || 'http://localhost:5000/api/auth/google/callback',
  isConfigured: validateConfig(),
  
  // Debug logging
  debug: {
    nodeEnv: process.env.NODE_ENV,
    redirectUri: process.env.GOOGLE_REDIRECT_URI || 'http://localhost:5000/api/auth/google/callback',
    hasClientId: !!process.env.CLIENT_ID,
    hasClientSecret: !!process.env.CLIENT_SECRET
  },

  // OAuth scopes
  scopes: [
    'openid',
    'email',
    'email',
    'profile'
  ],
  
  // OAuth parameters
  accessType: 'offline',
  prompt: 'consent',
  
  // Token verification
  audience: process.env.CLIENT_ID,
  
  // Session configuration
  sessionSecret: process.env.SESSION_SECRET || 'your-session-secret',
  
  // Security settings
  stateTimeout: 10 * 60 * 1000 // 10 minutes
};

export default config;