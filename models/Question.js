// models/Question.js
// ===================
// Thin shim — re-exports the Prisma question delegate.

import prisma from "../prisma/client.js";
export default prisma.question;
