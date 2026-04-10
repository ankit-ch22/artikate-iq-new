/* eslint-disable @typescript-eslint/no-explicit-any */
import { useMemo, useState } from "react";

type ScoreItem = { name?: string; tag?: string; value?: number | string };
type ScoreArrayItem = { key?: string | number; name?: string; tag?: string; value?: number | string };
type Scores = Record<string, ScoreItem | null | undefined> | ScoreArrayItem[];

type RadarDatum = { metric: string; tag: string; score: number };

export type FuturisticRadarProps = {
  /** Map or array of { name?, tag?, value? } */
  scores?: Scores;
  /** Outer square size in px (SVG is responsive via viewBox); also used as min-height */
  size?: number;
  /** Raw input scale max; incoming values are normalized to 0..100% */
  inputMax?: number;
  /** Extra class on the wrapper */
  className?: string;
};

export default function FuturisticRadar({
  scores,
  size = 380,
  inputMax = 100,
  className,
}: FuturisticRadarProps) {
  // Normalize to 0..100%
  const data: RadarDatum[] = useMemo(() => {
    const safe: Scores = scores ?? {};
    const entries = Array.isArray(safe)
      ? (safe as ScoreArrayItem[]).map((obj, i) => [String(obj?.key ?? i), obj] as const)
      : Object.entries(safe);

    return entries
      .map(([key, obj]) => {
        const raw = Number((obj as any)?.value ?? 0); // 0..inputMax
        const pct = inputMax > 0 ? (raw / inputMax) * 100 : 0;
        const score = clamp(pct, 0, 100);
        return {
          metric: (obj as any)?.name ?? key,
          tag: (obj as any)?.tag ?? "",
          score,
        };
      })
      .filter((d) => d.metric && d.metric.length);
  }, [scores, inputMax]);

  const hasAnyValue = data.some((d) => d.score > 0);

  if (data.length === 0) {
    return (
      <div className={`w-full h-64 flex items-center justify-center text-sm opacity-70 ${className ?? ""}`}>
        No metrics to show.
      </div>
    );
  }
  if (!hasAnyValue) {
    return (
      <div className={`w-full h-64 flex items-center justify-center text-sm opacity-70 ${className ?? ""}`}>
        All scores are 0 — nothing to plot.
      </div>
    );
  }

  // Geometry
  const padding = 38; // extra space for labels + tick numbers
  const cx = size / 2;
  const cy = size / 2;
  const R = (size / 2) - padding;
  const N = data.length;

  const angleAt = (i: number) => (-Math.PI / 2) + (i * 2 * Math.PI) / N; // start at top
  const toPoint = (rNorm: number, i: number) => {
    const a = angleAt(i);
    const r = R * rNorm;
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)] as const;
  };

  // Rings & ticks (0..100)
  const tickValues = [0, 20, 40, 60, 80, 100];
  const ringNorms = tickValues.map((v) => v / 100);

  // Data polygon
  const polygonPoints = data
    .map((d, i) => toPoint(d.score / 100, i))
    .map(([x, y]) => `${x},${y}`)
    .join(" ");

  // Tooltip
  const [hover, setHover] = useState<null | { x: number; y: number; d: RadarDatum }>(null);

  return (
    <div className={`relative w-full ${className ?? ""}`} style={{ minHeight: size }}>
      <svg viewBox={`0 0 ${size} ${size}`} width="100%" height={size} role="img" aria-label="Radar chart">
        <defs>
          <radialGradient id="radarFill" cx="50%" cy="50%" r="70%">
            <stop offset="0%" stopColor="#C288C1" stopOpacity={0.45} />
            <stop offset="100%" stopColor="#7074F8" stopOpacity={0.12} />
          </radialGradient>
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="3.5" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {/* Ring polygons */}
        {ringNorms.map((t, i) => (
          <polygon
            key={`ring-${i}`}
            points={Array.from({ length: N }, (_, k) => toPoint(t, k))
              .map(([x, y]) => `${x},${y}`)
              .join(" ")}
            fill="none"
            stroke="rgba(0,0,0,0.12)"
            strokeWidth={1}
          />
        ))}

        {/* Spoke axes */}
        {data.map((_, i) => {
          const [x, y] = toPoint(1, i);
          return (
            <line
              key={`axis-${i}`}
              x1={cx}
              y1={cy}
              x2={x}
              y2={y}
              stroke="rgba(0,0,0,0.15)"
              strokeWidth={1}
            />
          );
        })}

        {/* Tick labels along the top axis (clean and readable scale) */}
        {tickValues.map((val, i) => {
          // place tick labels just above each ring on the top axis (index 0)
          const [tx, ty] = toPoint((val / 100), 0);
          return (
            <text
              key={`tick-${i}`}
              x={tx}
              y={ty - 4}
              textAnchor="middle"
              fontSize={10}
              fill="#7074F8"
            >
              {val}
            </text>
          );
        })}

        {/* Data polygon + dots */}
        <polygon
          points={polygonPoints}
          fill="url(#radarFill)"
          filter="url(#glow)"
          stroke="#C288C1"
          strokeWidth={2.2}
        />
        {data.map((d, i) => {
          const [x, y] = toPoint(d.score / 100, i);
          return (
            <circle
              key={`dot-${i}`}
              cx={x}
              cy={y}
              r={3.5}
              fill="#7074F8"
              stroke="#C288C1"
              strokeWidth={0.5}
              onMouseEnter={() => setHover({ x, y, d })}
              onMouseLeave={() => setHover(null)}
            />
          );
        })}

        {/* Metric labels around the perimeter */}
        {data.map((d, i) => {
          const [lx, ly] = toPoint(1.12, i); // slightly outside outer ring
          return (
            <text
              key={`lbl-${i}`}
              x={lx}
              y={ly}
              textAnchor={lx < cx - 2 ? "end" : lx > cx + 2 ? "start" : "middle"}
              dominantBaseline={ly < cy - 2 ? "auto" : ly > cy + 2 ? "hanging" : "middle"}
              fill="#7074F8"
              fontSize={13}
              fontWeight={600}
            >
              {d.metric}
            </text>
          );
        })}
      </svg>

      {/* Tooltip bubble */}
      {hover && (
        <div
          className="pointer-events-none absolute rounded-xl text-white text-xs"
          style={{
            left: hover.x + 12,
            top: hover.y + 12,
            background: "linear-gradient(to right, #7074F8, #C288C1)",
            border: "1px solid #ffffff",
            padding: 10,
            boxShadow: "0 8px 28px rgba(0,0,0,0.25)",
          }}
        >
          <div><span className="font-semibold">Metric:</span> {hover.d.metric}</div>
          <div><span className="font-semibold">Score:</span> {round1(hover.d.score)}%</div>
          {hover.d.tag && <div><span className="font-semibold">Tag:</span> {hover.d.tag}</div>}
        </div>
      )}
    </div>
  );
}

/* ----------------------- helpers ----------------------- */
function clamp(n: number, a: number, b: number) {
  return Math.max(a, Math.min(b, n));
}
function round1(n: number) {
  return Math.round(n * 10) / 10;
}
