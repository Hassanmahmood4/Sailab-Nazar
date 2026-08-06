import { findDistrict, type ProvinceId } from "./geography";
import {
  levelFor,
  type Factor,
  type Prediction,
  type PredictionInput,
} from "./risk";

/**
 * Talks to the FastAPI service when NEXT_PUBLIC_API_URL is set, and falls
 * back to a deterministic local model otherwise, so the interface is fully
 * exercisable before the backend exists. Swapping to real predictions is
 * one environment variable.
 */

const API = process.env.NEXT_PUBLIC_API_URL;

export class PredictionError extends Error {
  constructor(
    message: string,
    readonly hint: string,
  ) {
    super(message);
    this.name = "PredictionError";
  }
}

export async function predict(input: PredictionInput): Promise<Prediction> {
  if (!API) return localPredict(input);

  let res: Response;
  try {
    res = await fetch(`${API.replace(/\/$/, "")}/predict`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        province: input.province,
        district: input.district,
        horizon: input.horizon,
        heavy_rain_now: input.heavyRainNow,
      }),
      signal: AbortSignal.timeout(12_000),
    });
  } catch {
    throw new PredictionError(
      "The forecast service did not respond.",
      "Check your connection and try again in a moment.",
    );
  }

  if (res.status === 404) {
    throw new PredictionError(
      `No model coverage for ${input.district} yet.`,
      "Pick a neighbouring district on the same river.",
    );
  }

  if (!res.ok) {
    throw new PredictionError(
      "The forecast service could not complete this request.",
      "Try again in a few minutes. The readings may still be updating.",
    );
  }

  try {
    return normalise(await res.json());
  } catch {
    throw new PredictionError(
      "The forecast came back in a form we could not read.",
      "Try again, or pick a different horizon.",
    );
  }
}

/* ── Service response → app shape ───────────────────────────────────── */

type ApiShape = {
  probability: number;
  river_stage_m: number;
  flood_stage_m: number;
  factors: { text: string; direction: "raises" | "lowers"; weight: number }[];
  rainfall: { day: string; mm: number; forecast: boolean }[];
  issued_at?: string;
  observations?: "live" | "simulated";
};

function normalise(raw: ApiShape): Prediction {
  // One decimal, not an integer: the service clips at 0.4 so that no
  // forecast reads as impossible, and rounding here would undo that.
  const probability =
    Math.round(Math.min(100, Math.max(0, raw.probability)) * 10) / 10;
  return {
    level: levelFor(probability),
    probability,
    riverStageM: raw.river_stage_m,
    floodStageM: raw.flood_stage_m,
    factors: raw.factors,
    rainfall: raw.rainfall,
    issuedAt: raw.issued_at ?? new Date().toISOString(),
    estimated: false,
    // A service that does not declare its source is assumed live, because
    // the simulated provider always says so explicitly.
    observations: raw.observations ?? "live",
  };
}

/* ── Local fallback ─────────────────────────────────────────────────── */

