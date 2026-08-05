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
