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
