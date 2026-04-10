// models/Chat.js
// ===============
// Thin shim — re-exports the Prisma chat delegate.

import prisma from "../prisma/client.js";
export default prisma.chat;
