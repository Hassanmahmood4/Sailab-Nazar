# Product

## Register

brand

Primary surface is the landing page, where design carries the argument. `/dashboard` is a **product**-register surface inside the same shell and follows `reference/product.md` rules: fixed rem scale, restrained color, standard affordances.

## Users

Journalists, researchers, and the informed general public across Pakistan, on a mix of desktop and mid-range Android. They arrive after a news cycle ("is another 2022 coming?") or before travel, and they want a defensible answer about one specific district, fast. They are not disaster-management professionals; they will not tolerate jargon, and they will not trust a number with no explanation attached to it.

The job: pick a place, pick a horizon, get a risk level they can quote or act on, and see the reasoning behind it.

## Product Purpose

Sailab Nazar turns river-gauge readings, rainfall, and terrain into a plain-language flood risk forecast for any district in Pakistan, at 24-hour, 3-day, and weekly horizons. Success is a reader who understands *why* the risk is what it is, not just what color the badge is.

## Brand Personality

Measured, weathered, exact. The voice of a gauge reader, not a broadcaster: it states the level and the trend and stops. Urgency comes from precision, never from volume. No exclamation, no alarm language, no reassurance the data does not support.

## Anti-references

- **Generic AI SaaS landing.** No centered hero stack, no three identical icon cards, no gradient blob, no big-number hero metric with supporting stats.
- **Water-app reflex.** The palette is river blue, but not the aquarium kind: no teal-on-navy, no gradient waves, no glassy highlights, no Fraunces/Inter pairing. Water is rendered as flat planes of measured depth, and the blue stays desaturated enough to read as river rather than brand.
- **Government portal.** No dense blue data tables, marquee alerts, or institutional seals.
- **NGO appeal.** No disaster photography of people, no donation framing.
- **Editorial magazine.** No display-serif italic headline, drop caps, or ruled broadsheet columns.

## Design Principles

1. **The interface is an instrument.** A gauge board, not a marketing page. Measurements are shown at their real scale, with units, in mono. If a number appears, it has a source.
2. **The signature interaction must mean something.** The rising water in the hero is a working river gauge whose waterline reads as a real level and a real risk state. Decoration that does not encode data gets cut.
3. **Restraint in surface, commitment in color.** Flat planes, hairline rules, zero shadows. The only drama on the page is river-blue water and the vermilion that appears when risk is severe — the one warm colour on the site, so it cannot be mistaken for decoration.
4. **Explain, then rate.** The risk badge never ships alone. Contributing factors in plain language sit beside it at equal weight.
5. **Legible in sun, on a cheap screen.** Light ground, high contrast, large touch targets, no color-only encoding.

## Accessibility & Inclusion

Target WCAG 2.2 AA. All body and label text meets 4.5:1 on its ground; risk levels are encoded by label, ordinal position, and shape, never by hue alone. `prefers-reduced-motion` disables the hero rise/fall and the wave loop, showing a static mid-level gauge instead. The hero interaction is keyboard-reachable and exposes its state via `aria-live`. The map carries a text summary equivalent so it is not the only path to the answer.
