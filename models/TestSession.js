// models/TestSession.js
// ======================
// Thin shim — re-exports the Prisma testSession delegate.

import prisma from "../prisma/client.js";
export default prisma.testSession;
