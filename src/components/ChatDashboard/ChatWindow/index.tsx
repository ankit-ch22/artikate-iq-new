/* eslint-disable @typescript-eslint/no-explicit-any */
import { sendMessageRequest, addMessage } from "@/redux/chatSlice";
import { Brain, Send } from "lucide-react";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import BrainMapRenderer from "../BrainMapRenderer";
import { MessageBubble } from "./MessageBubble";

// --- Main Chat Window with sliding Brain Map ---
export default function ChatWindow({
  userAvatarUrl = "https://t4.ftcdn.net/jpg/11/66/06/77/360_F_1166067709_2SooAuPWXp20XkGev7oOT7nuK1VThCsN.jpg",
  onViewBrainMap,
}: {
  userAvatarUrl?: string;
  onViewBrainMap?: () => void;
}) {
  const userName = useSelector((state: any) => state.auth.user.name);

  // 🔁 Use multi-session state with messages
  const { currentTopicId, topics, messages, isThinking } = useSelector((state: any) => state.chat);
  const currentTopic =
    (topics || []).find((t: any) => t.sessionId === currentTopicId) || null;

  // Get messages for the current topic - always use topicId for consistency
  const activeMessages = (messages || []).filter((m: any) => m.topicId === currentTopicId);
  
  // Debug logging
  console.log("ChatWindow - currentTopicId:", currentTopicId);
  console.log("ChatWindow - topics:", topics);
  console.log("ChatWindow - currentTopic:", currentTopic);
  console.log("ChatWindow - messages:", messages);
  console.log("ChatWindow - activeMessages:", activeMessages);

  const dispatch = useDispatch();

  const [input, setInput] = useState("");
  const [isBrainOpen, setIsBrainOpen] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({
      top: scrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [currentTopicId, isBrainOpen, activeMessages.length, isThinking]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || !currentTopicId) return;

    // Add user message immediately (optimistic update)
    const userMessage = {
      id: `user-${Date.now()}`,
      role: "user" as const,
      content: text,
      timestamp: new Date().toISOString(),
      topicId: currentTopicId,
    };
    dispatch(addMessage(userMessage));
    setInput("");

    // Determine chat session id for API (fallback to topicId for legacy/creation flow)
    const chatSessionId = currentTopic?.chatSessionId || currentTopicId;

    // Send to API for the active session
    dispatch(
      sendMessageRequest({ sessionId: chatSessionId, message: text })
    );
  };

  const handleKeyDown: React.KeyboardEventHandler<HTMLInputElement> = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleViewBrainMap = () => {
    setIsBrainOpen((v) => !v);
    onViewBrainMap?.();
  };

  const greeting = useMemo(() => `Hey ${userName}!`, [userName]);

  return (
    <div className="w-full pb-6 mx-auto flex">
      {/* CHAT PANE */}
      <div
        className={`flex-1 transition-all duration-300 ease-in-out ${
          isBrainOpen ? "md:pr-[30rem]" : "pr-0"
        }`}
      >
        <div className="w-full mx-auto h-[98vh] flex flex-col overflow-hidden">
          {/* 1) Header (unchanged) */}
          <header className="flex items-center justify-between gap-3 px-5 py-5 shadow">
            <div className="flex items-center gap-3 min-w-0">
              <img
                src={userAvatarUrl}
                alt={`${userName} avatar`}
                className="h-14 w-14 rounded-full object-cover border border-purple-300 shadow"
              />
              <div className="truncate">
                <h1 className="text-lg text-gray-900 leading-tight truncate">
                  {greeting}
                </h1>
                <p className="mt-1 text-gray-500 leading-tight">
                  {currentTopic?.topicName
                    ? `Ready to explore ${currentTopic.topicName} today?`
                    : "Ready to explore?"}
                </p>
              </div>
            </div>

            <button
              onClick={handleViewBrainMap}
              className="inline-flex items-center gap-2 rounded-2xl text-white bg-gradient-to-r from-[#C889BD] to-[#656FFF] px-4 py-2 font-medium transition"
              aria-label="View brain map"
              type="button"
            >
              <Brain className="h-4 w-4" />
              {isBrainOpen ? "Hide Brain Map" : "View Brain Map"}
            </button>
          </header>

          {/* 2) Messages area (structure/styling unchanged) */}
          <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4">
            {activeMessages.map((m: any) => (
              <MessageBubble
                key={m.id}
                role={m.role}
                text={m.content}
                time={m.timestamp}
              />
            ))}
            {isThinking && (
              <div className="w-full flex justify-start mb-3">
                <div className="max-w-[80%] rounded-xl px-4 py-2 shadow-sm border bg-white text-gray-900 border-gray-200 rounded-bl-none">
                  <div className="flex items-center gap-2">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                      <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                    </div>
                    <span className="text-sm text-gray-500">AI is thinking...</span>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* 3) Input bar (unchanged, but disables send if no session) */}
          <div className="bg-white px-12 py-3">
            <div className="flex items-center gap-2 gradient-border py-2 backdrop-blur">
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Type your message..."
                className="flex-1 h-11 rounded-xl focus:ring-0 focus:outline-0 placeholder:text-base px-4"
                aria-label="Message input"
                disabled={!currentTopicId}
              />
              <button
                onClick={handleSend}
                className="h-11 px-4 inline-flex items-center justify-center gap-2 rounded-xl text-purple-600 text-lg font-medium disabled:opacity-50 disabled:cursor-not-allowed"
                aria-label="Send message"
                disabled={!input.trim() || !currentTopicId}
              >
                <Send className="h-6 w-6" />
              </button>
            </div>
          </div>
        </div>
      </div>

      <div
        className={`fixed overflow-y-scroll right-0 top-0 h-full  border-l shadow-2xl w-full md:w-[33%] transform transition-transform duration-300 ease-in-out ${
          isBrainOpen ? "translate-x-0" : "translate-x-full"
        }`}
      >
        <BrainMapRenderer setIsBrainOpen={setIsBrainOpen}/>
      </div>
    </div>
  );
}
