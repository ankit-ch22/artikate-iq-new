type TimerBarProps = {
  total: number; // a11y
  fraction: number; // 1 -> 0
};

export const TimerBar: React.FC<TimerBarProps> = ({ total, fraction }) => {
  const pct = Math.max(0, Math.min(100, fraction * 100));
  return (
    <div
      className="relative w-full h-4 rounded-full overflow-visible"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={total}
      aria-valuenow={Math.round(total * fraction)}
      style={{
        background: "white",
  
      }}
    >
      {/* track glow */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            "linear-gradient(90deg, rgba(192,64,150,0.25), rgba(147,88,243,0.15))",
          filter: "blur(8px)",
          opacity: 0.9,
        }}
      />
      {/* filled segment (strictly linear) */}
      <div
        className="h-full relative will-change-transform rounded-full overflow-visible"
        style={{
          transformOrigin: "left center",
          transform: `scaleX(${pct / 100})`,
          transition: "transform 0ms linear",
          background:
            "linear-gradient(90deg,#C889BD, #656FFF)",
          boxShadow:
            "0 0 12px rgba(192,64,150,0.65), 0 0 24px rgba(147,88,243,0.45)",
        }}
      >
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background:
              "linear-gradient(to bottom, rgba(255,255,255,0.45), rgba(255,255,255,0.05) 55%, rgba(255,255,255,0) 100%)",
            mixBlendMode: "screen",
            opacity: 0.55,
          }}
        />
      </div>
      {/* shiny head */}
      <div
        className="absolute top-1/2 -translate-y-1/2"
        style={{
          left: `calc(${pct}% - 10px)`,
          width: 20,
          height: 20,
          borderRadius: "9999px",
          background:
            "radial-gradient(circle,#ffe7f6 0%,#f5a4e0 45%,#c04096 70%,rgba(192,64,150,0) 72%)",
          boxShadow:
            "0 0 16px rgba(192,64,150,0.9), 0 0 32px rgba(147,88,243,0.65), 0 0 56px rgba(147,88,243,0.5)",
        }}
      >
        <div
          className="absolute inset-0 rounded-full pointer-events-none"
          style={{
            background:
              "radial-gradient(circle, rgba(255,255,255,0.95) 0%, rgba(255,255,255,0.4) 40%, rgba(255,255,255,0) 60%)",
            filter: "blur(1px)",
          }}
        />
      </div>
    </div>
  );
};
