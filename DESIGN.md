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
