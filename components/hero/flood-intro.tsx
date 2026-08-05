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
