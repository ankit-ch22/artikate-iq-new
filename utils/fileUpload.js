import multer from "multer";
import { S3Client, PutObjectCommand, DeleteObjectCommand } from "@aws-sdk/client-s3";
import path from "path";
import crypto from "crypto";
import { log } from "console";

// AWS S3 client configuration
const s3Config = {
  region: process.env.AWS_REGION || 'us-east-1',
};

// Only include credentials if both are provided
// Otherwise, AWS SDK will use default credential chain (IAM roles, ~/.aws/credentials, etc.)
if (process.env.AWS_ACCESS_KEY_ID && process.env.AWS_SECRET_ACCESS_KEY) {
  s3Config.credentials = {
    accessKeyId: process.env.AWS_ACCESS_KEY_ID,
    secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY,
  };
}

const s3 = new S3Client(s3Config);

// Test S3 client configuration
console.log("S3 Client Configuration:");
console.log("Region:", process.env.AWS_REGION || 'us-east-1');
console.log("Access Key ID:", process.env.AWS_ACCESS_KEY_ID ? "SET" : "NOT SET");
console.log("Secret Access Key:", process.env.AWS_SECRET_ACCESS_KEY ? "SET" : "NOT SET");

// Multer config (memory storage since we directly upload to S3)
const storage = multer.memoryStorage();

const fileFilter = (req, file, cb) => {
  if (file.mimetype === "application/pdf") {
    cb(null, true);
  } else {
    cb(new Error("Only PDF files are allowed"), false);
  }
};

const upload = multer({
  storage,
  fileFilter,
  limits: { fileSize: 10 * 1024 * 1024 }, // 10MB
});

// Middleware for single file upload
export const uploadKnowledgeBase = upload.single("knowledgeBase");

// Debug AWS configuration
console.log("AWS Configuration Debug:");
console.log("AWS_ACCESS_KEY_ID:", process.env.AWS_ACCESS_KEY_ID ? "SET" : "NOT SET");
console.log("AWS_SECRET_ACCESS_KEY:", process.env.AWS_SECRET_ACCESS_KEY ? "SET" : "NOT SET");
console.log("AWS_BUCKET_NAME:", process.env.AWS_BUCKET_NAME || "NOT SET");
console.log("AWS_REGION:", process.env.AWS_REGION || "NOT SET");

// Upload file buffer to S3
export const uploadToS3 = async (file, userId) => {
  // DEV MODE: local storage fallback when AWS creds are not configured
  const hasAwsCreds = process.env.AWS_BUCKET_NAME &&
    process.env.AWS_ACCESS_KEY_ID &&
    process.env.AWS_SECRET_ACCESS_KEY &&
    !process.env.AWS_ACCESS_KEY_ID.includes("your_aws");

  if (!hasAwsCreds) {
    const fs = await import("fs");
    const uploadDir = `/app/uploads/${userId}`;
    fs.mkdirSync(uploadDir, { recursive: true });
    const ext = path.extname(file.originalname);
    const uniqueName = `${crypto.randomUUID()}${ext}`;
    const localPath = `${uploadDir}/${uniqueName}`;
    fs.writeFileSync(localPath, file.buffer);
    console.log("[DEV] Saved file locally:", localPath);
    return `local://${localPath}`;
  }

  try {
    // Validate required environment variables
    if (!process.env.AWS_BUCKET_NAME) {
      console.log(process.env.AWS_BUCKET_NAME)
      throw new Error("AWS_BUCKET_NAME environment variable is not set");
    }
    if (!process.env.AWS_REGION) {
      throw new Error("AWS_REGION environment variable is not set");
    }
    if (!process.env.AWS_ACCESS_KEY_ID) {
      throw new Error("AWS_ACCESS_KEY_ID environment variable is not set");
    }
    if (!process.env.AWS_SECRET_ACCESS_KEY) {
      throw new Error("AWS_SECRET_ACCESS_KEY environment variable is not set");
    }

    const ext = path.extname(file.originalname);
    const uniqueName = `${userId}/${crypto.randomUUID()}${ext}`;

    const params = {
      Bucket: process.env.AWS_BUCKET_NAME,
      Key: uniqueName,
      Body: file.buffer,
      ContentType: file.mimetype,
    };

    console.log("S3 upload params:", {
      Bucket: process.env.AWS_BUCKET_NAME,
      Key: uniqueName,
      ContentType: file.mimetype,
      BodySize: file.buffer.length
    });
    
    console.log("Attempting S3 upload...");
    const result = await s3.send(new PutObjectCommand(params));
    console.log("S3 upload successful:", result);

    // Return S3 file URL
    return `https://${process.env.AWS_BUCKET_NAME}.s3.${process.env.AWS_REGION}.amazonaws.com/${uniqueName}`;
  } catch (error) {
    console.error("S3 upload error:", error);
    console.error("S3 error details:", {
      name: error.name,
      message: error.message,
      code: error.code,
      statusCode: error.$metadata?.httpStatusCode,
      requestId: error.$metadata?.requestId
    });
    
    if (error.message.includes("environment variable")) {
      throw new Error(`S3 Configuration Error: ${error.message}`);
    }
    
    // Provide more specific error messages based on the actual S3 error
    if (error.name === 'NoSuchBucket') {
      throw new Error(`S3 Error: Bucket '${process.env.AWS_BUCKET_NAME}' does not exist`);
    } else if (error.name === 'AccessDenied') {
      throw new Error(`S3 Error: Access denied. Check your AWS credentials and bucket permissions`);
    } else if (error.name === 'InvalidAccessKeyId') {
      throw new Error(`S3 Error: Invalid AWS Access Key ID`);
    } else if (error.name === 'SignatureDoesNotMatch') {
      throw new Error(`S3 Error: Invalid AWS Secret Access Key`);
    } else if (error.name === 'NetworkingError') {
      throw new Error(`S3 Error: Network error. Check your internet connection and AWS region`);
    } else {
      throw new Error(`S3 Error: ${error.name} - ${error.message}`);
    }
  }
};

// Delete file from S3
export const deleteFromS3 = async (fileUrl) => {
  try {
    // Extract key from S3 URL
    const urlParts = fileUrl.split('/');
    const key = urlParts.slice(3).join('/'); // Remove protocol, bucket, and region parts

    const params = {
      Bucket: process.env.AWS_BUCKET_NAME,
      Key: key,
    };

    await s3.send(new DeleteObjectCommand(params));
    return true;
  } catch (error) {
    console.error("S3 delete error:", error);
    throw new Error("Error deleting file from S3");
  }
};

// Error handling middleware
export const handleUploadError = (error, req, res, next) => {
  if (error instanceof multer.MulterError) {
    if (error.code === "LIMIT_FILE_SIZE") {
      return res.status(400).json({
        success: false,
        message: "File size too large. Maximum size is 10MB.",
      });
    }
    return res.status(400).json({
      success: false,
      message: "File upload error",
      error: error.message,
    });
  }

  if (error.message === "Only PDF files are allowed") {
    return res.status(400).json({
      success: false,
      message: "Only PDF files are allowed",
    });
  }

  next(error);
};
