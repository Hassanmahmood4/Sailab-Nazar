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

const STAGE_COPY: Record<Stage, string> = {
  safe: "current level · safe",
  rising: "current level · rising",
  "high risk": "current level · high risk",
};

const STAGE_COLOR: Record<Stage, string> = {
  safe: "var(--color-river-deep)",
  rising: "var(--color-risk-high)",
  "high risk": "var(--color-vermilion)",
};

/** Sine-composed crest, closed down to the bottom of the box. */
function wavePath(
  w: number,
  h: number,
  top: number,
  phase: number,
  amp: number,
  freq: number,
) {
  const step = 6;
  let d = `M 0 ${(top + amp * Math.sin(phase)).toFixed(2)}`;
  let y = 0;
  for (let x = step; x <= w; x += step) {
    y =
      top +
      amp * Math.sin(phase + x * freq) +
      amp * 0.42 * Math.sin(phase * 1.7 + x * freq * 2.4);
    d += ` L ${x.toFixed(1)} ${y.toFixed(2)}`;
  }
  y =
    top +
    amp * Math.sin(phase + w * freq) +
    amp * 0.42 * Math.sin(phase * 1.7 + w * freq * 2.4);
  return `${d} L ${w.toFixed(1)} ${y.toFixed(2)} L ${w.toFixed(1)} ${h} L 0 ${h} Z`;
}

