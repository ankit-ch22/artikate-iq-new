/* eslint-disable @typescript-eslint/no-explicit-any */
import {
  Menu,
  MessageCirclePlus,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { setActiveTopic } from "../../redux/chatSlice";
import KnowledgeBasePopup from "./KnowledgeBasePopup";
import UserProfileDropdown from "./UserProfileDropdown";

// const NAV = [
//   { label: "Dashboard", icon: Home },
//   { label: "Analytics", icon: BarChart3 },
//   { label: "Library", icon: BookOpen },
//   { label: "Settings", icon: Settings },
//   { label: "Support", icon: LifeBuoy },
// ];

export default function TopicSidebar({
  defaultOpen = true,
  setIsProfileOpened
}: {
  defaultOpen?: boolean;
  setIsProfileOpened: any;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const [addTopicOpen, setAddTopicOpen] = useState(false);
  const [profileDropdownOpen, setProfileDropdownOpen] = useState(false);
  const dispatch = useDispatch();

  const user = useSelector((state: any) => state.auth.user);
  const { topics, currentTopicId } = useSelector((s: any) => s.chat);

  // Sort topics by creation date (newest first)
  const sortedTopics = useMemo(() => {
    if (!topics || !Array.isArray(topics)) return [];
    return [...topics].sort((a, b) => new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime());
  }, [topics]);

  // Debug logging
  console.log("TopicSidebar - topics:", topics);
  console.log("TopicSidebar - currentTopicId:", currentTopicId);
  console.log("TopicSidebar - sortedTopics:", sortedTopics);

  const onSelectTopic = (sessionId: string) => {
    dispatch(setActiveTopic(sessionId));
    setIsProfileOpened(false);
  };

  const onNewTopicClick = () => {
    setAddTopicOpen(true);
  };

  return (
    <>
      {/* Keep the popup mounted at all times and control it from here */}
      <KnowledgeBasePopup
        open={addTopicOpen}
        setOpen={setAddTopicOpen}
        onCreated={() => setAddTopicOpen(false)}
      />

      {/* Mobile overlay (like ChatGPT) */}
      <div
        onClick={() => setOpen(false)}
        className={`fixed inset-0 z-30 bg-black/40 backdrop-blur-sm sm:hidden transition-opacity ${
          open ? "opacity-100 pointer-events-auto" : "opacity-0 pointer-events-none"
        }`}
      />

      <aside
        className={`fixed sm:static z-50 h-screen py-5 px-4 text-white flex flex-col bg-gradient-to-br from-[#CED6FF] to-[#FFFEFE] shadow-inner shadow-white/5 transition-[width,transform] duration-200 ${
          open ? "w-72 translate-x-0" : "w-20 -translate-x-full sm:translate-x-0"
        }`}
      >
        <div className="flex items-center gap-2 select-none mb-1">
          <img
            onClick={() => setOpen(true)}
            className="w-10 cursor-pointer"
            src="/logo.png"
            alt="Artikate"
          />
          <span
            className={`font-semibold text-black tracking-wide text-lg transition-opacity ${
              open ? "opacity-100" : "opacity-0 sm:opacity-0"
            }`}
          >
            Artikate
          </span>

          <button
            onClick={() => setOpen((o) => !o)}
            className="ml-auto inline-flex items-center justify-center rounded-lg text-[#AC4BBF] hover:bg-white/10 ring-1 ring-white/0 hover:ring-white/10 transition"
            aria-label={open ? "Collapse sidebar" : "Expand sidebar"}
            title={open ? "Collapse" : "Expand"}
          >
            {open ? (
              <PanelLeftClose size={20} />
            ) : (
              <PanelLeftOpen className="hidden" size={0} />
            )}
          </button>
        </div>

        {/* CTA */}
        <button
          type="button"
          onClick={onNewTopicClick}
          className={`mt-10 inline-flex items-center gap-2 rounded-xl text-black transition active:translate-y-px hover:bg-white/10 ${
            open ? "" : "justify-center px-2"
          }`}
        >
          <MessageCirclePlus />
          <span className={`${open ? "" : "hidden"}`}>New Topic</span>
        </button>

        {/* Nav */}
        <nav className="mt-8 grid gap-1 overflow-y-auto">
          {/* <p className="font-light text-black text-sm ml-1">Navigation</p>
          {NAV.map(({ label }) => {
            const isActive = active === label;
            return (
              <button
                key={label}
                onClick={() => setActive(label)}
                title={open ? undefined : label}
                aria-current={isActive ? "page" : undefined}
                className={`group flex items-center gap-3 text-left px-2 py-2 rounded-lg transition focus:outline-none focus-visible:ring-2 focus-visible:ring-pink-400/70 ${
                  isActive
                    ? "bg-gradient-to-r from-pink-500/20 to-transparent text-[#AC4BBF]"
                    : "text-black hover:bg-white/10"
                }`}
              >
                <span className={`${open ? "inline" : "hidden"} truncate`}>{label}</span>
              </button>
            );
          })} */}

          {/* Topics */}
          <div className="mt-6">
            <p className="font-light text-black text-sm ml-1">Topics</p>

            {sortedTopics.length === 0 && (
              <div className={`mt-2 text-xs text-black/60 ${open ? "ml-1" : "text-center"}`}>
                No topics yet
              </div>
            )}

            <ul className="mt-2 space-y-1 pr-1">
              {sortedTopics.map((t: any) => {
                const isActiveTopic = t.sessionId === currentTopicId;
                return (
                  <li key={t.sessionId}>
                    <button
                      onClick={() => onSelectTopic(t.sessionId)}
                      className={`w-full flex items-center gap-3 px-2 py-2 rounded-lg text-left transition group ${
                        isActiveTopic
                          ? "bg-gradient-to-r from-pink-500/20 to-transparent text-[#AC4BBF]"
                          : "text-black hover:bg-white/10"
                      } ${open ? "" : "justify-center"}`}
                      title={open ? undefined : t.topicName}
                    >
                      {/* bullet/avatar-like circle */}
                      <span
                        aria-hidden
                        className={`shrink-0 w-2.5 h-2.5 rounded-full ${
                          isActiveTopic ? "bg-[#AC4BBF]" : "bg-black/40"
                        }`}
                      />
                      <span className={`${open ? "truncate" : "hidden"} text-sm`}>
                        {t.topicName || "Untitled topic"}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        </nav>

        <div className="mt-auto" />

        {/* Profile */}
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              
              setIsProfileOpened(true);
            }}
            className={`flex items-center gap-3 rounded-xl py-2 hover:bg-white/10 transition ${
              open ? "" : "justify-center"
            }`}
          >
            <span
              aria-hidden
              className="w-7 h-7 bg-gradient-to-r from-[#C889BD] to-[#656FFF] uppercase font-bold rounded-full ring-2 ring-white shadow-xl flex items-center justify-center text-xs text-white"
            >
              {(user?.name?.[0] || "").toUpperCase()}
            </span>
            <span className={`${open ? "" : "hidden"} capitalize text-black`}>
              {user?.name || "User"}
            </span>
          </button>
          
          <UserProfileDropdown 
            open={profileDropdownOpen} 
            onClose={() => setProfileDropdownOpen(false)}
          />
        </div>
      </aside>

      {/* Floating open button when sidebar is collapsed (desktop) or closed (mobile) */}
      <button
        onClick={() => setOpen(true)}
        className={`fixed left-2 top-2 z-30 sm:left-3 sm:top-3 inline-flex items-center justify-center rounded-lg p-2 bg-neutral-900/80 text-white ring-1 ring-white/10 hover:bg-neutral-800/90 transition ${
          open ? "hidden sm:hidden" : ""
        }`}
        aria-label="Open sidebar"
        title="Open"
      >
        <Menu size={18} />
      </button>
    </>
  );
}
