// models/OTP.js
// ==============
// Thin shim — re-exports the Prisma otp delegate.
// Note: MongoDB TTL auto-deletion is replaced by cleanupExpiredOTPs() in sesOtpService.js.

import prisma from "../prisma/client.js";
export default prisma.otp;
