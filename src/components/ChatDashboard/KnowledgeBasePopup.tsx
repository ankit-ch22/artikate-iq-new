/* eslint-disable @typescript-eslint/no-explicit-any */
import { createNewTopicRequest, createChatSessionRequest } from "@/redux/chatSlice";
import { AnimatePresence, motion } from "framer-motion";
import React, { useEffect, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

export default function TopicPopup({ open, setOpen }: any) {
  const [topic, setTopic] = useState("");
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [hasBrainMapData, setHasBrainMapData] = useState(false);
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const firstFieldRef = useRef<HTMLInputElement | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const dispatch = useDispatch();
  const { createTopicState, createTopicError, createChatSessionState, createChatSessionError, topics } = useSelector(
    (s: any) => (s as any).chat
  );

  const isPending = createTopicState === "pending" || createChatSessionState === "pending";
  const isFulfilled = createTopicState === "fulfilled" && createChatSessionState === "fulfilled";
  const hasError = createTopicError || createChatSessionError;

  // Close on success
  useEffect(() => {
    if (open && isFulfilled) {
      setOpen(false);
      setTopic("");
      setPdfFile(null);
    }
  }, [open, isFulfilled, setOpen]);

  // Close on ESC
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, setOpen]);

  // Focus first input when opening
  useEffect(() => {
    if (open) setTimeout(() => firstFieldRef.current?.focus(), 0);
  }, [open]);

  // Check for brain map data when component opens
  useEffect(() => {
    if (open) {
      const testResults = JSON.parse(localStorage.getItem("testResults") || "{}");
      // The brain map data is nested under results.ml based on the actual structure
      const brainMapData = testResults.results?.ml || testResults.ml || testResults.brainMap;
      console.log("Test results from localStorage:", testResults);
      console.log("Brain map data found:", brainMapData);
      setHasBrainMapData(!!brainMapData);
    }
  }, [open]);

  // Backdrop click to close
  const onBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) setOpen(false);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file && file.type === 'application/pdf') {
      setPdfFile(file);
    } else {
      alert('Please select a PDF file');
    }
  };

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const topicName = topic.trim();
    if (!topicName || !pdfFile) return;

    // 🚀 Dispatch create topic with PDF file
    dispatch(createNewTopicRequest({ topicName, pdfFile }));
  };

  // Handle chat session creation after topic creation
  useEffect(() => {
    console.log("KnowledgeBasePopup - createTopicState:", createTopicState);
    console.log("KnowledgeBasePopup - createChatSessionState:", createChatSessionState);
    console.log("KnowledgeBasePopup - topics:", topics);
    
    if (createTopicState === "fulfilled" && createChatSessionState === "idle") {
      const latestTopic = topics[0]; // Most recent topic
      console.log("KnowledgeBasePopup - latestTopic:", latestTopic);
      
      if (latestTopic) {
        // Get brain map data from cognitive test results stored in localStorage
        const testResults = JSON.parse(localStorage.getItem("testResults") || "{}");
        console.log("Test results from localStorage:", testResults);
        // The brain map data is nested under results.ml based on the actual structure
        const brainMapData = testResults.results?.ml || testResults.ml || testResults.brainMap;
        console.log("Brain map data found:", brainMapData);
        console.log("Brain map data exists:", !!brainMapData);
        
        if (brainMapData) {
          // Transform the brain map data to match the expected format
          const transformedBrainMap = {
            total_score: brainMapData.total_score || 0,
            total_attempted: brainMapData.totalQuestions || brainMapData.total_attempted || 0,
            total_incorrect: (brainMapData.totalQuestions || 0) - (brainMapData.totalCorrect || 0),
            strongest_dimension: brainMapData.strongest_dimension || "",
            weakest_dimension: brainMapData.weakest_dimension || "",
            persona_tags: brainMapData.persona_tags || {},
            summary: brainMapData.summary || ""
          };

          console.log("Using real brain map data:", transformedBrainMap);

          // Create chat session reusing the existing topic (_id from GET /api/topics)
          console.log("Creating chat session with:", {
            subName: latestTopic.topicName,
            testField: latestTopic.testField,
            pdfUrl: latestTopic.testField,
            brainMap: transformedBrainMap,
            topicId: latestTopic.sessionId, // sessionId maps to topic._id
          });
          
          dispatch(createChatSessionRequest({
            subName: latestTopic.topicName,
            testField: latestTopic.testField,
            pdfUrl: latestTopic.testField, // This is the S3 URL
            brainMap: transformedBrainMap,
            topicId: latestTopic.sessionId, // Pass Topic._id to backend
          }));
        } else {
          console.warn("No brain map data found in test results. Please complete a cognitive test first.");
          // You might want to show an error message to the user here
        }
      }
    }
  }, [createTopicState, createChatSessionState, topics, dispatch]);

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          className="fixed inset-0 z-50 grid place-items-center bg-black/30 backdrop-blur-[1px]"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onMouseDown={onBackdropClick}
          aria-hidden={false}
        >
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-labelledby="topic-dialog-title"
            ref={dialogRef}
            className="w-full max-w-lg mx-4"
            initial={{ y: 20, opacity: 0, scale: 0.98 }}
            animate={{ y: 0, opacity: 1, scale: 1 }}
            exit={{ y: 10, opacity: 0, scale: 0.98 }}
            transition={{ type: "spring", stiffness: 280, damping: 24 }}
          >
            <div className="rounded-2xl bg-white border border-neutral-200 shadow-xl">
              <div className="p-5 border-b border-neutral-100">
                <h2 id="topic-dialog-title" className="text-lg font-medium tracking-tight">
                  Create Topic
                </h2>
              </div>

              <form onSubmit={onSubmit} className="p-5 space-y-4">
                <div className="space-y-2">
                  <label htmlFor="topic" className="text-sm text-neutral-700">
                    Topic name
                  </label>
                  <input
                    id="topic"
                    ref={firstFieldRef}
                    type="text"
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    placeholder="e.g., Onboarding FAQs"
                    className="w-full mt-2 rounded-xl border border-neutral-200 bg-white px-3 py-2 outline-none focus:ring-4 focus:ring-neutral-200/60 focus:border-neutral-300"
                  />
                </div>

                <div className="space-y-2">
                  <label htmlFor="pdfFile" className="text-sm text-neutral-700">
                    Knowledge base (PDF)
                  </label>
                  <div className="mt-2">
                    <input
                      ref={fileInputRef}
                      id="pdfFile"
                      type="file"
                      accept=".pdf"
                      onChange={handleFileChange}
                      className="hidden"
                    />
                    <button
                      type="button"
                      onClick={() => fileInputRef.current?.click()}
                      className="w-full rounded-xl border border-neutral-200 bg-white px-3 py-2 text-left text-neutral-500 hover:bg-neutral-50 focus:ring-4 focus:ring-neutral-200/60 focus:border-neutral-300"
                    >
                      {pdfFile ? pdfFile.name : "Click to select PDF file"}
                    </button>
                    {pdfFile && (
                      <p className="mt-1 text-xs text-green-600">
                        ✓ PDF file selected: {pdfFile.name}
                      </p>
                    )}
                  </div>
                </div>

                {!hasBrainMapData && (
                  <div className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <p className="text-sm text-yellow-800">
                      ⚠️ No cognitive test results found. Please complete a cognitive test first to get personalized AI responses.
                    </p>
                  </div>
                )}

                {!!hasError && (
                  <p className="text-sm text-red-600">
                    {createTopicError || createChatSessionError}
                  </p>
                )}

                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setOpen(false)}
                    className="px-3 py-2 rounded-xl border border-neutral-200 bg-white hover:bg-neutral-50"
                    disabled={isPending}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-3 py-2 rounded-xl bg-gradient-to-r from-[#C889BD] to-[#656FFF] text-white focus:ring-4 focus:ring-neutral-200/60 disabled:opacity-60"
                    disabled={isPending || !topic.trim() || !pdfFile || !hasBrainMapData}
                  >
                    {isPending ? "Creating..." : hasBrainMapData ? "Save" : "Complete Test First"}
                  </button>
                </div>
              </form>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
