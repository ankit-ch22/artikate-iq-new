/* eslint-disable @typescript-eslint/no-explicit-any */
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { useLocation, useNavigate } from "react-router-dom";
import { loadBrainMapFromUser } from "../redux/cognitiveTestSlice";
import { getRedirectPath } from "../utils/testCompletion";
import { login } from "../redux/authSlice";

const AuthScreen = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const location = useLocation();
  const isAuthenticated = useSelector((state: any) => state.auth.isAuthenticated);
  const user = useSelector((state: any) => state.auth.user);
  const { loading, error } = useSelector((state: any) => state.auth);

  const [isLogin, setIsLogin] = useState(location.pathname === "/login");
  const [email, setEmail] = useState("");

  const handleSubmit = async () => {
    try {
      await dispatch<any>(login({ email }));
    } catch (err) {
      console.error("Login failed", err);
    }
  };

  const toggleAuthMode = () => {
    const newMode = !isLogin;
    setIsLogin(newMode);
    setEmail("");
    navigate(newMode ? "/login" : "/signup");
  };

  const cognitiveTestState = useSelector((state: any) => state.cognitiveTest);

  useEffect(() => {
    if (isAuthenticated) {
      if (user?.brainMap) {
        dispatch(loadBrainMapFromUser(user.brainMap));
      }
      const redirectPath = getRedirectPath({
        auth: { isAuthenticated, user },
        cognitiveTest: cognitiveTestState,
      });
      navigate(redirectPath);
    }
  }, [isAuthenticated, navigate, user, cognitiveTestState, dispatch]);

  useEffect(() => {
    setIsLogin(location.pathname === "/login");
  }, [location.pathname]);

  return (
    <div
      style={{
        backgroundImage: "url(/loginbg.png)",
        backgroundRepeat: "no-repeat",
        backgroundPosition: "center",
        backgroundSize: "cover",
      }}
      className="min-h-screen w-full px-4"
    >
      <div className="flex py-8 px-5">
        <img src="/logoIcon.svg" alt="Artikate Logo" className="w-44" />
      </div>
      <div className="flex justify-center items-center mt-10">
        <div className="max-w-lg w-full bg-white shadow-xl rounded-2xl px-8 py-8 md:py-14 md:px-10 space-y-8">
          {/* Title */}
          <div className="text-center space-y-1">
            <h1 className="text-3xl font-bold text-deepBlue">
              {isLogin ? "Welcome Back" : "Welcome to Artikate"}
              <span
                style={{
                  background:
                    "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
                  WebkitBackgroundClip: "text",
                  WebkitTextFillColor: "transparent",
                }}
              >
                [IQ]
              </span>
            </h1>
            <p
              style={{
                background:
                  "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
              }}
              className="text-sm"
            >
              {isLogin
                ? "Sign in to continue your learning journey"
                : "Personalized Learning Platform"}
            </p>
          </div>

          {/* Input Fields */}
          <div className="space-y-4">
            <p className="text-center text-sm">
              {isLogin
                ? "Enter your email to sign in."
                : "Enter your email to get started."}
            </p>

            <Input
              name="email"
              type="email"
              placeholder="Email Address"
              className="bg-gray-100"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !loading && email && handleSubmit()}
              disabled={loading}
            />

            {error && (
              <p className="text-red-500 text-sm text-center">{error}</p>
            )}

            <Button
              onClick={handleSubmit}
              disabled={loading || !email}
              className="w-full text-white bg-gradient-to-r shadow-lg from-[#C889BD] to-[#656FFF] transition"
            >
              {loading ? "Signing in..." : isLogin ? "Sign In" : "Sign Up"}
            </Button>
          </div>

          {/* Toggle between Login and Signup */}
          <div className="text-center">
            <p className="text-sm text-gray-600">
              {isLogin ? "Don't have an account? " : "Already have an account? "}
              <button
                onClick={toggleAuthMode}
                className="text-blue-600 hover:text-blue-800 font-medium underline"
              >
                {isLogin ? "Sign up" : "Sign in"}
              </button>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuthScreen;
