
export function MessageBubble({ role, text,  }: { role: "user" | "system"; text: string; time?: string }) {
  const isUser = role === "user";
  return (
    <div className={`w-full flex ${isUser ? "justify-end" : "justify-start"} mb-3`}>
      <div
        className={`max-w-[80%] rounded-xl px-4 py-2 shadow-sm border ${
          isUser
            ? "bg-gradient-to-br  from-[#CED6FF] to-[#FFFEFE] text-black  rounded-br-none"
            : "bg-white text-gray-900 border-gray-200 rounded-bl-none"
        }`}
        aria-label={`${role} message`}
      >
        <p className="whitespace-pre-wrap leading-relaxed">{text}</p>
       
      </div>
    </div>
  );
}