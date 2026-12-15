import { findDistrict, type ProvinceId } from "./geography";
import {
  levelFor,
  type Factor,
  type FloodKind,
  type Horizon,
  type Prediction,
  type PredictionInput,
  type RiskLevel,
} from "./risk";

/**
 * Asks the prediction service (`POST /forecast`) when NEXT_PUBLIC_API_URL is
 * set. The service holds two models trained in the notebook — river and
 * plains floods from satellite maps, flash and city floods from disaster
 * records — and answers with the higher of the two.
 *
 * With no service configured the dashboard falls back to a rough local
 * estimate and says so on every answer.
 */

const API = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");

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
  return API ? servicePredict(input) : localPredict(input);
}

/* ── Service ────────────────────────────────────────────────────────── */

type ForecastResponse = {
  level: RiskLevel;
  probability: number;
  kind: FloodKind;
  horizon_probabilities: Record<Horizon, number>;
  factors: Factor[];
  rainfall: { day: string; mm: number; ahead: boolean; source?: "recorded" | "weather" | "typical" }[];
  flood_months: { month: string; pct: number | null }[];
  notes: string[];
  date: string;
  districts: string[];
};

async function servicePredict(input: PredictionInput): Promise<Prediction> {
  let res: Response;
  try {
    res = await fetch(`${API}/forecast`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        province: input.province,
        district: input.district,
        horizon: input.horizon,
        heavy_rain_now: input.heavyRainNow,
        date: input.date,
      }),
      signal: AbortSignal.timeout(15_000),
    });
  } catch {
    throw new PredictionError(
      "The forecast service did not respond.",
      "Check your connection and try again. If it keeps failing, the service may be restarting.",
    );
  }

  if (res.status === 404) {
    throw new PredictionError(
      `${input.district} is not in the model's district list.`,
      "Pick another district, or report this so the district can be added.",
    );
  }
  if (!res.ok) {
    throw new PredictionError(
      res.status === 503
        ? "The forecast model is not loaded on the service."
        : "The forecast service returned an error.",
      "Try again in a moment. Nothing you entered was lost.",
    );
  }

  const r = (await res.json()) as ForecastResponse;
  return {
    level: r.level,
    probability: r.probability,
    kind: r.kind,
    horizonProbabilities: r.horizon_probabilities,
    factors: r.factors.map(({ text, direction, weight }) => ({ text, direction, weight })),
    // Older services send no source: their rain was always the seasonal average.
    rainfall: r.rainfall.map((d) => ({ ...d, source: d.source ?? "typical" })),
    floodMonths: r.flood_months,
    notes: r.notes,
    date: r.date,
    districts: r.districts,
    issuedAt: new Date().toISOString(),
    estimated: false,
  };
}

/* ── Local fallback ─────────────────────────────────────────────────── */

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** Rough monsoon shape, 0–1. Peaks in August. */
const SEASON = [0.03, 0.03, 0.04, 0.08, 0.12, 0.35, 0.85, 1, 0.75, 0.25, 0.08, 0.04];

/** Typical district rain in mm/day by month, a coarse national shape. */
const TYPICAL_MM = [0.8, 1.2, 1.3, 0.9, 0.7, 1.4, 3.8, 3.5, 1.6, 0.3, 0.2, 0.5];

const HORIZON_DAYS: Record<Horizon, number> = { "24h": 1, "3d": 3, "7d": 7 };

/**
 * A deliberately simple stand-in: district exposure × season, raised by
 * heavy rain and a longer window. It exists so the page still works without
 * the service, and every answer it gives is labelled "local estimate".
 */
function localPredict(input: PredictionInput): Promise<Prediction> {
  const district = findDistrict(input.province as ProvinceId, input.district);
  const exposure = district?.exposure ?? 0.5;
  const when = new Date(`${input.date}T00:00:00Z`);
  const month = when.getUTCMonth();
  const season = SEASON[month];

  const chance = (h: Horizon) => {
    const days = HORIZON_DAYS[h];
    const base = 0.4 * season * exposure ** 2 * (1 + 0.15 * Math.log(days));
    const p = input.heavyRainNow ? 1 - (1 - base) ** 3 : base;
    return Math.round(Math.min(0.9, p) * 1000) / 10;
  };
  const horizonProbabilities = { "24h": chance("24h"), "3d": chance("3d"), "7d": chance("7d") };
  const probability = horizonProbabilities[input.horizon];

  const rainfall: Prediction["rainfall"] = [];
  for (let k = -6; k <= HORIZON_DAYS[input.horizon]; k++) {
    const d = new Date(when);
    d.setUTCDate(d.getUTCDate() + k);
    rainfall.push({
      day: d.toISOString().slice(0, 10),
      mm: TYPICAL_MM[d.getUTCMonth()],
      ahead: k > 0,
      source: "typical",
    });
  }

  const factors: Factor[] = [
    {
      text: input.heavyRainNow ? "Heavy rain falling in the area now" : "No heavy rain reported right now",
      direction: input.heavyRainNow ? "raises" : "lowers",
      weight: input.heavyRainNow ? 0.9 : 0.3,
    },
    {
      text: `Time of year: ${when.toLocaleDateString("en-GB", { month: "long", timeZone: "UTC" })}`,
      direction: season > 0.3 ? "raises" : "lowers",
      weight: Math.max(0.1, Math.abs(season - 0.3)),
    },
    {
      text: district ? `Low-lying ground beside the ${district.river}` : "Position in the floodplain",
      direction: exposure > 0.6 ? "raises" : "lowers",
      weight: Math.max(0.1, Math.abs(exposure - 0.6) * 2),
    },
  ].sort((a, b) => b.weight - a.weight) as Factor[];

  return new Promise((resolve) =>
    setTimeout(
      () =>
        resolve({
          level: levelFor(probability),
          probability,
          kind: "river",
          horizonProbabilities,
          factors,
          rainfall,
          floodMonths: MONTHS.map((m, i) => ({ month: m, pct: Math.round(SEASON[i] * exposure * 100) / 10 })),
          notes: ["Local estimate: the forecast service is not connected, so this is a rough guide only."],
          date: input.date,
          districts: [input.district],
          issuedAt: new Date().toISOString(),
          estimated: true,
        }),
      400,
    ),
  );
}
