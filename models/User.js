// models/User.js
// ===============
// Thin shim — re-exports the Prisma user delegate.
// Use Prisma query API: User.findUnique(), User.create(), User.update(), etc.

import prisma from "../prisma/client.js";
export default prisma.user;
