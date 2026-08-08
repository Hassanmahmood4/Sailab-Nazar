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

const FACTORS: Factor[] = [
  {
    text: "The Indus at Sukkur is 0.7 m below flood stage and rising through the week",
    direction: "raises",
    weight: 0.86,
  },
  {
    text: "142 mm of rain fell on the upstream catchment in the past seven days",
    direction: "raises",
    weight: 0.64,
  },
  {
    text: "Most of the district lies under 30 m elevation, within 12 km of the channel",
    direction: "raises",
    weight: 0.41,
  },
  {
    text: "Manchar Lake is still 1.4 m below the level it held in August 2022",
    direction: "lowers",
    weight: 0.27,
  },
];

/* Matches the dashboard: a bar that raises risk takes the level's colour —
   High here — and a counterweight is drawn neutral so it stays legible at
   every level. See components/dashboard/risk-result.tsx. */
function FactorRow({ factor }: { factor: Factor }) {
  const raises = factor.direction === "raises";
  const color = raises ? "var(--color-risk-high)" : "var(--color-ink-soft)";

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
            Every forecast arrives with the readings that produced it, ordered
            by how much each one moved the result and written in plain language.
            Nothing is phrased as model internals: a factor is a river level, a
            rainfall total, or a fact about the ground.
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
                  Sindh · Indus and Manchar · the next 3 days
                </p>
              </div>
              <p className="mark text-right">
                illustrative example
                <br />
                not a live reading
              </p>
            </div>

            {/* Level. Ticks repeat the ordinal position so it survives
                greyscale, matching the dashboard badge. */}
            <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-rule px-5 py-5">
              <div className="flex items-baseline gap-3">
                <span
                  className="display text-[clamp(1.75rem,4vw,2.5rem)] font-extrabold"
                  style={{ color: "var(--color-risk-high)" }}
                >
                  High
                </span>
                <span className="flex gap-1" aria-hidden="true">
                  {[0, 1, 2, 3].map((i) => (
                    <span
                      key={i}
                      className="block h-4 w-1.5 rounded-[1px]"
                      style={{
                        background:
                          i < 3 ? "var(--color-risk-high)" : "var(--color-rule)",
                      }}
                    />
                  ))}
                </span>
              </div>
              <p className="readout text-[0.875rem] text-ink-soft">
                <span className="text-[1.125rem] text-ink">58%</span> chance of
                crossing flood stage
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
