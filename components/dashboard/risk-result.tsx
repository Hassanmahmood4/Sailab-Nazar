"use client";

import dynamic from "next/dynamic";
import { formatChance, RiskBadge } from "./risk-badge";
import { provinceLabel, type District } from "@/lib/geography";
import {
  HORIZONS,
  KIND_LABEL,
  levelFor,
  RISK_META,
  type Prediction,
  type RiskLevel,
} from "@/lib/risk";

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

/* ── Flood record: how often satellites saw the district flooded ─────── */

function FloodRecord({
  months,
  date,
}: {
  months: Prediction["floodMonths"];
  date: string;
}) {
  const current = new Date(`${date}T00:00:00Z`).getUTCMonth();
  const peak = Math.max(1, ...months.map((m) => m.pct ?? 0));
  const seen = months.some((m) => (m.pct ?? 0) > 0);

  return (
    <div className="rounded-[12px] border border-rule bg-bone-raised px-5 py-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 className="text-[0.9375rem] font-bold tracking-tight">Flood record</h3>
        <p className="mark">share of weeks seen flooded by satellite, 2015–2025</p>
      </div>
      <div className="mt-4 flex h-16 items-end gap-1" aria-hidden="true">
        {months.map((m, i) => (
          <div key={m.month} className="flex h-full flex-1 flex-col justify-end">
            <div
              className="rounded-t-[2px]"
              style={{
                height: `${Math.max(2, ((m.pct ?? 0) / peak) * 100)}%`,
                background:
                  i === current ? "var(--color-river-deep)" : "var(--color-river)",
                opacity: m.pct === null ? 0.25 : 1,
              }}
            />
          </div>
        ))}
      </div>
      <div className="mark mt-1.5 flex gap-1" aria-hidden="true">
        {months.map((m, i) => (
          <span
            key={m.month}
            className={`flex-1 text-center ${i === current ? "font-semibold text-ink" : ""}`}
          >
            {m.month[0]}
          </span>
        ))}
      </div>
      <p className="mt-3 text-[0.8125rem] leading-relaxed text-ink-soft">
        {seen
          ? `Highest in ${months.reduce((a, b) => ((b.pct ?? 0) > (a.pct ?? 0) ? b : a)).month}: ${formatChance(peak)}% of weeks.`
          : "Satellites never saw this district flooded. Flash and city floods are too brief or too narrow for them, so the chance above comes from disaster records instead."}
      </p>
      <p className="sr-only">
        Share of weeks seen flooded, by month:{" "}
        {months.map((m) => `${m.month} ${m.pct === null ? "no data" : `${m.pct}%`}`).join("; ")}.
      </p>
    </div>
  );
}

/* ── Windows: the same question over 24 hours, 3 days and a week ──────── */

