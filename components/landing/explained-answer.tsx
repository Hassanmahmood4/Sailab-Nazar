import Link from "next/link";

/**
 * Explain, then rate. The one section where colour takes the whole
 * surface, because this is the argument the product turns on: the level
 * never ships alone, and the reasons sit beside it at equal weight.
 *
 * The panel is the dashboard's "What drove this" component shown at
 * landing scale, and it is labelled as an example rather than dressed up
 * as a live reading — if a number appears on this site, it has a source.
 *
 * On the --river ground only --ink and --river-shade clear 4.5:1, so
 * those are the only two text colours used outside the panel.
 */

type Factor = {
  text: string;
  direction: "raises" | "lowers";
  weight: number;
};

/* The trained model's own answer for Dadu, 20 August, the next 3 days,
   heavy rain falling — as POST /forecast returns it, weights included. */
const FACTORS: Factor[] = [
  { text: "Satellites saw Dadu flooded in 15% of August weeks, 2015–2025", direction: "raises", weight: 1 },
  { text: "Time of year: August", direction: "raises", weight: 0.89 },
  { text: "Heavy rain falling in the area now", direction: "raises", weight: 0.74 },
  { text: "Where the district lies and its size", direction: "lowers", weight: 0.34 },
];

/* Matches the dashboard: a bar that raises risk takes the level's colour —
   Severe here — and a counterweight is drawn neutral so it stays legible at
   every level. See components/dashboard/risk-result.tsx. */
function FactorRow({ factor }: { factor: Factor }) {
  const raises = factor.direction === "raises";
  const color = raises ? "var(--color-risk-severe)" : "var(--color-ink-soft)";

  return (
    <li className="flex items-start gap-3.5 border-b border-rule px-5 py-4 last:border-b-0">
      <span aria-hidden="true" className="mt-[0.3rem] shrink-0" style={{ color }}>
        <svg width="11" height="11" viewBox="0 0 11 11">
          <path d={raises ? "M5.5 1 10 9H1z" : "M5.5 10 1 2h9z"} fill="currentColor" />
        </svg>
      </span>

      <div className="min-w-0 flex-1">
        <p className="text-[0.9375rem] leading-snug">{factor.text}</p>
        <div className="mt-2 flex items-center gap-3">
          <div className="h-1 flex-1 rounded-[2px] bg-bone-sunk">
            <div
              className="h-full rounded-[2px]"
              style={{ width: `${Math.round(factor.weight * 100)}%`, background: color }}
            />
          </div>
          <span className="mark shrink-0">
            {raises ? "raises risk" : "lowers risk"}
          </span>
        </div>
      </div>
    </li>
  );
}

export function ExplainedAnswer() {
  return (
    <section
      id="explained"
      className="scroll-mt-16 bg-river px-5 py-[clamp(4rem,9vw,7.5rem)] sm:px-8"
    >
      <div className="mx-auto grid max-w-[1400px] items-start gap-x-12 gap-y-12 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <h2 className="display text-[clamp(1.875rem,3.4vw,3rem)] font-extrabold text-ink">
            A level you can argue with.
          </h2>

          <p className="mt-5 max-w-[42ch] leading-relaxed text-river-shade">
            Every answer arrives with the reasons that produced it, ordered by
            how much each one moved the result and written in plain language.
            Nothing is phrased as model internals: a reason is the season, the
            rain, or how often the district has flooded before.
          </p>

          <p className="mt-4 max-w-[42ch] leading-relaxed text-river-shade">
            It means you can check the reasoning against what you already know
            about the district, and quote the basis for the number rather than
            the number alone.
          </p>

          <dl className="mt-9 border-t border-river-shade/35">
            {[
              ["Ordered by influence", "The strongest driver is first, with a bar for its relative weight."],
              ["Both directions", "Whatever is holding the risk down is listed too, not just what pushes it up."],
              ["Never hue alone", "Direction is carried by an arrow and a written label as well as colour."],
            ].map(([term, detail]) => (
              <div key={term} className="border-b border-river-shade/35 py-4">
                <dt className="text-[0.9375rem] font-semibold text-ink">{term}</dt>
                <dd className="mt-1 max-w-[44ch] text-[0.875rem] leading-relaxed text-river-shade">
                  {detail}
                </dd>
              </div>
            ))}
          </dl>

          <Link
            href="/dashboard"
            className="mt-9 inline-block rounded-[8px] border border-ink bg-ink px-6 py-3 text-[1rem] font-semibold text-bone transition-colors duration-150 ease-[var(--ease-out-quart)] hover:bg-bone hover:text-ink"
          >
            Check flood risk
          </Link>
        </div>

        {/* ── Worked example ────────────────────────────────────────── */}
        <div className="lg:col-span-6 lg:col-start-7">
          <div className="border border-ink bg-bone-raised">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-rule px-5 py-4">
              <div>
                <h3 className="display text-[1.375rem] font-extrabold">Dadu</h3>
                <p className="mt-0.5 text-[0.8125rem] text-ink-soft">
                  Sindh · 20 August · the next 3 days · heavy rain
                </p>
              </div>
              <p className="mark text-right">
                example date
                <br />
                the trained model&apos;s answer
              </p>
            </div>

            {/* Level. Ticks repeat the ordinal position so it survives
                greyscale, matching the dashboard badge. */}
            <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-rule px-5 py-5">
              <div className="flex items-baseline gap-3">
                <span
                  className="display text-[clamp(1.75rem,4vw,2.5rem)] font-extrabold"
                  style={{ color: "var(--color-risk-severe)" }}
                >
                  Severe
                </span>
                <span className="flex gap-1" aria-hidden="true">
                  {[0, 1, 2, 3].map((i) => (
                    <span
                      key={i}
                      className="block h-4 w-1.5 rounded-[1px]"
                      style={{
                        background:
                          i < 4 ? "var(--color-risk-severe)" : "var(--color-rule)",
                      }}
                    />
                  ))}
                </span>
              </div>
              <p className="readout text-[0.875rem] text-ink-soft">
                <span className="text-[1.125rem] text-ink">45%</span> chance of
                flooding · river and plains
              </p>
            </div>

            <div className="border-b border-rule px-5 py-4">
              <h4 className="text-[0.9375rem] font-bold tracking-tight">
                What drove this
              </h4>
              <p className="mark mt-1">ordered by influence on the result</p>
            </div>

            <ul>
              {FACTORS.map((f) => (
                <FactorRow key={f.text} factor={f} />
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}
