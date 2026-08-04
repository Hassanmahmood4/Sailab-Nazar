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
