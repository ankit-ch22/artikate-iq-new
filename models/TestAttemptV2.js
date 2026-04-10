// models/TestAttemptV2.js
// ========================
// Thin shim — maps to the same testAttempt table (v1 and v2 merged into one model in PostgreSQL).

import prisma from "../prisma/client.js";
export default prisma.testAttempt;
