"use client";

import { useEffect, useState } from "react";

const STAGES = [
  {
    id: 0,
    label: "1. Egg",
    duration: "Survives dry for months",
    detail:
      "Female Aedes glues tiny black eggs just above the waterline on inner container walls. One rain refills the container and hatches them.",
  },
  {
    id: 1,
    label: "2. Larva (Wriggler)",
    duration: "5–7 days in water",
    detail:
      "Feeds in stagnant clean water. Emptying and scrubbing containers weekly destroys larvae before they mature.",
  },
  {
    id: 2,
    label: "3. Pupa (Tumbler)",
    duration: "~2 days",
    detail: "Non-feeding resting stage just below the water surface before the adult emerges.",
  },
  {
    id: 3,
    label: "4. Adult Aedes",
    duration: "7–10 days total cycle",
    detail:
      "Black mosquito with white stripes on legs. Bites mainly in daylight (early morning & late afternoon) and indoors.",
  },
] as const;

export function MosquitoInteractiveTools() {
  const [stageIdx, setStageIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [eggGuess, setEggGuess] = useState<"wall" | "surface" | "bottom" | null>(null);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setStageIdx((prev) => (prev + 1) % STAGES.length);
    }, 2200);
    return () => window.clearInterval(timer);
  }, [playing]);

  const activeStage = STAGES[stageIdx] ?? STAGES[0];

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      {/* 4-Stage Mosquito Life Cycle Animator */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-base font-bold text-slate-900">
            Interactive Life Cycle (7–10 Days)
          </h3>
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            className="min-h-[36px] rounded-lg border border-brand-600 bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 hover:bg-brand-100"
          >
            {playing ? "Pause Cycle" : "Animate Cycle"}
          </button>
        </div>

        <div className="mt-4 grid grid-cols-4 gap-2">
          {STAGES.map((st, idx) => (
            <button
              key={st.id}
              type="button"
              onClick={() => {
                setPlaying(false);
                setStageIdx(idx);
              }}
              className={`rounded-xl border px-2 py-3 text-center text-xs font-semibold transition ${
                idx === stageIdx
                  ? "border-brand-600 bg-brand-600 text-white shadow-sm"
                  : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              {st.label}
            </button>
          ))}
        </div>

        <div className="mt-4 rounded-xl border border-brand-100 bg-brand-50/50 p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-slate-900">{activeStage.label}</span>
            <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-brand-700">
              {activeStage.duration}
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-700">{activeStage.detail}</p>
        </div>
      </section>

      {/* Interactive "Find the Egg Line" Exercise */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-base font-bold text-slate-900">
          Exercise: Find the Aedes Egg Line
        </h3>
        <p className="mt-1 text-xs text-slate-600">
          Tap the part of this bucket where female Aedes mosquitoes glue their eggs so you know
          where to scrub!
        </p>

        <div className="mt-4 flex flex-col items-center">
          <svg
            viewBox="0 0 280 170"
            className="w-full max-w-[280px] rounded-xl border border-slate-200 bg-slate-50 p-2"
            role="img"
            aria-label="Bucket cross section interactive egg-line exercise"
          >
            {/* Bucket outer walls */}
            <path
              d="M45 20 L65 150 L215 150 L235 20"
              fill="none"
              stroke="#475569"
              strokeWidth="6"
              strokeLinecap="round"
            />
            {/* Clickable Zone 1: Inner wall JUST ABOVE waterline (CORRECT) */}
            <g
              onClick={() => setEggGuess("wall")}
              className="cursor-pointer"
              role="button"
              tabIndex={0}
              aria-label="Inner wall just above the waterline"
            >
              <rect
                x="53"
                y="62"
                width="174"
                height="24"
                fill={eggGuess === "wall" ? "#bbf7d0" : "#fef3c7"}
                fillOpacity="0.85"
                stroke="#d97706"
                strokeDasharray="4 2"
              />
              <circle cx="64" cy="74" r="3" fill="#0f172a" />
              <circle cx="72" cy="77" r="3" fill="#0f172a" />
              <circle cx="214" cy="75" r="3" fill="#0f172a" />
              <text x="140" y="78" textAnchor="middle" fontSize="10" fill="#78350f">
                Inner wall above waterline
              </text>
            </g>

            {/* Clickable Zone 2: Water surface */}
            <g
              onClick={() => setEggGuess("surface")}
              className="cursor-pointer"
              role="button"
              tabIndex={0}
              aria-label="Open water surface"
            >
              <rect x="57" y="88" width="166" height="26" fill="#bae6fd" />
              <text x="140" y="105" textAnchor="middle" fontSize="10" fill="#0c4a6e">
                Water surface
              </text>
            </g>

            {/* Clickable Zone 3: Bottom sediment */}
            <g
              onClick={() => setEggGuess("bottom")}
              className="cursor-pointer"
              role="button"
              tabIndex={0}
              aria-label="Bottom of bucket"
            >
              <rect x="62" y="116" width="156" height="30" fill="#7dd3fc" />
              <text x="140" y="135" textAnchor="middle" fontSize="10" fill="#0c4a6e">
                Bottom of container
              </text>
            </g>
          </svg>

          {eggGuess === "wall" && (
            <p className="mt-3 rounded-lg bg-brand-50 px-3 py-2 text-xs font-semibold text-brand-700">
              Correct! Aedes eggs stick tightly to the inner wall just above the waterline and
              survive dry for months. Always scrub walls with a brush or coir scrubber!
            </p>
          )}
          {eggGuess === "surface" && (
            <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900">
              Not quite — larvae and pupae swim in the water, but eggs are glued slightly higher on
              the damp inner wall. Try tapping above the waterline!
            </p>
          )}
          {eggGuess === "bottom" && (
            <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900">
              Not quite — pouring out bottom water leaves glued eggs behind on the upper inner wall.
              Try tapping just above the waterline!
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
