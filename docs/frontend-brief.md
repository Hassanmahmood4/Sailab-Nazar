# Sailab Nazar — Frontend Build Instructions

Water-themed full-stack flood risk prediction app for Pakistan. This document specifies the design system, hero interaction, page structure, and build order for the frontend.

## 1. Design tokens

**Color palette**
- Background (deep water): `#0A1A22`
- Rising water / primary accent: `#1B7A8C`
- Foam / light text on dark: `#E8F4F1`
- Alert / risk indicator: `#D98E3F`
- Muted slate (secondary text, borders): `#3D5A66`
- Danger / high risk: `#C1440E`

**Typography**
- Display / headline: Fraunces (serif, has an organic, slightly wet-looking weight) — used sparingly, large sizes only
- Body / UI: Inter
- Data readouts (river levels, coordinates, risk scores): JetBrains Mono — signals "real measured data," not decoration

**Layout**
- Full-bleed hero section
- Sentence case everywhere, no title case, no all-caps
- Flat surfaces only — no gradients, drop shadows, glow, or noise textures
- Border radius: 8px for controls, 12px for cards

## 2. Hero section — signature interaction

This is the one memorable element of the page. Everything else should stay quiet and disciplined around it.

**Behavior**
- At rest, an SVG/canvas water fill sits low across the bottom of the hero, gently animating (slow wave motion, calm).
- As the user moves their mouse across the hero, the water rises toward the cursor position — higher water level the closer/longer the cursor hovers.
- The rising water is tied to real product meaning, not just decoration. As it rises, overlay text near the waterline changes state, e.g.:
  - Low level: "current level — safe"
  - Mid level: "rising"
  - High level (mouse held near top): "high risk"
- When the mouse leaves the hero, the water recedes back to its resting level with an eased transition. Respect `prefers-reduced-motion` — if set, skip the rise/fall animation and show a static mid-level state instead.
- Headline sits above the water line and never gets submerged.

**Technical notes**
- Implement with an SVG wave path whose vertical offset is driven by mouse Y position (or distance from a hover target), using `requestAnimationFrame` for smooth interpolation — don't jump directly to the target level.
- Wave crest should use a simple sine-based path animation, not a static rectangle, so it reads as water rather than a progress bar.
- Keep the interaction contained to the hero section only — it should not affect scroll or other sections.

## 3. Page structure
