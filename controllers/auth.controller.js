import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import { v4 as uuidv4 } from "uuid";
import User from "../models/User.js";
import ErrorResponse from "../utils/errorResponse.js";

// Token Generator
// JWT carries: id (User.id UUID PK) and userId (User.userId business UUID)
const generateToken = (user) => {
  return jwt.sign(
    { id: user.id, userId: user.userId },
    process.env.JWT_SECRET,
    { expiresIn: "7d" }
  );
};

// Single-step login: POST /api/auth/login { email }
// Creates user if not exists, returns JWT immediately — no OTP required.
export const login = async (req, res, next) => {
  const { email } = req.body;
  if (!email) return next(new ErrorResponse("Email is required", 400));

  try {
    let user = await User.findUnique({ where: { email } });
    if (!user) {
      user = await User.create({
        data: {
          name: email.split("@")[0],
          email,
          password: await bcrypt.hash(uuidv4(), 10),
          isEmailVerified: true,
        },
      });
    } else if (!user.isEmailVerified) {
      user = await User.update({ where: { id: user.id }, data: { isEmailVerified: true } });
    }

    const token = generateToken(user);
    res.status(200).json({
      success: true,
      message: "Login successful",
      user: { id: user.id, userId: user.userId, name: user.name, email: user.email, brainMap: user.brainMap ?? null, isEmailVerified: user.isEmailVerified },
      token,
    });
  } catch (error) {
    console.error("Login error:", error);
    next(new ErrorResponse("Failed to login", 500));
  }
};

// Keep legacy exports so existing /send-otp and /verify-otp routes don't break
export const sendEmailOTP = login;
export const verifyEmailOTP = login;
export const verifyEmailOTPs = login;
