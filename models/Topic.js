// models/Topic.js
// ================
// Thin shim — re-exports the Prisma topic delegate.

import prisma from "../prisma/client.js";
export default prisma.topic;
