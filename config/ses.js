import { SESClient, SendEmailCommand } from "@aws-sdk/client-ses";

// AWS SES configuration
const sesConfig = {
  region: process.env.AWS_REGION || "us-east-1",
};

// Only include credentials if both are provided
// Otherwise, AWS SDK will use default credential chain (IAM roles, ~/.aws/credentials, etc.)
if (process.env.AWS_ACCESS_KEY_ID && process.env.AWS_SECRET_ACCESS_KEY) {
  sesConfig.credentials = {
    accessKeyId: process.env.AWS_ACCESS_KEY_ID,
    secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY,
  };
}

// Create SES client
const sesClient = new SESClient(sesConfig);

// Verify SES configuration
const verifySESConfig = async () => {
  try {
    // Test the connection by getting account attributes
    const { GetAccountAttributesCommand } = await import("@aws-sdk/client-ses");
    const command = new GetAccountAttributesCommand({});
    await sesClient.send(command);
    console.log("✅ AWS SES configuration verified successfully");
    return true;
  } catch (error) {
    console.error("❌ AWS SES configuration error:", error.message);
    return false;
  }
};

// Export SES client and verification function
export { sesClient, verifySESConfig };
export default sesClient;
