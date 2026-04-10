/* eslint-disable @typescript-eslint/no-explicit-any */

import { Award, Brain, ChevronDown, Clock } from "lucide-react";
import { useMemo, useState } from "react";
import { useSelector } from "react-redux";
import FuturisticRadar from "./PieChart"; // ✅ make sure this matches your file

/**
 * Neuro Performance – Premium Futuristic Card
 */
export default function BrainMap({view = ""}:any) {
  // brainMapData can be two shapes:
  //   (A) test-result:  { results: { ml: { persona_tags, summary }, dimensionScores, totalCorrect, ... } }
  //   (B) DB-stored:    { dimensions: { key: { score, ... } }, ocs, tier }
  const brainMapData = useSelector((state: any) => state?.cognitiveTest?.brainMapData);
  const data = brainMapData?.results ?? brainMapData ?? {};
  const isDBShape = !data?.ml && !!data?.dimensions;

  const ml = data?.ml ?? {};
  const totalTimeTaken = data?.totalTimeTaken ?? 0;

  // Build chart data — works for both shapes
  const pieData = useMemo(() => {
    if (!isDBShape) {
      const personaTags = ml?.persona_tags ?? {};
      return Object.entries(personaTags).map(([key, v]: any) => ({
        key,
        name: key.replace(/_/g, " "),
        tag: v?.tag ?? "",
        value: Number(v?.value ?? v?.marks_obtained) || 0,
      }));
    }
    // DB shape: dimensions.{key}.score is already 0-100
    const dims = data?.dimensions ?? {};
    return Object.entries(dims).map(([key, v]: any) => ({
      key,
      name: key.replace(/_/g, " "),
      tag: "",
      value: Number((v as any)?.score) || 0,
    }));
  }, [data, isDBShape, ml]);

  // Strongest / weakest from pieData (works both shapes)
  const { strongest, weakest } = useMemo(() => {
    if (!pieData.length) return { strongest: null, weakest: null };
    const s = pieData.reduce((a: any, b: any) => (b.value > a.value ? b : a));
    const w = pieData.reduce((a: any, b: any) => (b.value < a.value ? b : a));
    return { strongest: { name: s.name, value: s.value }, weakest: { name: w.name, value: w.value } };
  }, [pieData]);

  const [open, setOpen] = useState(false);

  // Don't render if no brain map data is available
  if (!data || (!data.ml && !data.dimensions)) {
    return (
      <div className="w-full mx-auto px-6">
        <div className="text-center text-gray-500 py-8">
          <p>No cognitive test results available.</p>
          <p className="text-sm">Please complete a cognitive test first.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full mx-auto px-6">
      <div className={`overflow-hidden ${view !== "profile" && "gradient-border backdrop-blur" } `}>
        {
          view == "profile" ? "" :    <div className={`flex items-center gap-3  px-6 py-5`}>
          <div className="p-2.5 rounded-2xl bg-pink-300/10 border border-pink-300/20 shadow-[0_0_20px_rgba(192,64,150,0.35)]">
            <Brain className="w-6 h-6 text-[rgb(192,64,150)]" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl sm:text-2xl font-semibold tracking-wide">Brain map</h2>
          </div>
          <div className="flex gap-4 text-[rgba(192,64,150,0.8)] text-sm">
            <div className="flex items-center gap-1">
              <Award className="w-4 h-4" />
              Total Score:
              <b className="text-[rgb(192,64,150)] ml-1">{ml.total_score ?? "—"}</b>
            </div>
            <div className="flex items-center gap-1">
              <Clock className="w-4 h-4" />
              Time Taken:
              <b className="text-[rgb(192,64,150)] ml-1">{totalTimeTaken}s</b>
            </div>
          </div>
        </div>
        }
     

        <div className={`grid md:grid-cols-2 gap-6 ${view !== "profile" && "px-4 sm:px-6 py-6"} `}>
          <div className="relative rounded-3xl bg-white p-4 sm:p-6 shadow-[inset_0_0_30px_rgba(192,64,150,0.12)]">
            <div className="w-full">
              <FuturisticRadar size={380} inputMax={100} scores={pieData} />
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-3xl bg-white p-5">
              <h3 className="text-[rgb(192,64,150)] font-medium mb-3">Strength Profile</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <BadgeStat label="Strongest" value={strongest?.name} score={strongest?.value} tone="good" />
                <BadgeStat label="Weakest" value={weakest?.name} score={weakest?.value} tone="warn" />
              </div>
            </div>

            <div className="rounded-3xl bg-white p-5">
              <div className="flex items-center justify-between">
                <h3 className="text-black font-medium">Profile Summary</h3>
                <button
                  onClick={() => setOpen((v) => !v)}
                  className="flex items-center gap-1 text-black hover:text-[rgb(192,64,150)] transition"
                >
                  {open ? "Read less" : "Read more"}
                  <ChevronDown className={`w-4 h-4 transition-transform ${open ? "rotate-180" : ""}`} />
                </button>
              </div>
              <p className={`mt-3 text-[rgb(192,64,150)] leading-relaxed text-sm ${open ? "" : "line-clamp-4"}`}>
                {ml.summary}
              </p>
            </div>

            {!isDBShape ? (
              <div className="grid grid-cols-3 gap-3">
                <Fact title="Correct" value={`${data.totalCorrect ?? 0}`} sub={`of ${data.totalQuestions ?? 0}`} />
                <Fact title="Time (s)" value={`${totalTimeTaken}`} />
                <Fact title="ML Score" value={`${ml.total_score ?? "—"}`} />
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                <Fact title="OCS" value={`${data.ocs ?? "—"}`} />
                <Fact title="Tier" value={`${data.tier ?? "—"}`} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function BadgeStat({ label, value, score, tone = "good" }: any) {
  const toneClass = tone === "good" ? "from-[#e9bafe] to-[#7e69fb]" : "from-[#ffbd68] to-[#fb617d]";
  return (
    <div className={`rounded-2xl bg-gradient-to-br ${toneClass} border px-4 py-3`}>
      <div className="text-xs mb-2 uppercase tracking-wider text-white">{label}</div>
      <div>
        <span className="text-white font-semibold truncate flex-1">{value || "—"}</span>
        <span className="text-white text-sm ml-2">{typeof score === "number" ? `${score}%` : ""}</span>
      </div>
    </div>
  );
}

function Fact({ title, value, sub }: any) {
  return (
    <div className="rounded-2xl bg-white gradient-border backdrop-blur px-4 py-3 text-center">
      <div className="text-xs uppercase tracking-wider">{title}</div>
      <div
        style={{
          background:
            "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
          WebkitBackgroundClip: "text",
          WebkitTextFillColor: "transparent",
        }}
        className="text-xl mt-1 font-semibold"
      >
        {value}
      </div>
      {sub && <div className="text-xs">{sub}</div>}
    </div>
  );
}
