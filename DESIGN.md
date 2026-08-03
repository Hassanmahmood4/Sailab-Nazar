# Design

## Visual Theme

**Indus river and gauge board.** The reference object is a painted staff gauge: the striped measuring pole standing in a river, its numbers repainted every season, read against a bleached sky. Ground is bone paper, cooled toward the water hue. Water is river blue, ranged from a shallow sky tone to a deep channel, and that ramp doubles as depth: the further down the page, the deeper the water. Type is signage-grade, set on a visible baseline structure. Surfaces are flat: hairline rules do the work that shadows would.

Light theme, committed. Not a dark control room; this is read in daylight, often outdoors.

## Color Palette

Color strategy: **full palette**, four named roles. River carries the hero. Vermilion is reserved and rationed — it is the only warm colour on the site, so severity cannot be missed.

All values OKLCH. Neutrals are tinted toward the water hue (~240) so nothing reads as pure grey.

| Token | Value | Role |
|---|---|---|
| `--bone` | `oklch(0.963 0.008 240)` | Page ground |
| `--bone-raised` | `oklch(0.985 0.005 240)` | Panels, form fields, result surface |
| `--bone-sunk` | `oklch(0.928 0.013 240)` | Inset wells, table zebra, disabled fields |
| `--ink` | `oklch(0.235 0.032 252)` | Primary text, wordmark, rules at full strength |
| `--ink-soft` | `oklch(0.492 0.036 252)` | Secondary text, labels, axis text |
| `--rule` | `oklch(0.868 0.014 245)` | Hairline borders, gauge ticks |
| `--river` | `oklch(0.662 0.118 244)` | Water fill, primary accent, focus ring |
| `--river-deep` | `oklch(0.372 0.088 250)` | Deep channel, hover on river, mono readouts on bone, footer ground |
| `--river-shallow` | `oklch(0.79 0.088 240)` | Footer sky and far bank; column headings on the footer ground |
| `--river-mid` | `oklch(0.525 0.108 247)` | Near range in the footer scene; hairline rules on a river-deep ground |
| `--river-shade` | `oklch(0.288 0.086 252)` | Text on a river ground, and the scene's silhouettes; `--river-deep` reaches only 2.3:1 on river |
| `--vermilion` | `oklch(0.554 0.192 33)` | Danger, severe risk, destructive |

Risk ramp (ordinal, also differentiated by label and tick count, never hue alone). These appear only as large display type and as UI marks, so the verified target is 3:1 against `--bone-raised`, not 4.5:1:

| Level | Value |
|---|---|
| `--risk-low` | `oklch(0.545 0.088 148)` |
| `--risk-medium` | `oklch(0.645 0.128 78)` |
| `--risk-high` | `oklch(0.630 0.168 45)` |
| `--risk-severe` | `oklch(0.480 0.196 30)` |

Never `#000` or `#fff`. No gradients, no shadows, no glow, no noise.

Every pair above is machine-verified. Any new colour pairing must clear 4.5:1
for text under 24px, 3:1 for large text and UI marks, before it ships.

## Typography

Two families. Both chosen against the reflex list (no Inter, no Fraunces, no IBM Plex, no Space Grotesk).

- **Archivo** (variable, `wght` 100–900 + `wdth` 62–125). A grotesque drawn for signage and high-performance small text. Headlines run at `wdth 118–125` and heavy weight, so display type reads as painted board lettering rather than a magazine cover. Body runs at normal width.
- **Martian Mono** (variable) for every measured value: levels, coordinates, risk scores, mm of rainfall, timestamps. Mono here is not costume; it marks "this is a reading."

Landing (brand): fluid `clamp()` display scale, ratio ≥1.3.
Dashboard (product): fixed rem scale, ratio ~1.2.

Sentence case everywhere. No all-caps, no title case. Mono labels are lowercase.

## Layout

- Full-bleed hero, no container.
- Elsewhere a left-anchored asymmetric grid: content sits in a 12-column field and sections deliberately hang into the margin rather than centering.
- Fluid section rhythm via `clamp()`, varied per section. Tight groupings inside generous separations.
- Radii: 8px controls, 12px cards. Gauge and water elements are square.
- Prose capped at 68ch.

## Components

