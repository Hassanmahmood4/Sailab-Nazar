"use client";

import dynamic from "next/dynamic";
import { RiskBadge } from "./risk-badge";
import { SeasonRecordPanel } from "./season-record";
import { provinceLabel, type District } from "@/lib/geography";
import type { SeasonRecord } from "@/lib/history";
import { RISK_META, type Prediction, type RiskLevel } from "@/lib/risk";

// Recharts is the heaviest import on this route and nothing renders it
// until a forecast comes back, so it is split out of the initial bundle.
const RainfallTrend = dynamic(
  () => import("./rainfall-trend").then((m) => m.RainfallTrend),
  {
    loading: () => (
      <div
        className="h-[260px] w-full animate-pulse rounded-[12px] border border-rule bg-bone-sunk"
        aria-hidden="true"
      />
    ),
  },
);

const DistrictMap = dynamic(() => import("./district-map"), {
  ssr: false,
  loading: () => (
    <div className="h-full w-full animate-pulse bg-bone-sunk" aria-hidden="true" />
  ),
});

const HORIZON_PROSE: Record<string, string> = {
  "24h": "the next 24 hours",
  "3d": "the next 3 days",
  "7d": "the next 7 days",
};

/* ── Stage strip: the hero's gauge, laid on its side ─────────────────── */

function StageStrip({ stage, flood }: { stage: number; flood: number }) {
  const pct = Math.min(100, (stage / flood) * 100);
  return (
    <div className="rounded-[12px] border border-rule bg-bone-raised px-5 py-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 className="text-[0.9375rem] font-bold tracking-tight">River stage</h3>
        <p className="readout text-[0.8125rem] text-ink-soft">
          {stage.toFixed(1)} m of {flood.toFixed(1)} m flood stage
        </p>
      </div>
      <div className="relative mt-4 h-7 overflow-hidden rounded-[4px] border border-rule bg-bone-sunk">
        <div
          className="h-full bg-river transition-[width] duration-500 ease-[var(--ease-out-quart)]"
          style={{ width: `${pct}%` }}
        />
        <div className="absolute inset-y-0 right-0 w-px bg-vermilion" />
        {[25, 50, 75].map((t) => (
          <div
            key={t}
            className="absolute inset-y-0 w-px bg-rule"
            style={{ left: `${t}%` }}
          />
        ))}
      </div>
      <div className="mark mt-1.5 flex justify-between">
        <span>0 m</span>
        <span className="text-vermilion">flood stage</span>
      </div>
    </div>
  );
}

/* ── Factors ─────────────────────────────────────────────────────────── */

/**
 * Factors.
 *
 * A bar that raises risk is drawn in the level's own colour, so the panel
 * reads as part of the same answer as the badge above it rather than as a
 * separate chart with its own palette: a Severe forecast argues in red, a
 * Medium one in amber.
 *
 * Counterweights are drawn in --ink-soft instead. They cannot borrow the
 * ramp — at Low the level colour *is* the green that would otherwise mean
 * "lowers risk", and the two would become indistinguishable at exactly the
 * level where the reassurance matters. Neutral keeps them legible at all
 * four levels, and direction is carried by the arrow and the written label
 * regardless.
 */
function Factors({
  factors,
  level,
}: {
  factors: Prediction["factors"];
  level: RiskLevel;
}) {
  const raisesColor = `var(${RISK_META[level].token})`;
  const lowersColor = "var(--color-ink-soft)";

  return (
    <section className="rounded-[12px] border border-rule bg-bone-raised">
      <div className="border-b border-rule px-5 py-4">
        <h3 className="text-[0.9375rem] font-bold tracking-tight">
          What drove this
        </h3>
        <p className="mark mt-1">ordered by influence on the result</p>
      </div>
      <ul>
        {factors.map((f) => (
          <li
            key={f.text}
            className="flex items-start gap-3.5 border-b border-rule px-5 py-4 last:border-b-0"
          >
            <span
              aria-hidden="true"
              className="mt-[0.3rem] shrink-0"
              style={{
                color: f.direction === "raises" ? raisesColor : lowersColor,
              }}
            >
              <svg width="11" height="11" viewBox="0 0 11 11">
                <path
                  d={f.direction === "raises" ? "M5.5 1 10 9H1z" : "M5.5 10 1 2h9z"}
                  fill="currentColor"
                />
              </svg>
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[0.9375rem] leading-snug">{f.text}</p>
              <div className="mt-2 flex items-center gap-3">
                <div className="h-1 flex-1 rounded-[2px] bg-bone-sunk">
                  <div
                    className="h-full rounded-[2px]"
                    style={{
                      width: `${Math.round(f.weight * 100)}%`,
                      background:
                        f.direction === "raises" ? raisesColor : lowersColor,
                    }}
                  />
                </div>
                <span className="mark shrink-0">
                  {f.direction === "raises" ? "raises risk" : "lowers risk"}
                </span>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
