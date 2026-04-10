/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import TestLoading from "@/components/CognitiveTest/TestLoading";
import TestQuestions from "@/components/CognitiveTest/TestQuestions";
import { TestResult } from "@/components/CognitiveTest/TestResult";
import { startTest } from "@/redux/cognitiveTestSlice";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

const CognitiveScreenTest = () => {
  const dispatch = useDispatch();
  const getQuestionsPoolState = useSelector((state: any) => state.cognitiveTest.getQuestionsPoolState);

  const [loading, setLoading] = useState(false); 

  // const brainMapData = useSelector((state:any) => state.auth.brainMap);
  const brainMap = useSelector((state:any) => state.cognitiveTest.brainMapData);
  const brainMapState = useSelector((state:any) => state.cognitiveTest.getBrainMapDataState);

  const questions = useSelector((state: any) => state.cognitiveTest.questionsPool.questions);
  const userId = useSelector((state: any) => state.auth.user.userId);
  const userName = useSelector((state: any) => state.auth.user.name);

  const [step, setStep] = useState<"intro" | "question" | "loading" | "result">("intro");

  // When questions are fetched, move to question screen
  useEffect(() => {
    if (getQuestionsPoolState === "fulfilled") {
      setLoading(false);
      setStep("question");
    }
  }, [getQuestionsPoolState]);

  // ✅ As soon as brain map is ready, leave loading and show results
  useEffect(() => {
    const brainMapReady = brainMapState === "fulfilled" && brainMap != null;
    if (step === "loading" && brainMapReady) {
      setStep("result");
    }
    // Handle submission failure — don't leave user stuck on loading screen
    if (step === "loading" && brainMapState === "rejected") {
      setStep("result");
    }
  }, [brainMapState, brainMap, step]);

  const handleStartTest = () => {
    const token = localStorage.getItem('token');
    dispatch(startTest({ userId, token }));
    setLoading(true); // spinner on the intro CTA
  };

  const handleTestComplete = () => {
    // When answers are submitted (likely triggers brain map fetch elsewhere),
    // switch to loading; the effect above will flip to "result" once ready.
    setStep("loading");
  };

  return (
    <div
      style={{ backgroundImage: "url(/adaptivebg.png)", backgroundSize: "cover", backgroundRepeat: "no-repeat" }}
      className="min-h-screen w-full px-4"
    >
      <div className="flex items-center justify-between pt-6 pb-4 px-5">
        <img src="/logoIcon.svg" alt="Artikate Logo" className="w-44" />
        {/* <button
          onClick={() => dispatch(logout())}
          style={{ fontFamily: "Sora" }}
          className="px-6 py-1 h-fit text-white text-center text-lg font-normal rounded-xl box-shadow bg-gradient-to-r from-[#C889BD] to-[#656FFF] hover:scale-105 transition transform duration-200"
        >
          Logout
        </button> */}
      </div>

      {/* Screen 1 - Intro */}
      {step === "intro" && (
        <div className="w-full container mx-auto px-10 py-12 flex flex-col items-center text-center space-y-8">
          <span
            className="text-2xl font-semibold text-black"
            style={{
              fontFamily: "Solitreo, cursive",
              background: "linear-gradient(to right, #C04096 0%, #9358F3 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
          >
            Hi {userName},
          </span>

          <h2 className="text-3xl md:text-6xl font-light text-center md:leading-20 leading-14 text-[#121212]">
            <span className="decoration-2 underline-offset-4">
              Get ready to <strong className="font-bold text-transparent bg-clip-text bg-gradient-to-r from-[#161616] to-[#666666]">explore </strong>.
            </span>
            <br />
            <span>
              How <strong className="font-bold text-transparent bg-clip-text bg-gradient-to-r from-[#161616] to-[#666666]">your mind</strong> truly works.
            </span>
          </h2>

          <p className="text-lg leading-relaxed font-thin mt-2">
                       Discover how your mind works with our intelligent evaluation engine.
            This adaptive test is designed to understand your unique cognitive
            style — analyzing your reasoning, memory, pattern recognition,
            learning speed, and problem-solving approach. In just a few engaging
            steps, you’ll unlock a personalized cognitive profile that reveals
            your learning strengths and areas to improve. No pressure, no grades
            just insights that help you grow smarter, faster, and on your terms.
            When you're ready, your journey into self-discovery begins here.
          </p>

          <button
            onClick={handleStartTest}
            style={{ fontFamily: "Sora" }}
            className="px-6 py-3 mt-4 w-72 text-white text-center text-xl font-normal rounded-xl box-shadow bg-gradient-to-r from-[#C889BD] to-[#656FFF] hover:scale-105 transition transform duration-200"
          >
            {loading ? <div className="loader text-center mx-auto"></div> : "Let the Challenge Begin"}
          </button>
        </div>
      )}

      {/* Screen 2 - Questions */}
      {step === "question" && (
        <TestQuestions onSubmit={handleTestComplete} questions={questions} />
      )}

      {/* Screen 3.1 - Loading */}
      {step === "loading" && <TestLoading />}

      {/* Screen 3.2 - Result */}
      {step === "result" && <TestResult />}
    </div>
  );
};

export default CognitiveScreenTest;
