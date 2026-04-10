const errorHandler = (err, req, res, next) => {
  console.error("❌", err.message);

  let statusCode = err.statusCode || 500;
  let message = err.message || "Server Error";

  // Prisma unique constraint violation (replaces Mongoose code 11000)
  if (err.code === "P2002") {
    statusCode = 400;
    message = "Duplicate field value entered";
  }

  // Prisma record not found (replaces Mongoose CastError on findById)
  if (err.code === "P2025") {
    statusCode = 404;
    message = "Record not found";
  }

  // Prisma foreign key constraint failure
  if (err.code === "P2003") {
    statusCode = 400;
    message = "Related record not found";
  }

  res.status(statusCode).json({
    success: false,
    message,
  });
};

export default errorHandler;