- **Gauge hero.** SVG staff gauge on the left edge with painted major/minor ticks in metres; two sine-composed wave paths (river over river-deep) whose vertical offset is interpolated toward a mouse-driven target with `requestAnimationFrame`. Waterline label changes state: safe → rising → high risk. Headline sits above maximum water height and is never submerged.
- **Buttons.** Flat, 8px radius, 1px `--ink` border on primary with `--river` fill; hover darkens to `--river-deep`; focus is a 2px offset `--river-deep` ring, never a browser default.
- **Form controls.** One vocabulary across the dashboard: `--bone-raised` field, 1px `--rule` border, 8px radius, 44px min height, label above, error text below in `--vermilion` with an icon.
- **Footer.** A full-bleed river scene the page sinks into, built from the depth ramp as flat planes and never a gradient: `--river-shallow` sky, `--river` far range, `--river-mid` near range, `--river` channel, `--river-deep` near bank. A painted staff gauge stands in the channel — the hero's instrument at rest — with a ferry silhouetted beside it. The closing call to action sits in the sky above the far range, and the wordmark, disclaimer, link columns, and sources sit on the near bank below. Rendered by `app/page.tsx`, not the layout: the footer is the landing page's ending, not site chrome. `/dashboard` has a header and no footer — it is a tool and it stops at the answer. The scene is `aria-hidden` and bottom-anchored (`xMidYMax slice`) so the ranges hold their proportions at every width. Static: the hero owns the page's motion budget. On the `--river-deep` ground only `--bone`, `--river-wash`, and `--river-shallow` clear their targets, so those are the only text colors permitted there.
- **Flood intro.** The site opens on bone, the water takes the viewport in
  about a second, stands for a second and a half, then drains away to leave
  the hero — 3.4s end to end, split 0.95s rising / 1.4s standing / 1.05s
  draining. The stand is the longest phase deliberately: a flood is defined
  by how long the water stays, not by how fast it arrived. Three strata rise on a stagger (shallow, river, deep) so
  it reads as depth rather than a rectangle sliding up; each crest is the
  hero's sine-composed wave path, sampled once rather than animated per
  frame, because the hero owns the page's motion budget. Six rocks and six
  fish ride inside the deepest stratum as flat `--river-shade` and
  `--river-mid` silhouettes, so they rise and settle with the water rather
  than needing to be kept in sync with it. Nothing holds position: the rocks
  roll along the bed and the fish are taken with the current, all downstream.
  Each item loops off one edge and back in off the other, so the water keeps
  carrying debris for as long as it is up rather than emptying out mid-stand;
  every tumble is a multiple of 360° so the loop has no visible seam. This is a flood, not an
  aquarium — a fish swimming calmly across it would contradict the rest of
  the page.
  The wordmark holds still at the centre in `--bone` (9.3:1 on that ground)
  and fades in only once the water is over it, then out before the water
  drains, so it surfaces rather than bobbing on a crest. Driven by CSS so it
  runs before hydration and self-terminates on `visibility: hidden` even if
  the component never mounts. `pointer-events: none` throughout, skippable by
  any key, click, or scroll, once per page load rather than per navigation,
  and absent entirely under `prefers-reduced-motion`.
- **Coverage plot.** All 76 districts drawn at their real headquarters coordinates on an equirectangular projection corrected at the mid latitude, over a graticule of parallels and meridians labelled in mono. Dot area encodes floodplain exposure and carries a size key; the cloud traces the Indus basin without a country outline being drawn. Static SVG, computed on the server — Leaflet stays on `/dashboard`.
- **Explained answer band.** The one full-surface `--river` section on the landing page, carrying the dashboard's level badge and "What drove this" factor list at landing scale, labelled as an example rather than dressed as a live reading. Only `--ink` and `--river-shade` clear 4.5:1 on that ground, so they are the only text colors used outside the panel.
- **Risk badge.** The same plain panel as every other surface — `--bone-raised` ground, 1px `--rule` border — at all four levels. Only the level name and the filled ticks carry the ramp colour; the ground never changes. Level name in Archivo, numeric score in Martian Mono, 1–4 tick indicator so the level survives greyscale. Every ramp colour is verified at 3:1 against `--bone-raised`, which is now literally the ground it sits on. Sub-1% probabilities print as `<1%`: the service clips at 0.4 so no forecast reads as impossible, and rounding would undo it.
- Every interactive element ships default / hover / focus-visible / active / disabled / loading.

## Motion

- Ease-out-quart `cubic-bezier(0.165, 0.84, 0.44, 1)`. No bounce, no elastic.
  One exception: debris carried by the flood intro moves `linear`, because a
  current carries things at constant speed and easing out would read as
  settling — the opposite of being driven away.
- Landing: the flood intro on first load, then one staggered reveal. Nothing else.
- Dashboard: 150–250ms, state only.
- Only `transform` and `opacity` animate. Collapsing regions transition `grid-template-rows`.
- `prefers-reduced-motion: reduce` disables the wave loop and the water rise, freezing the gauge at mid level.
