"use client";

import { useEffect, useRef, useState } from "react";
import { Wordmark } from "@/components/chrome/wordmark";
import { FloodLife } from "./flood-life";

/* ──────────────────────────────────────────────────────────────────────
   Flood intro

   Bone screen, then the water comes up and takes the whole viewport, holds
   a beat, and drains away to leave the hero standing. It is the argument
   of the site in two seconds: the water arrives faster than you expect and
   then it is simply there.

   Three strata rise on a stagger — shallow first, deep last — so the flood
   reads as depth rather than as a rectangle sliding up. Each crest is the
   hero's own sine-composed wave path, sampled once at build of the
   component rather than animated per frame: the overlay is on screen for
   two seconds and a rAF loop here would compete with the hero's, which
   owns the page's motion budget.

   The rocks and fish ride inside the deepest stratum, so they rise and
   settle with the water rather than being a separate layer to keep in
   sync. The wordmark does not: it holds still in the centre and fades in
   only once the water is over it, so it reads as the name surfacing rather
   than as a logo bobbing on a wave.

   Rules it has to obey, because an intro is the easiest thing on a site to
   get wrong:

   - It never blocks. Only transform and opacity animate, the overlay is
     `pointer-events: none` for its whole life, and it is removed from the
     DOM when it ends.
   - It is skippable. Any key, click, or scroll ends it immediately.
   - It plays once per page load, not once per navigation. Coming back to
     `/` from the dashboard does not replay it — that is what the module
     flag below is for, and it resets on a real page load exactly as it
     should.
   - Under `prefers-reduced-motion` it does not exist. That is handled in
     CSS, not here, so those users never see even one frame of it.
   - The content underneath is real, rendered, and readable the whole time.
     A crawler or a reader with JS off gets the hero, not a white screen:
     the overlay's own CSS animation ends on `visibility: hidden` whether
     or not this component ever runs.
   ────────────────────────────────────────────────────────────────────── */

/** Survives client-side navigation, resets on a real page load. */
let playedThisLoad = false;

/* Matches the CSS: 3.4s of animation, plus a frame so React removes the
   node after it has finished rather than during the last step.

   Split roughly 0.95s rising, 1.4s standing, 1.05s draining. The stand is
   the longest phase on purpose — a flood is defined by how long the water
   stays, not by how fast it arrived. */
const RUN_MS = 3400;
const TOTAL_MS = RUN_MS + 60;

const W = 1440;
const H = 120;

/* Baseline sits well inside the box: the crest swings +/- 1.42x amplitude
   around it, and anything above 0 would clip flat against the top edge and
   stop reading as water. */
const BASELINE = 58;

/** Sine-composed crest, closed downward. Mirrors the hero's wavePath. */
function crest(amp: number, freq: number, phase: number) {
  const step = 8;
  const points: string[] = [];
  for (let x = 0; x <= W; x += step) {
    const y =
      BASELINE +
      amp * Math.sin(phase + x * freq) +
      amp * 0.42 * Math.sin(phase * 1.7 + x * freq * 2.4);
    points.push(`${x === 0 ? "M" : "L"} ${x} ${y.toFixed(2)}`);
  }
  return `${points.join(" ")} L ${W} ${H} L 0 ${H} Z`;
}

/* Shallow leads, deep follows, so the flood reads as depth rather than as
   one rectangle sliding up. Later strata are painted last and therefore
   sit in front — which is also where the deepest water belongs, lowest on
   screen. Each delay is subtracted from that layer's duration so all three
   finish draining together. */
const STRATA = [
  { fill: "var(--color-river-shallow)", d: crest(30, 0.0075, 0.4), delay: 0, life: false },
  { fill: "var(--color-river)", d: crest(24, 0.0095, 2.3), delay: 95, life: false },
  { fill: "var(--color-river-deep)", d: crest(18, 0.0125, 4.1), delay: 190, life: true },
];

export function FloodIntro() {
  const [done, setDone] = useState(playedThisLoad);
  const timer = useRef<number | undefined>(undefined);

  useEffect(() => {
    if (done) return;

    const end = () => {
      playedThisLoad = true;
      setDone(true);
    };

    timer.current = window.setTimeout(end, TOTAL_MS);

    // Skippable. A reader who has seen it once and is here to work should
    // never have to wait for it.
    window.addEventListener("keydown", end, { once: true });
    window.addEventListener("pointerdown", end, { once: true });
    window.addEventListener("wheel", end, { once: true, passive: true });

    return () => {
      window.clearTimeout(timer.current);
      window.removeEventListener("keydown", end);
      window.removeEventListener("pointerdown", end);
      window.removeEventListener("wheel", end);
    };
  }, [done]);

  if (done) return null;

  return (
    <div className="flood-intro" aria-hidden="true">
      <div className="flood-intro-veil" />

      {STRATA.map((s) => (
        <div
          key={s.fill}
          className="flood-intro-layer"
          style={{
            animationDelay: `${s.delay}ms`,
            animationDuration: `${RUN_MS - s.delay}ms`,
          }}
        >
          {/* Crest sits on top of a solid block, so the fill covers the
              viewport however tall it is without stretching the wave. */}
          <svg
            viewBox={`0 0 ${W} ${H}`}
            preserveAspectRatio="none"
            className="flood-intro-crest"
          >
            <path d={s.d} fill={s.fill} />
          </svg>
          <div className="flood-intro-body" style={{ background: s.fill }}>
            {s.life && <FloodLife />}
          </div>
        </div>
      ))}

      {/* Bone on river-deep clears 9.3:1, so the mark stays legible for the
          whole time it is up. */}
      <div className="flood-intro-mark">
        <Wordmark className="text-bone" />
      </div>
    </div>
  );
}
