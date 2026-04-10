/* eslint-disable @typescript-eslint/no-explicit-any */
import React, { useMemo } from "react";

export type GridQuestionData = {
  type: "text";
  question_text: string;
  question_sub_text?: string; 
};

export type GridQuestionRendererProps = {
  data: GridQuestionData;
  selected: string | null;
  onSelect: (val: string) => void;
};

function parseGrid(subtext?: string): string[][] {
  if (!subtext) return [];
  // Split into rows by comma, then split row into cells by whitespace
  const rows = subtext
    .split(",")
    .map((r) => r.trim())
    .filter(Boolean)
    .map((row) => row.split(/\s+/).filter(Boolean));
  return rows;
}

const GridQuestionRenderer: React.FC<GridQuestionRendererProps> = ({ data, selected, onSelect }) => {
  const grid = useMemo(() => parseGrid(data.question_sub_text), [data.question_sub_text]);
  const cols = grid[0]?.length || 0;

  return (
    <>
      <h2 className="text-3xl mt-8 font-semibold text-center text-black">{data.question_text}</h2>

      {/* Grid Preview */}
      <div className="mt-8 flex justify-center">
        {grid.length > 0 ? (
          <div
            role="grid"
            aria-label="memory grid"
            className="inline-grid gap-2"
            style={{ gridTemplateColumns: `repeat(${cols}, minmax(3rem, 1fr))` }}
          >
            {grid.flatMap((row, rIdx) =>
              row.map((cell, cIdx) => (
                <div
                  key={`${rIdx}-${cIdx}`}
                  role="gridcell"
                  aria-label={`r${rIdx + 1} c${cIdx + 1}`}
                  className="h-12 min-w-12 flex items-center justify-center rounded-lg border bg-white text-black text-lg font-medium shadow-sm"
                >
                  {cell}
                </div>
              ))
            )}
          </div>
        ) : (
          <div className="text-center text-gray-500">No grid data</div>
        )}
      </div>

      {/* Answer input */}
      <div className="mt-8">
        <input
          type="text"
          value={selected || ""}
          onChange={(e) => onSelect(e.target.value)}
          className="w-full border rounded-lg px-4 py-2 text-black"
          placeholder="Type your answer"
        />
      </div>
    </>
  );
};

export default GridQuestionRenderer;
