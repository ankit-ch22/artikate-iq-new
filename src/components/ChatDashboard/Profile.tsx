/* eslint-disable @typescript-eslint/no-explicit-any */
import { logout } from "@/redux/authSlice";
import { Camera, LogOut, Mail, Trash2 } from "lucide-react";
import React, { useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import BrainMap from "../CognitiveTest/BrainMap";

export default function Profile({ onClose }: { onClose?: () => void }) {
  const dispatch = useDispatch();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [avatarUrl, setAvatarUrl] = useState<string | null>();
  const topics = useSelector((state: any) => state.chat.topics);

  const user = useSelector((state: any) => state.auth.user);
  const [firstName, setFirstName] = useState(user.name.split(" ")[0]);
  const [lastName, setLastName] = useState(user.name.split(" ")[1]);
  const [email, setEmail] = useState<string>(user.email);

  const DOT_COLORS = [
    "bg-blue-500",
    "bg-emerald-500",
    "bg-violet-500",
    "bg-rose-500",
    "bg-amber-500",
    "bg-cyan-500",
    "bg-fuchsia-500",
    "bg-lime-500",
    "bg-indigo-500",
    "bg-orange-500",
  ];
  function getRandomDotColor() {
    const i = Math.floor(Math.random() * DOT_COLORS.length);
    return DOT_COLORS[i];
  }
  const dot = getRandomDotColor();
  function handleUploadClick() {
    fileInputRef.current?.click();
  }

  function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    setAvatarUrl(url);
  }

  function removeAvatar() {
    setAvatarUrl(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function updateEmail(value: string) {
    setEmail(value);
  }

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    onClose?.();
  }
  const handleLogout = () => {
    dispatch(logout());

  };

  return (
    <div className="h-screen overflow-y-scroll bg-gray-50 w-full">
      <header className="border-b px-6 flex justify-between items-center bg-white">
        <div className="  py-6">
          <h1 className="text-2xl font-semibold tracking-tight">Profile</h1>
          <p className="mt-1 text-sm text-gray-500">
            Key Information about your profile
          </p>
        </div>
           <button
            onClick={handleLogout}
            className="rounded-xl flex items-center gap-2 text-white bg-gradient-to-r text-sm from-[#C889BD] to-[#656FFF] px-4 py-2 font-medium transition"
          >
            <LogOut size={16} />
            <span>Logout</span>
          </button>
      </header>

      <main className="mx-auto px-6 py-8">
        <form onSubmit={onSubmit} className="space-y-10">
          {/* Profile picture */}
          <section className="rounded-2xl border bg-white p-6 shadow-sm">
            <h2 className="sr-only">Profile picture</h2>
            <div className="flex flex-col gap-6 sm:flex-row sm:items-center">
              <div className="flex items-center gap-4">
                <div className="h-20 w-20 overflow-hidden rounded-full border bg-gray-100">
                  {avatarUrl ? (
                    <img
                      src={avatarUrl}
                      alt="Profile"
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center text-gray-400">
                      <Camera className="h-7 w-7" />
                    </div>
                  )}
                </div>
                <div>
                  <p className="text-sm font-medium">Profile picture</p>
                  <p className="text-xs text-gray-500">PNG, JPEG under 15MB</p>
                </div>
              </div>
              <div className="flex gap-3 sm:ml-auto">
                <button
                  type="button"
                  onClick={handleUploadClick}
                  className="inline-flex items-center gap-2 rounded-xl border bg-white px-4 py-2 text-sm font-medium shadow-sm transition hover:bg-gray-50"
                >
                  <Camera className="h-4 w-4" /> Upload new picture
                </button>
                <button
                  type="button"
                  onClick={removeAvatar}
                  className="inline-flex items-center gap-2 rounded-xl bg-gray-100 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-200"
                >
                  <Trash2 className="h-4 w-4" /> Delete
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={onFileChange}
                />
              </div>
            </div>
          </section>

          {/* Full name */}
          <section className="rounded-2xl border bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-base font-semibold">Full name</h3>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="flex flex-col gap-2">
                <label htmlFor="first" className="text-sm text-gray-700">
                  First name
                </label>
                <input
                  id="first"
                  type="text"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className="h-11 rounded-xl border border-gray-300 bg-white px-3 text-sm outline-none ring-0 placeholder:text-gray-400 focus:border-gray-400"
                  placeholder="First name"
                />
              </div>
              <div className="flex flex-col gap-2">
                <label htmlFor="last" className="text-sm text-gray-700">
                  Last name
                </label>
                <input
                  id="last"
                  type="text"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className="h-11 rounded-xl border border-gray-300 bg-white px-3 text-sm outline-none ring-0 placeholder:text-gray-400 focus:border-gray-400"
                  placeholder="Last name"
                />
              </div>
            </div>
          </section>

          {/* Contact email */}
          <section className="rounded-2xl border bg-white p-6 shadow-sm">
            <h3 className="text-base font-semibold">Contact email</h3>
            <p className="mt-1 text-sm text-gray-500">
              Manage your accounts email address for the invoices.
            </p>
            <div className="mt-5 space-y-4">
              <div className="flex items-center gap-3">
                <div className="relative w-full">
                  <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => updateEmail(e.target.value)}
                    placeholder="name@company.com"
                    className="h-11 w-full rounded-xl border border-gray-300 bg-white pl-10 pr-3 text-sm outline-none focus:border-gray-400"
                  />
                </div>
              </div>
              <button
                type="button"
                className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium hover:bg-gray-50"
              >
                Change Email
              </button>
            </div>
          </section>

          <section className="rounded-2xl border bg-white p-6 shadow-sm">
            <h3 className="mb-4 text-base font-semibold">Your Topics</h3>
            <p className="-mt-2 mb-5 text-sm text-gray-500">
              Details about the topics you learned
            </p>
          {(topics?.length ?? 0) > 0 ? (
  <div className="grid gap-4 sm:grid-cols-2">
    {topics.map((t: any) => (
      <div
        key={t.id ?? t.topicName}
        className="group flex items-center justify-between rounded-2xl border border-gray-200 bg-gray-50 px-4 py-2 shadow-sm transition hover:shadow-md"
      >
        <div className="flex items-center gap-3">
          {/* Color dot */}
          <span
            className={`h-2.5 w-2.5 rounded-full ${dot ?? ''}`}
            aria-hidden="true"
          />
          <span className="text-sm capitalize font-medium text-gray-900">
            {t.topicName}
          </span>
        </div>
        <button
          type="button"
          className="invisible rounded-xl px-3 py-1.5 text-gray-500 ring-1 ring-gray-200 transition group-hover:visible hover:bg-gray-50"
          aria-label={`Open actions for ${t.topicName}`}
          onClick={() => {/* TODO: actions menu */}}
        >
          ⋮
        </button>
      </div>
    ))}
  </div>
) : (
  <div>
    You have not created any topics yet! Click on the new topic button on the sidebar to get started.
  </div>
)}

          </section>

            <section className="rounded-2xl border pb-6 bg-white shadow-sm">
                <div className="pt-6 px-6">

            <h3 className="mb-4 text-base font-semibold">Your Brain Map</h3>
            <p className="-mt-2 mb-5 text-sm text-gray-500">
              Detailed view of your brain map
            </p>
                </div>
<BrainMap view="profile"/>

          </section>

          {/* Actions */}
          <div className="flex items-center justify-end gap-3">
            <button
              type="button"
              onClick={() => onClose?.()}
              className="rounded-xl border px-5 py-2.5 text-sm font-medium hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-xl bg-black px-5 py-2.5 text-sm font-medium text-white shadow-sm hover:opacity-90"
            >
              Save changes
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