function Windows({
  chances,
  selected,
}: {
  chances: Prediction["horizonProbabilities"];
  selected: string;
}) {
  return (
    <div className="rounded-[12px] border border-rule bg-bone-raised px-5 py-4">
      <h3 className="text-[0.9375rem] font-bold tracking-tight">By window</h3>
      <dl className="mt-3 grid grid-cols-3 gap-3">
        {HORIZONS.map((h) => {
          const p = chances[h.value];
          const level = levelFor(p);
          return (
            <div
              key={h.value}
              className={`rounded-[8px] border px-3 py-2.5 ${
                h.value === selected ? "border-ink" : "border-rule"
              }`}
            >
              <dt className="mark">{h.label.replace("Next ", "")}</dt>
              <dd className="readout mt-1 text-[1.25rem] leading-none font-medium">
                {formatChance(p)}
                <span className="text-[0.8125rem] text-ink-soft">%</span>
              </dd>
              <dd
                className="mt-1 text-[0.75rem] font-semibold"
                style={{ color: `var(${RISK_META[level].token})` }}
              >
                {level}
              </dd>
            </div>
          );
        })}
      </dl>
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

/* ── States ──────────────────────────────────────────────────────────── */

export function ResultEmpty() {
  return (
    <div className="rounded-[12px] border border-dashed border-rule-strong px-6 py-14 text-center">
      <p className="display text-[1.5rem] font-bold">Nothing selected yet</p>
      <p className="mx-auto mt-3 max-w-[46ch] leading-relaxed text-ink-soft">
        Pick a province and district, a date, and how far ahead you want to
        look. The chance of flooding appears here with the reasons behind it.
      </p>
      <dl className="mx-auto mt-8 grid max-w-[34rem] gap-x-8 gap-y-4 text-left sm:grid-cols-3">
        {[
          ["risk level", "with a probability"],
          ["contributing factors", "in plain language"],
          ["typical rain and flood record", "for the district and season"],
        ].map(([k, v]) => (
          <div key={k} className="border-t border-rule pt-3">
            <dt className="text-[0.8125rem] font-semibold">{k}</dt>
            <dd className="mark mt-0.5">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function ResultSkeleton() {
  return (
    <div className="space-y-5" aria-hidden="true">
      <div className="h-[196px] animate-pulse rounded-[12px] bg-bone-sunk" />
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="h-[260px] animate-pulse rounded-[12px] bg-bone-sunk" />
        <div className="h-[260px] animate-pulse rounded-[12px] bg-bone-sunk" />
      </div>
    </div>
  );
}

export function ResultError({
  message,
  hint,
  onRetry,
}: {
  message: string;
  hint: string;
  onRetry: () => void;
}) {
  return (
    <div className="rounded-[12px] border border-vermilion bg-[color-mix(in_oklab,var(--color-vermilion)_7%,var(--color-bone-raised))] px-6 py-8">
      <p className="text-[1.125rem] font-bold">{message}</p>
      <p className="mt-2 max-w-[54ch] leading-relaxed text-ink-soft">{hint}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-5 rounded-[8px] border border-ink px-4 py-2 text-[0.875rem] font-semibold transition-colors duration-150 hover:bg-ink hover:text-bone"
      >
        Try again
      </button>
    </div>
  );
}

/* ── Result ──────────────────────────────────────────────────────────── */

export function RiskResult({
  prediction,
  district,
  horizon,
}: {
  prediction: Prediction;
  district: District;
  horizon: string;
}) {
  const forDate = new Date(`${prediction.date}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
        <div>
          <h2 className="display text-[clamp(1.5rem,3vw,2.125rem)] font-extrabold">
            {district.name}
          </h2>
          <p className="mt-1 text-[0.875rem] text-ink-soft">
            {provinceLabel(district.province)} · {district.river} ·{" "}
            {HORIZON_PROSE[horizon]}
          </p>
        </div>
        <p className="mark text-right">
          from {forDate}
          <br />
          {/* The reader is entitled to know which claim they are looking at. */}
          {prediction.estimated
            ? "local estimate · service not connected"
            : "trained model · satellite and disaster records"}
        </p>
      </header>

      <RiskBadge
        level={prediction.level}
        probability={prediction.probability}
        kindLabel={KIND_LABEL[prediction.kind]}
      />

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="space-y-5">
          <Windows chances={prediction.horizonProbabilities} selected={horizon} />
          <FloodRecord months={prediction.floodMonths} date={prediction.date} />
          <Factors factors={prediction.factors} level={prediction.level} />
        </div>

        <section className="overflow-hidden rounded-[12px] border border-rule bg-bone-raised">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-rule px-5 py-4">
            <h3 className="text-[0.9375rem] font-bold tracking-tight">
              Location
            </h3>
            <p className="readout text-[0.75rem] text-ink-soft">
              {district.lat.toFixed(3)}°N {district.lng.toFixed(3)}°E
            </p>
          </div>
          <div className="h-[300px] w-full lg:h-[calc(100%-3.75rem)] lg:min-h-[300px]">
            <DistrictMap
              district={district}
              level={prediction.level}
              outlineNames={prediction.districts}
            />
          </div>
          <p className="sr-only">
            Map showing {district.name} district in{" "}
            {provinceLabel(district.province)}, at {district.lat.toFixed(3)}{" "}
            degrees north and {district.lng.toFixed(3)} degrees east, marked at{" "}
            {prediction.level} flood risk. The governing channel is the{" "}
            {district.river}.
          </p>
        </section>
      </div>

      <RainfallTrend data={prediction.rainfall} districtName={district.name} />

      <div className="space-y-1.5 border-t border-rule pt-4 text-[0.8125rem] leading-relaxed text-ink-soft">
        {prediction.notes.map((n) => (
          <p key={n}>{n}</p>
        ))}
        <p>
          The model knows the district, the season and whether heavy rain is
          falling; it does not see today&apos;s river levels or weather forecast.
          For evacuation orders, follow NDMA and your provincial PDMA.
        </p>
      </div>
    </div>
  );
}
