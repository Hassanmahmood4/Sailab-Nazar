"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

/* ──────────────────────────────────────────────────────────────────────
   Gauge hero

   The hero is a working staff gauge. Hero height maps to a 0–10 m river
   stage. A painted, banded staff stands at the left edge; two dashed
   threshold lines mark where this district starts rising and where it
   floods. River-ochre water fills from the bottom.

   Pointer Y sets a target stage; dwelling inside adds to it, so the water
   keeps climbing the longer you hold it high. The stage eases toward the
   target every frame and never jumps. The reading pinned to the waterline
   changes state as it crosses each threshold.

   The ceiling is measured, not guessed: it is derived from the height of
   the headline block, so the copy is guaranteed dry on any viewport. The
   buttons sit lower on purpose and do get submerged, which is the point.

   prefers-reduced-motion: no waves, no rise, no fall. Frozen mid-stage,
   pointer input ignored.
   ────────────────────────────────────────────────────────────────────── */

const GAUGE_MAX_M = 10;
const DWELL_GAIN = 0.12;

type Geometry = {
  resting: number;
  rising: number;
  danger: number;
  ceiling: number;
};

/** Water may reach the copy block's bottom edge, less a 28px air gap. */
function geometryFor(heroH: number, copyBottom: number): Geometry {
  const ceiling = Math.min(
    0.6,
    Math.max(0.26, 1 - (copyBottom + 28) / Math.max(1, heroH)),
  );
  return {
    ceiling,
    danger: ceiling * 0.82,
    rising: ceiling * 0.5,
    resting: Math.min(0.16, ceiling * 0.3),
  };
}

type Stage = "safe" | "rising" | "high risk";
