import { z } from "zod";

export const HORIZONS = [
  { value: "24h", label: "Next 24 hours", note: "highest confidence" },
  { value: "3d", label: "Next 3 days", note: "usual planning window" },
  { value: "7d", label: "Next 7 days", note: "widest uncertainty" },
] as const;

export type Horizon = (typeof HORIZONS)[number]["value"];

export const RISK_LEVELS = ["Low", "Medium", "High", "Severe"] as const;
export type RiskLevel = (typeof RISK_LEVELS)[number];

export const RISK_META: Record<
  RiskLevel,
  { token: string; ticks: number; action: string }
> = {
  Low: {
    token: "--color-risk-low",
    ticks: 1,
    action: "No action needed. Check again if heavy rain is forecast.",
  },
  Medium: {
    token: "--color-risk-medium",
    ticks: 2,
    action: "Watch the forecast. Move valuables off the ground floor.",
  },
  High: {
    token: "--color-risk-high",
    ticks: 3,
    action: "Prepare to move. Ready livestock, documents, and a route out.",
  },
  Severe: {
    token: "--color-risk-severe",
    ticks: 4,
    action: "Move now, before the road floods. Follow PDMA instructions.",
  },
};

/* ── Request ────────────────────────────────────────────────────────── */

/** Today in Pakistan (UTC+5), as yyyy-mm-dd. */
export function todayInPakistan(): string {
  return new Date(Date.now() + 5 * 3600_000).toISOString().slice(0, 10);
}

export const predictionInput = z.object({
  province: z.string().min(1, "Pick a province first"),
  district: z.string().min(1, "Pick a district"),
  date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Pick a date"),
  horizon: z.enum(["24h", "3d", "7d"]),
  heavyRainNow: z.boolean(),
});

export type PredictionInput = z.infer<typeof predictionInput>;

/* ── Response ───────────────────────────────────────────────────────── */

export type Factor = {
  /** Plain-language line. No jargon, no model internals. */
  text: string;
  /** Which way this input pushed the result. */
  direction: "raises" | "lowers";
  /** Relative weight, 0–1, for the bar beside the line. */
  weight: number;
};

/** Which model gave the answer: satellite-mapped river and plains floods, or flash and city floods. */
export type FloodKind = "river" | "flash";

export const KIND_LABEL: Record<FloodKind, string> = {
  river: "river and plains flooding",
  flash: "flash and city flooding",
};

/** recorded: CHIRPS satellite rainfall · weather: Open-Meteo observations or forecast · typical: seasonal average. */
export type RainSource = "recorded" | "weather" | "typical";

export type Prediction = {
  level: RiskLevel;
  /** Chance of flooding in the district inside the window, 0–100. */
  probability: number;
  kind: FloodKind;
  /** The same question for each window, so the reader can compare. */
  horizonProbabilities: Record<Horizon, number>;
  factors: Factor[];
  /** Rain for the week before the date, then the window ahead, with where each day's figure came from. */
  rainfall: { day: string; mm: number; ahead: boolean; source: RainSource }[];
  /** Share of weeks satellites saw the district flooded, by month. null = never observed. */
  floodMonths: { month: string; pct: number | null }[];
  notes: string[];
  /** The date the forecast is for. */
  date: string;
  /** Official (OCHA) district names behind the answer, for the map outline. Karachi has six. */
  districts: string[];
  issuedAt: string;
  /** True when the answer came from the local fallback, not the service. */
  estimated: boolean;
};

/**
 * Cut-offs sit low because floods are rare: across Pakistan about 2 in 100
 * district-weeks see flooding, and even the worst districts in a wet August
 * sit near 1 in 2. The service applies the same cut-offs.
 */
export function levelFor(probability: number): RiskLevel {
  if (probability >= 35) return "Severe";
  if (probability >= 15) return "High";
  if (probability >= 5) return "Medium";
  return "Low";
}
