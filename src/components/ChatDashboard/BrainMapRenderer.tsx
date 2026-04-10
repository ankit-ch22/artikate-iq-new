/* eslint-disable @typescript-eslint/no-explicit-any */

import { ChevronDown, X } from "lucide-react";
import { useMemo, useState } from "react";
import { useSelector } from "react-redux";
import FuturisticRadar from "../CognitiveTest/PieChart";

/**
 * Neuro Performance – Premium Futuristic Card
 */

export default function BrainMapRenderer({ setIsBrainOpen }: any) {
  const brainMap = useSelector((state:any) => state.cognitiveTest.brainMapData)

  // brainMap can be either:
  //   (A) full test-result payload: { results: { ml: { persona_tags, summary }, dimensionScores, totalCorrect, ... } }
  //   (B) DB-stored brainMap: { dimensions: { logical_reasoning: {score, ...}, ... }, ocs, tier }
  const data = brainMap?.results || brainMap;
  const isDBShape = !data?.ml && !!data?.dimensions;

  // Build pieData from whichever shape is present
  const pieData = useMemo(() => {
    if (!isDBShape) {
      // Shape A: use persona_tags with value field (0-100 pct)
      const tags = data?.ml?.persona_tags || {};
      return Object.entries(tags).map(([key, v]: any) => ({
        key,
        name: key.replace(/_/g, " "),
        tag: v?.tag,
        value: Number(v?.value ?? v?.marks_obtained) || 0,
      }));
    }
    // Shape B: use dimensions.score directly (already 0-100)
    const dims = data?.dimensions || {};
    return Object.entries(dims).map(([key, v]: any) => ({
      key,
      name: key.replace(/_/g, " "),
      tag: "",
      value: Number(v?.score) || 0,
    }));
  }, [data, isDBShape]);

  const { strongest, weakest } = useMemo(() => {
    if (!pieData.length) return { strongest: null, weakest: null };
    const s = pieData.reduce((a: any, b: any) => (b.value > a.value ? b : a));
    const w = pieData.reduce((a: any, b: any) => (b.value < a.value ? b : a));
    return {
      strongest: { name: s.name, value: s.value },
      weakest: { name: w.name, value: w.value },
    };
  }, [pieData]);

  const [open, setOpen] = useState(false);

  // Don't render if no brain map data is available
  if (!data || (!data.ml && !data.dimensions)) {
    return (
      <div className="w-full mx-auto px-3 pb-4">
        <div className="text-center text-gray-500 py-8">
          <p>No cognitive test results available.</p>
          <p className="text-sm">Please complete a cognitive test first.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full mx-auto px-3 pb-4">
      <div className="">
        <div className="flex items-center gap-3  py-4">
          <div className="flex items-center w-full justify-between">
            <h2 className="text-black text-lg font-semibold tracking-wide">
              Brain Map
            </h2>
            <div className="rounded-full p-1 bg-gradient-to-r from-[#C889BD] to-[#656FFF]">
              <X
                className="text-white h-4 w-4"
                onClick={() => setIsBrainOpen(false)}
              />
            </div>
          </div>
        </div>

        <div className="grid md:grid-cols-1 gap-6">
          <div className="relative ">
            <div className="w-full">
              <FuturisticRadar inputMax={100} scores={pieData} />
            </div>
          </div>

          <div className="space-y-4">
            <div className="py-3">
              <h3 className="text-black font-medium mb-3">
                Strength Profile
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <BadgeStat
                  label="Strongest"
                  value={strongest?.name}
                  score={strongest?.value}
                  tone="good"
                />
                <BadgeStat
                  label="Weakest"
                  value={weakest?.name}
                  score={weakest?.value}
                  tone="warn"
                />
              </div>
            </div>

        

            {!isDBShape && (
              <div className="grid grid-cols-3 gap-3">
                <Fact
                  title="Correct"
                  value={`${data.totalCorrect ?? "—"}`}
                  sub={data.totalQuestions ? `of ${data.totalQuestions}` : undefined}
                />
                <Fact title="Time Taken (s)" value={`${data.totalTimeTaken ?? "—"}`} />
                <Fact title="Total Score" value={`${data.ml?.total_score ?? "—"}`} />
              </div>
            )}
            {isDBShape && (
              <div className="grid grid-cols-2 gap-3">
                <Fact title="OCS" value={`${data.ocs ?? "—"}`} />
                <Fact title="Tier" value={`${data.tier ?? "—"}`} />
              </div>
            )}
                <div className="bg-gradient-to-r  from-[#C889BD] to-[#656FFF] rounded-2xl p-5">
              <div className="flex items-center justify-between">
                <h3 className="text-white font-medium">AI Summary</h3>
                {data.ml?.summary && (
                  <button
                    onClick={() => setOpen((v) => !v)}
                    className="flex items-center gap-1 text-white transition"
                  >
                    {open ? "Read less" : "Read more"}
                    <ChevronDown
                      className={`w-4 h-4 transition-transform ${
                        open ? "rotate-180" : ""
                      }`}
                    />
                  </button>
                )}
              </div>
              <p
                className={`mt-3 text-white leading-relaxed text-sm ${
                  open ? "" : "line-clamp-4"
                }`}
              >
                {data.ml?.summary ?? "Take the full cognitive test to see your personalised AI summary."}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function BadgeStat({ label, value, score, tone = "good" }: any) {
  const toneClass =
    tone === "good"
      ? "from-[#e9bafe] to-[#7e69fb]"
      : "from-[#ffbd68] to-[#fb617d]";
  return (
    <div
      className={`rounded-2xl bg-gradient-to-br ${toneClass} border px-4 py-3`}
    >
      <div className="text-xs mb-2 uppercase tracking-wider text-white">
        {label}
      </div>
      <div>
        
      <span className="text-white font-semibold truncate flex-1">
        {value || "—"}
      </span>
      <span className="text-white text-sm ml-2">
        {typeof score === "number" ? `${score}%` : ""}
      </span>
      </div>
    </div>
  );
}

function Fact({ title, value, sub }: any) {
  return (
    <div className="rounded-2xl gradient-border backdrop-blur px-4 py-3 text-center">
      <div  className=" text-xs uppercase tracking-wider">
        {title}
      </div>
      <div   style={{
              
              background:
                "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }} className=" text-xl mt-1 font-semibold">{value}</div>
      {sub && <div className=" text-xs">{sub}</div>}
    </div>
  );
}