export function GaugeHero() {
  const frameRef = useRef<HTMLDivElement>(null);
  const copyRef = useRef<HTMLDivElement>(null);
  const backRef = useRef<SVGPathElement>(null);
  const frontRef = useRef<SVGPathElement>(null);
  const crestRef = useRef<SVGPathElement>(null);
  const readoutRef = useRef<HTMLDivElement>(null);
  const metresRef = useRef<HTMLSpanElement>(null);
  const sliderRef = useRef<HTMLDivElement>(null);

  const [size, setSize] = useState({ w: 0, h: 0 });
  const [copyBottom, setCopyBottom] = useState(0);
  const [stage, setStage] = useState<Stage>("safe");
  const [reduced, setReduced] = useState(false);

  const geom = useMemo(
    () => geometryFor(size.h, copyBottom),
    [size.h, copyBottom],
  );
  const geomRef = useRef(geom);
  geomRef.current = geom;

  const level = useRef(0.14);
  const target = useRef(0.14);
  const dwell = useRef(0);
  const inside = useRef(false);
  const phase = useRef(0);
  const ariaAt = useRef(0);

  const stageOf = useCallback((v: number): Stage => {
    if (v >= geomRef.current.danger) return "high risk";
    if (v >= geomRef.current.rising) return "rising";
    return "safe";
  }, []);

  /* Reduced motion: freeze mid-gauge, skip every animation. */
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const apply = () => setReduced(mq.matches);
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, []);

  /* Measure the frame and the copy block. Gauge marks are drawn in real
     pixels, never stretched, and the ceiling follows the copy. */
  useEffect(() => {
    const frame = frameRef.current;
    const copy = copyRef.current;
    if (!frame || !copy) return;

    const read = () => {
      setSize({
        w: Math.round(frame.clientWidth),
        h: Math.round(frame.clientHeight),
      });
      setCopyBottom(Math.round(copy.offsetTop + copy.offsetHeight));
    };

    read();
    const ro = new ResizeObserver(read);
    ro.observe(frame);
    ro.observe(copy);
    return () => ro.disconnect();
  }, []);

  const paint = useCallback((w: number, h: number) => {
    const top = h * (1 - level.current);
    const amp = Math.min(11, Math.max(5, h * 0.014));
    const freq = (Math.PI * 2) / Math.max(320, w * 0.62);

    backRef.current?.setAttribute(
      "d",
      wavePath(w, h, top + amp * 1.5, phase.current * 0.62 + 2.1, amp * 0.8, freq * 1.35),
    );
    const front = wavePath(w, h, top, phase.current, amp, freq);
    frontRef.current?.setAttribute("d", front);
    crestRef.current?.setAttribute("d", front);

    if (readoutRef.current) {
      readoutRef.current.style.transform = `translate3d(0, ${top.toFixed(1)}px, 0)`;
    }
    if (metresRef.current) {
      metresRef.current.textContent = (level.current * GAUGE_MAX_M).toFixed(1);
    }
  }, []);

  /* Animation loop. */
  useEffect(() => {
    const { w, h } = size;
    if (!w || !h) return;

    if (reduced) {
      level.current = (geom.rising + geom.danger) / 2;
      target.current = level.current;
      setStage("rising");
      paint(w, h);
      return;
    }

    if (target.current < geom.resting) target.current = geom.resting;

    let raf = 0;
    let last = performance.now();

    const tick = (now: number) => {
      const dt = Math.min(64, now - last);
      last = now;
      const g = geomRef.current;

      dwell.current = inside.current
        ? Math.min(1, dwell.current + dt / 2600)
        : Math.max(0, dwell.current - dt / 900);

      const want = Math.min(
        g.ceiling,
        target.current + (inside.current ? dwell.current * DWELL_GAIN : 0),
      );

      // Exponential ease-out, frame-rate independent. Recedes slower than
      // it rises, the way a river does.
      const k = 1 - Math.exp((-dt / 1000) * (inside.current ? 5.2 : 2.8));
      level.current += (want - level.current) * k;

      phase.current += dt * 0.0011;
      paint(w, h);

      const next = stageOf(level.current);
      setStage((prev) => (prev === next ? prev : next));

      // Keep assistive tech in step without re-rendering the plate.
      if (now - ariaAt.current > 220 && sliderRef.current) {
        ariaAt.current = now;
        const m = (level.current * GAUGE_MAX_M).toFixed(1);
        sliderRef.current.setAttribute("aria-valuenow", m);
        sliderRef.current.setAttribute("aria-valuetext", `${m} metres, ${next}`);
      }

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [size, reduced, paint, stageOf, geom.rising, geom.danger, geom.resting]);

  const onPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (reduced || e.pointerType === "touch") return;
    const rect = e.currentTarget.getBoundingClientRect();
    const fromBottom = 1 - (e.clientY - rect.top) / rect.height;
    const g = geomRef.current;
    inside.current = true;
    target.current = Math.min(g.ceiling, Math.max(g.resting, fromBottom * 0.94));
  };

  const onLeave = () => {
    inside.current = false;
    target.current = geomRef.current.resting;
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (reduced) return;
    const g = geomRef.current;
    const step: Record<string, number> = {
      ArrowUp: 0.05,
      ArrowRight: 0.05,
      ArrowDown: -0.05,
      ArrowLeft: -0.05,
      PageUp: 0.15,
      PageDown: -0.15,
    };
    if (e.key in step) {
      e.preventDefault();
      inside.current = false;
      dwell.current = 0;
      target.current = Math.min(
        g.ceiling,
        Math.max(0.03, target.current + step[e.key]),
      );
    } else if (e.key === "Home") {
      e.preventDefault();
      target.current = g.resting;
    } else if (e.key === "End") {
      e.preventDefault();
      target.current = g.ceiling;
    }
  };

  const { w, h } = size;
  const yOf = (frac: number) => h * (1 - frac);
  const wide = w > 760;
  const staffX = wide ? 40 : 14;
  const staffW = wide ? 30 : 22;
  const copyInset = wide ? staffX + staffW + 44 : undefined;
  const metres = Array.from({ length: GAUGE_MAX_M + 1 }, (_, i) => i);

  return (
    <section className="relative border-b border-ink" aria-labelledby="hero-heading">
      <div
        ref={frameRef}
        className="relative h-[min(860px,88dvh)] min-h-[600px] w-full overflow-hidden bg-bone"
        onPointerMove={onPointerMove}
        onPointerLeave={onLeave}
      >
        {/* ── Gauge plate ───────────────────────────────────────────── */}
        {w > 0 && h > 0 && (
          <svg
            className="absolute inset-0 h-full w-full"
            width={w}
            height={h}
            viewBox={`0 0 ${w} ${h}`}
            aria-hidden="true"
          >
            {/* Thresholds. The water is measured against these, which is
                what stops the interaction being decoration. */}
            {(
              [
                [geom.rising, "rising", false],
                [geom.danger, "flood stage", true],
              ] as const
            ).map(([frac, text, danger]) => (
              <g key={text}>
                <line
                  x1={0}
                  x2={w}
                  y1={yOf(frac)}
                  y2={yOf(frac)}
                  stroke={danger ? "var(--color-vermilion)" : "var(--color-rule-strong)"}
                  strokeWidth={1}
                  strokeDasharray="3 5"
                  opacity={danger ? 0.8 : 1}
                />
                <text
                  x={w - 16}
                  y={yOf(frac) - 8}
                  textAnchor="end"
                  className="readout"
                  fontSize={11}
                  fill={danger ? "var(--color-vermilion)" : "var(--color-ink-soft)"}
                >
                  {text}
                </text>
              </g>
            ))}

            {/* Painted staff: river bands on alternating metres. */}
            <g>
              <rect
                x={staffX}
                y={0}
                width={staffW}
                height={h}
                fill="var(--color-bone-raised)"
                stroke="var(--color-ink)"
                strokeWidth={1}
              />
              {metres.slice(0, -1).map((m) =>
                m % 2 === 0 ? (
                  <rect
                    key={m}
                    x={staffX + 1}
                    y={yOf((m + 1) / GAUGE_MAX_M)}
                    width={staffW - 2}
                    height={h / GAUGE_MAX_M}
                    fill="var(--color-river-wash)"
                  />
                ) : null,
              )}
              {metres.map((m) => (
                <g key={`t${m}`}>
                  <line
                    x1={staffX}
                    x2={staffX + staffW}
                    y1={yOf(m / GAUGE_MAX_M)}
                    y2={yOf(m / GAUGE_MAX_M)}
                    stroke="var(--color-ink)"
                    strokeWidth={1}
                  />
                  {m < GAUGE_MAX_M && (
                    <line
                      x1={staffX + staffW - 10}
                      x2={staffX + staffW}
                      y1={yOf((m + 0.5) / GAUGE_MAX_M)}
                      y2={yOf((m + 0.5) / GAUGE_MAX_M)}
                      stroke="var(--color-ink-soft)"
                      strokeWidth={1}
                    />
                  )}
                  {m > 0 && wide && (
                    <text
                      x={staffX + staffW + 8}
                      y={yOf(m / GAUGE_MAX_M) + 4}
                  className="readout"
                      fontSize={10}
                      fill="var(--color-ink-soft)"
                    >
                      {m}
                    </text>
                  )}
                </g>
              ))}
            </g>

            {/* Water. Deep band behind, river in front, darker crest line.
                Opaque, so the staff genuinely submerges. */}
            <path ref={backRef} fill="var(--color-river-deep)" opacity={0.32} />
            <path ref={frontRef} fill="var(--color-river)" />
            <path
              ref={crestRef}
              fill="none"
              stroke="var(--color-river-deep)"
              strokeWidth={1.5}
            />
          </svg>
        )}

        {/* ── Reading, pinned to the crest beside the staff ───────────── */}
        <div
          ref={readoutRef}
          className="pointer-events-none absolute top-0 left-0 w-full will-change-transform"
        >
          <div
            className="absolute flex -translate-y-[calc(100%+10px)] items-baseline gap-2 border-b-2 pr-2 pb-1"
            style={{ left: (staffX || 14) + (staffW || 22) + 8, borderColor: STAGE_COLOR[stage] }}
          >
            <span className="readout text-[1.375rem] leading-none font-medium">
              <span ref={metresRef}>1.4</span>
              <span className="text-[0.75rem] text-ink-soft"> m</span>
            </span>
            <span
              className="readout text-[0.6875rem]"
              style={{ color: STAGE_COLOR[stage] }}
            >
              {STAGE_COPY[stage]}
            </span>
          </div>
        </div>

        {/* ── Copy. The ceiling is derived from this block's height, so it
               is never submerged. ──────────────────────────────────────── */}
        <div
          ref={copyRef}
          className="pointer-events-none absolute inset-x-0 top-0 px-5 pt-[clamp(2rem,6vh,4.5rem)] sm:px-8"
          style={{ paddingLeft: copyInset }}
        >
          <p className="mark reveal" style={{ ["--reveal-delay" as string]: "0ms" }}>
            district-level forecast · pakistan
          </p>
          <h1
            id="hero-heading"
            className="display reveal mt-4 max-w-[24ch] text-[clamp(2.125rem,5.4vw,4.25rem)] font-extrabold"
            style={{ ["--reveal-delay" as string]: "70ms" }}
          >
            Floods arrive on a schedule. Almost nobody is told what it is.
          </h1>
          <p
            className="reveal mt-5 max-w-[52ch] text-[clamp(0.9375rem,1.15vw,1.0625rem)] leading-relaxed text-ink-soft"
            style={{ ["--reveal-delay" as string]: "150ms" }}
          >
            Sailab Nazar learned from eleven years of satellite flood maps,
            rainfall and disaster records to give the chance of flooding for
            any district in Pakistan, from 24 hours to a week ahead.
          </p>
        </div>

        {/* ── Action. Sits below the ceiling on purpose: at high water the
               buttons stand in the river. Ink fill keeps them legible on
               both bone and river. ───────────────────────────────────────── */}
        <div
          className="reveal absolute inset-x-0 bottom-0 flex flex-wrap items-end justify-between gap-4 px-5 pb-[clamp(1.5rem,4vh,2.75rem)] sm:px-8"
          style={{ ["--reveal-delay" as string]: "230ms", paddingLeft: copyInset }}
        >
          <div className="flex flex-wrap items-center gap-3">
            <Link
              href="/dashboard"
              className="rounded-[8px] border border-ink bg-ink px-5 py-2.5 text-[0.9375rem] font-semibold text-bone transition-colors duration-150 ease-[var(--ease-out-quart)] hover:bg-bone hover:text-ink"
            >
              Check flood risk
            </Link>
            <Link
              href="#how-it-works"
              className="rounded-[8px] border border-ink bg-bone-raised px-5 py-2.5 text-[0.9375rem] font-medium text-ink transition-colors duration-150 hover:bg-ink hover:text-bone"
            >
              How it works
            </Link>
          </div>

          {/* Crosses the waterline as the water rises, so it must clear
              4.5:1 on both bone and river. */}
          <p className="readout hidden text-[0.6875rem] text-river-shade md:block">
            {reduced
              ? "reduced motion · gauge held at mid stage"
              : "move across the plate to raise the water"}
          </p>
        </div>

        {/* ── Keyboard control for the gauge ─────────────────────────── */}
        <div
          ref={sliderRef}
          role="slider"
          tabIndex={0}
          aria-label="River stage demonstration gauge"
          aria-valuemin={0}
          aria-valuemax={GAUGE_MAX_M}
          aria-valuenow={1.4}
          aria-valuetext="1.4 metres, safe"
          aria-readonly={reduced}
          onKeyDown={onKeyDown}
          onFocus={() => {
            inside.current = false;
          }}
          className="pointer-events-none absolute inset-0 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-river-deep"
        />

        <p aria-live="polite" className="sr-only">
          River stage {stage}.
        </p>
      </div>
    </section>
  );
}
