import crypto from "crypto";
import { SendEmailCommand } from "@aws-sdk/client-ses";
import sesClient from "../config/ses.js";
import OTP from "../models/OTP.js";

// Generate a 6-digit OTP
export const generateOTP = () => {
  return crypto.randomInt(100000, 999999).toString();
};

// Send OTP via AWS SES
export const sendOTPEmail = async (email, otpCode, userName) => {
  const params = {
    Source: process.env.SES_FROM_EMAIL
      ? `CCCS <${process.env.SES_FROM_EMAIL}>`
      : "CCCS <noreply@yourdomain.com>",
    Destination: {
      ToAddresses: [email],
    },
    Message: {
      Subject: {
        Data: ":closed_lock_with_key: CCCS Login Verification Code",
        Charset: "UTF-8",
      },
      Body: {
        Html: {
          Data: `
            <!doctype html>
            <html>
              <head>
                <meta name="viewport" content="width=device-width, initial-scale=1" />
                <meta http-equiv="Content-Type" content="text/html; charset=UTF-8" />
                <title>CCCS Login Verification Code</title>
              </head>
              <body style="margin:0; padding:0; background-color:#f2f4f8; font-family: Arial, Helvetica, sans-serif;">
                <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#0b1f3a; padding: 32px 0;">
                  <tr>
                    <td align="center">
                      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px; width:100%; background-color:#ffffff; border-radius:8px; overflow:hidden;">
                        <tr>
                          <td style="padding:24px 24px 16px 24px; background-color:#0b1f3a;">
                            <h1 style="color:#ffffff; font-size:20px; margin:0;">Centralized Control & Command System</h1>
                          </td>
                        </tr>
                        <tr>
                          <td style="padding:24px;">
                            <p style="color:#0b1f3a; font-size:16px; margin:0 0 16px 0;">Dear ${userName ?? email.split("@")[0]},</p>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 16px 0;">We received a request to sign in to your CCCS (Centralized Control and Command System) account.</p>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 12px 0;">Your one-time verification code is:</p>
                            <div style="background-color:#f2f4f8; border:2px solid #0b1f3a; border-radius:6px; padding:16px; text-align:center; margin:16px 0;">
                              <span style="display:inline-block; color:#0b1f3a; font-size:28px; font-weight:bold; letter-spacing:6px;">${otpCode}</span>
                            </div>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 16px 0;">This code is valid for the next <strong>180 seconds</strong>. Please do not share it with anyone.</p>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 16px 0;">If you did not initiate this request, you can safely ignore this email—your account remains secure.</p>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 24px 0;">For security reasons, CCCS will never ask for your password or verification code over email or phone.</p>
                            <p style="color:#0b1f3a; font-size:15px; font-weight:bold; margin:0 0 8px 0;">Stay Secure,</p>
                            <p style="color:#1a1a1a; font-size:15px; margin:0 0 24px 0;">Centralized Control & Command System</p>
                            <p style="color:#6b7280; font-size:13px; margin:0 0 4px 0;">[Do not reply to this automated email]</p>
                          </td>
                        </tr>
                      </table>
                    </td>
                  </tr>
                </table>
              </body>
            </html>
          `,
          Charset: "UTF-8",
        },
        Text: {
          Data: `Dear ${userName ?? email.split("@")[0]},\n\nYour one-time verification code is: ${otpCode}\n\nThis code is valid for the next 180 seconds.\n\nStay Secure,\nCCCS`,
          Charset: "UTF-8",
        },
      },
    },
  };

  try {
    const command = new SendEmailCommand(params);
    const result = await sesClient.send(command);
    console.log("OTP email sent successfully via AWS SES:", result.MessageId);
    return { success: true, messageId: result.MessageId };
  } catch (error) {
    console.error("Failed to send OTP email via AWS SES:", error);
    throw new Error(`Failed to send OTP email: ${error.message}`);
  }
};

// Store OTP in database
export const storeOTP = async (email, otpCode) => {
  try {
    // Delete any existing unused OTPs for this email
    await OTP.deleteMany({ where: { email, isUsed: false } });

    const expiresAt = new Date(Date.now() + 3 * 60 * 1000); // 3 minutes

    const otp = await OTP.create({
      data: { email, code: otpCode, expiresAt },
    });

    return otp;
  } catch (error) {
    console.error("Failed to store OTP:", error);
    throw new Error("Failed to store OTP");
  }
};

// Verify OTP
export const verifyOTP = async (email, otpCode) => {
  try {
    const otp = await OTP.findFirst({
      where: {
        email,
        code: otpCode,
        isUsed: false,
        expiresAt: { gt: new Date() },
      },
    });

    if (!otp) {
      return { success: false, message: "Invalid or expired OTP" };
    }

    if (otp.attempts >= 5) {
      return { success: false, message: "Too many attempts. Please request a new OTP." };
    }

    await OTP.update({ where: { id: otp.id }, data: { isUsed: true } });

    return { success: true, message: "OTP verified successfully" };
  } catch (error) {
    console.error("Failed to verify OTP:", error);
    throw new Error("Failed to verify OTP");
  }
};

// Increment OTP attempts
export const incrementOTPAttempts = async (email, otpCode) => {
  try {
    const otp = await OTP.findFirst({
      where: {
        email,
        code: otpCode,
        isUsed: false,
        expiresAt: { gt: new Date() },
      },
    });

    if (otp) {
      await OTP.update({
        where: { id: otp.id },
        data: { attempts: { increment: 1 } },
      });
    }
  } catch (error) {
    console.error("Failed to increment OTP attempts:", error);
  }
};

// Clean up expired OTPs (replaces MongoDB TTL index)
export const cleanupExpiredOTPs = async () => {
  try {
    const result = await OTP.deleteMany({
      where: { expiresAt: { lt: new Date() } },
    });
    console.log(`Cleaned up ${result.count} expired OTPs`);
    return result.count;
  } catch (error) {
    console.error("Failed to cleanup expired OTPs:", error);
    throw error;
  }
};