/** Stable 32-bit hash so the same query always returns the same answer. */
function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function rng(seed: number) {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Monsoon weighting. Peaks late July through early September. */
function seasonWeight(month: number): number {
  return [0.15, 0.15, 0.25, 0.3, 0.35, 0.55, 0.9, 1, 0.85, 0.4, 0.2, 0.15][
    month
  ];
}

const HORIZON_DAYS: Record<PredictionInput["horizon"], number> = {
  "24h": 1,
  "3d": 3,
  "7d": 7,
};

function localPredict(input: PredictionInput): Promise<Prediction> {
  const district = findDistrict(input.province as ProvinceId, input.district);
  const exposure = district?.exposure ?? 0.5;
  const now = new Date();
  const season = seasonWeight(now.getUTCMonth());

  const day = `${now.getUTCFullYear()}-${now.getUTCMonth()}-${now.getUTCDate()}`;

  /* Two streams, deliberately.

     What has already happened cannot depend on the question you asked, so
     the observed week and the river stage are seeded from district and date
     alone. Only the forecast window is seeded with the horizon. Sharing one
     stream meant switching from 24 hours to 3 days silently rewrote last
     week's rainfall. */
  const r = rng(hash(`${input.province}|${input.district}|${day}`));
  const rf = rng(
    hash(`${input.province}|${input.district}|${input.horizon}|${input.heavyRainNow}|${day}`),
  );

  const horizonDays = HORIZON_DAYS[input.horizon];

  /* Seven observed days, then the forecast window.

     Rain volumes are pitched at roughly 50-60 mm across a monsoon week and
     20-25 mm out of season, which is the order of magnitude the district
     gauges actually report. An earlier version of this generator was wet
     enough that every district saturated the rain term and came back
     Severe in August. */
  const rainfall: Prediction["rainfall"] = [];
  const wetness = 0.35 + season * 0.65;
  for (let i = -6; i <= horizonDays; i++) {
    const d = new Date(now);
    d.setUTCDate(d.getUTCDate() + i);
    const draw = i > 0 ? rf : r;
    const spike = draw() < 0.07 * wetness ? 18 + draw() * 62 : 0;
    const mm = Math.round((draw() * 9 * wetness + spike) * 10) / 10;
    rainfall.push({
      day: d.toISOString().slice(0, 10),
      mm: i > 0 && input.heavyRainNow ? Math.round(mm * 1.5 * 10) / 10 : mm,
      forecast: i > 0,
    });
  }

  const observed = rainfall.filter((d) => !d.forecast);
  const forecast = rainfall.filter((d) => d.forecast);
  const recentMm = observed.reduce((a, d) => a + d.mm, 0);
  const comingMm = forecast.reduce((a, d) => a + d.mm, 0);

  const floodStageM = Math.round((5.5 + exposure * 4 + r() * 1.5) * 10) / 10;
  const stageRatio = Math.min(
    1.05,
    0.34 + exposure * 0.22 * season + recentMm / 900 + r() * 0.1,
  );
  const riverStageM = Math.round(floodStageM * stageRatio * 10) / 10;

  const rainPressure = Math.min(1, (recentMm + comingMm * 1.3) / 300);

  /* Logistic, not a weighted sum.

     The previous version added percentage points together, which gave it a
     floor: in monsoon the season and exposure terms alone cleared 45%
     before a single reading was consulted, so every district in the country
     returned High or Severe. Crossing flood stage is a rare event — a few
     percent over a week, even for a floodplain district — and a stand-in
     that cannot express "unlikely" is worse than no stand-in at all.

     Constants are set so the shape of the output roughly tracks the trained
     service on the same day: mostly Low, a handful of Medium, a few High or
     Severe along the Indus in monsoon, and almost nothing above Low in
     January. It is still a stand-in, not a model. */
  const horizonBias = { "24h": -1.15, "3d": 0, "7d": 0.6 }[input.horizon];

  const z =
    -5.0 +
    3.6 * rainPressure +
    6.0 * Math.max(0, stageRatio - 0.55) +
    1.2 * season +
    1.5 * (exposure - 0.62) +
    (input.heavyRainNow ? 0.6 : 0) +
    horizonBias;

  const probability = Math.round(
    Math.min(96, Math.max(1, 100 / (1 + Math.exp(-z)))),
  );

  /* Factors: only the ones that actually moved the number, ordered by weight. */
  const candidates: Factor[] = [
    {
      text: `River stage at ${riverStageM.toFixed(1)} m against a ${floodStageM.toFixed(1)} m flood stage`,
      direction: stageRatio > 0.62 ? "raises" : "lowers",
      weight: Math.abs(stageRatio - 0.62) * 3.0,
    },
    {
      text: `${Math.round(recentMm)} mm of rain across the district in the past week`,
      direction: recentMm > 45 ? "raises" : "lowers",
      weight: Math.min(1, Math.abs(recentMm - 45) / 70),
    },
    {
      text: `${Math.round(comingMm)} mm forecast over the ${input.horizon === "24h" ? "next 24 hours" : input.horizon === "3d" ? "next 3 days" : "next 7 days"}`,
      direction: comingMm > 20 ? "raises" : "lowers",
      weight: Math.min(1, Math.abs(comingMm - 20) / 55),
    },
    {
      text: district
        ? `Low-lying ground beside the ${district.river}`
        : "Low-lying ground beside the main channel",
      direction: exposure > 0.6 ? "raises" : "lowers",
      weight: Math.abs(exposure - 0.6) * 2,
    },
    {
      text:
        season > 0.6
          ? "Peak monsoon window for this catchment"
          : "Outside the main monsoon window",
      direction: season > 0.6 ? "raises" : "lowers",
      weight: Math.abs(season - 0.55) * 1.6,
    },
  ];

  if (input.heavyRainNow) {
    candidates.unshift({
      text: "Heavy rain reported in the area right now",
      direction: "raises",
      weight: 0.85,
    });
  }

  const factors = candidates
    .map((f) => ({ ...f, weight: Math.min(1, Math.max(0.08, f.weight)) }))
    .sort((a, b) => b.weight - a.weight)
    .slice(0, 4);

  return new Promise((resolve) =>
    setTimeout(
      () =>
        resolve({
          level: levelFor(probability),
          probability,
          riverStageM,
          floodStageM,
          factors,
          rainfall,
          issuedAt: now.toISOString(),
          estimated: true,
          observations: "simulated",
        }),
      520,
    ),
  );
}
