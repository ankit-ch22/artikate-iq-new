/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";
import { submitTest } from "@/redux/cognitiveTestSlice";
import { motion } from "framer-motion";
import React, { useEffect, useRef, useState } from "react";
import { useDispatch } from "react-redux";
import QuestionRenderer from "./QuestionRenderer.tsx";
import { TimerBar } from "./TimerBar";

type Question = { type: string; id: number | string };
type AnswerEntry = {
  questionId: number | string;
  userAnswer: any; 
  timeTakenInSeconds: number;
};

type Props = { questions: Question[]; onSubmit: () => void };

const TestQuestions: React.FC<Props> = ({ questions, onSubmit }) => {
  const dispatch = useDispatch();
  // progression & selection
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [selectedOption, setSelectedOption] = useState<any>(null);

  // collected answers
  const [answers, setAnswers] = useState<AnswerEntry[]>([]);

  const current = questions[currentQuestion] ?? {};

  // timer — use question's max_time_allowed if set, otherwise 30s
  const total = Math.max(1, (current as any).max_time_allowed || 30);
  const [timeLeft, setTimeLeft] = useState(total);
  const [fractionLeft, setFractionLeft] = useState(1);
  const deadlineRef = useRef<number>(0);
  const questionStartRef = useRef<number>(Date.now());
  const rafRef = useRef<number | null>(null);

  const cancelTick = () => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
  };
  const tick = () => {
    const remainingMs = Math.max(0, deadlineRef.current - Date.now());
    const frac = remainingMs / (total * 1000);
    setFractionLeft(frac);
    setTimeLeft(Math.ceil(remainingMs / 1000));
    if (remainingMs <= 0) return;
    rafRef.current = requestAnimationFrame(tick);
  };
  const startTimer = (seconds: number) => {
    cancelTick();
    deadlineRef.current = Date.now() + seconds * 1000;
    questionStartRef.current = Date.now();
    setTimeLeft(seconds);
    setFractionLeft(1);
    rafRef.current = requestAnimationFrame(tick);
  };

  // (re)start per question
  useEffect(() => {
    startTimer(total);
    setSelectedOption(null);
    return cancelTick;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentQuestion]);

  // auto-advance
  useEffect(() => {
    if (fractionLeft <= 0) handleNext(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fractionLeft]);

  // time spent on current question, capped to `total`
  const secondsSpentOnCurrent = () => {
    const ms = Math.max(0, Date.now() - questionStartRef.current);
    return Math.min(total, Math.round(ms / 1000));
  };

  // ---- Normalization Logic (core requirement) ----
  const normalizeUserAnswer = (forced: boolean, selected: any) => {
    // default for skip/timeout
    let normalized: any = null;

    // if not forced OR we actually have a selection, try to store value
    if (!forced || selected) {
      if (typeof selected === "string" && selected.trim() !== "") {
        // text input
        normalized = selected;
      } else if (selected && typeof selected === "object") {
        // option input
        normalized = { id: selected.id?.toString() ?? null };
      }
    }
    return normalized;
  };

  // Build the entry synchronously (no state write here)
  const buildAnswerEntry = (forced: boolean): AnswerEntry | null => {
    const q = questions[currentQuestion];
    if (!q) return null;

    return {
      questionId: q.id,  // Use 'id' field from backend
      userAnswer: normalizeUserAnswer(forced, selectedOption),
      timeTakenInSeconds: secondsSpentOnCurrent(),
    };
  };

  // Avoid double-advance from rapid clicks / timer
  const advancingRef = useRef(false);
  useEffect(() => {
    advancingRef.current = false;
  }, [currentQuestion]);

  const handleNext = (forced = false) => {
    if (advancingRef.current) return;
    advancingRef.current = true;

    cancelTick();

    const entry = buildAnswerEntry(forced);
    if (!entry) return;

    const nextAnswers = [...answers, entry];
    setAnswers(nextAnswers);

    if (currentQuestion + 1 < questions.length) {
      setCurrentQuestion((p) => p + 1);
      // advancingRef resets on question change
    } else {
      submitAll(nextAnswers);
    }
  };

  const submitAll = (answers: AnswerEntry[]) => {
    onSubmit();
    console.log(answers)
    dispatch(submitTest({answers})); 
  };

  // button disable: also block empty text ""
  const nextDisabled =
    selectedOption == null ||
    (typeof selectedOption === "string" && selectedOption.trim() === "");

  return (
    <div className="w-full">
      <motion.div
        className="absolute inset-0 z-0"
        animate={{ rotate: 360 }}
        transition={{ repeat: Infinity, duration: 60, ease: "linear" }}
      >
        <div
          className="absolute left-[-3rem] top-0 w-[120%] h-full bg-no-repeat bg-contain"
          style={{ backgroundImage: "url('/graphics.png')" }}
        />
      </motion.div>

      <p style={{ fontFamily: "Solitreo, cursive" }} className="text-center text-xl font-medium mb-2">
        Time left:{" "}
        <span
          style={{
            background:
              "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
          }}
        >
          {timeLeft} secs
        </span>
      </p>

      <div className="max-w-6xl w-full relative z-10 bg-white shadow-xl rounded-2xl mx-auto space-y-6 overflow-hidden">
        <TimerBar total={total} fraction={fractionLeft} />

        <div className="py-8 px-16 space-y-6">
          <div className="flex justify-between italic">
            <div>
              Question:{" "}
              <span
                style={{
                  background:
                    "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
                  WebkitBackgroundClip: "text",
                  WebkitTextFillColor: "transparent",
                }}
                className="font-semibold"
              >
                {currentQuestion + 1}
              </span>{" "}
              / {questions.length}
            </div>
          </div>

          <QuestionRenderer
            data={current}
            selected={typeof selectedOption === "string" ? selectedOption : selectedOption?.id ?? null}
            onSelect={(val: any) => {
              // For MCQ we get id; for text we get string.
              // Store string as-is, or wrap MCQ id into an object for normalization.
              if (current.type === "text") {
                setSelectedOption(val);
              } else {
                // If renderer sends an id (string), keep it simple here; we’ll normalize later.
                setSelectedOption({ id: val });
              }
            }}
          />

          <div className="flex justify-between items-center">
            <button
              type="button"
              onClick={() => handleNext(true)}
              style={{ fontFamily: "Sora" }}
              className="px-5 py-3 mt-4 rounded-xl border hover:scale-105 transition"
            >
              Skip
            </button>
            <button
              onClick={() => handleNext(false)}
              disabled={nextDisabled}
              style={{ fontFamily: "Sora" }}
              className="px-8 py-3 mt-4 text-white text-center text-xl font-normal rounded-xl box-shadow bg-gradient-to-r from-[#C889BD] to-[#656FFF] hover:scale-105 transition transform duration-200 disabled:opacity-50"
            >
              {currentQuestion + 1 === questions.length ? "Submit" : "Next →"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TestQuestions;
