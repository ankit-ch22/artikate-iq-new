// Test script for AWS SES OTP functionality
import { sesClient, verifySESConfig } from "./config/ses.js";
import { sendOTPEmail } from "./services/sesOtpService.js";

const testSESConnection = async () => {
  console.log("🧪 Testing AWS SES connection...");
  
  try {
    const isConnected = await verifySESConfig();
    if (isConnected) {
      console.log("✅ AWS SES connection successful!");
      return true;
    } else {
      console.log("❌ AWS SES connection failed!");
      return false;
    }
  } catch (error) {
    console.error("❌ SES connection error:", error);
    return false;
  }
};

const testSendEmail = async () => {
  console.log("📧 Testing email sending...");
  
  try {
    const testEmail = "test@example.com"; // Replace with your verified email
    const testOTP = "123456";
    
    const result = await sendOTPEmail(testEmail, testOTP);
    console.log("✅ Email sent successfully:", result);
    return true;
  } catch (error) {
    console.error("❌ Email sending failed:", error);
    return false;
  }
};

// Run tests
const runTests = async () => {
  console.log("🚀 Starting AWS SES tests...\n");
  
  const connectionTest = await testSESConnection();
  
  if (connectionTest) {
    await testSendEmail();
  }
  
  console.log("\n🏁 Tests completed!");
};

// Run if this file is executed directly
if (import.meta.url === `file://${process.argv[1]}`) {
  runTests();
}

export { testSESConnection, testSendEmail };
