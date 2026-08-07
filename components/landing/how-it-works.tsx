/**
 * Pipeline. Three inputs on one baseline, then the output, which gets its
 * own full-width treatment so the sequence reads as convergence rather than
 * as four identical cards.
 */

const INPUTS = [
  {
    n: "01",
    title: "River stage",
    body: "Gauge readings from the Indus system barrages at Tarbela, Chashma, Taunsa, Guddu, Sukkur, and Kotri, plus the tributaries feeding each one.",
    cadence: "every 3 hours",
  },
  {
    n: "02",
    title: "Rainfall",
    body: "Seven days of observed rain for the district and its upstream catchment, joined to the forecast window you ask for.",
    cadence: "daily, 6-hourly during monsoon",
  },
  {
    n: "03",
    title: "Terrain",
    body: "Elevation, distance to the nearest channel, soil saturation, and where water actually stood in previous events.",
    cadence: "static, revised yearly",
  },
];

export function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="scroll-mt-16 border-b border-rule px-5 py-[clamp(4rem,9vw,7.5rem)] sm:px-8"
    >
      <div className="mx-auto max-w-[1400px]">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <h2 className="display max-w-[16ch] text-[clamp(1.875rem,3.4vw,3rem)] font-extrabold">
            Three readings in, one answer out.
          </h2>
          <p className="mark max-w-[30ch]">
            no single input decides the result. the model weights them against
            each other for the district you pick.
          </p>
        </div>

        <ol className="mt-14 grid gap-x-10 gap-y-12 border-t border-ink pt-0 md:grid-cols-3">
          {INPUTS.map((step) => (
            <li key={step.n} className="relative pt-7 md:pt-8">
              <span
                className="readout absolute -top-[0.6rem] left-0 bg-bone pr-3 text-[0.75rem] text-ink-soft"
                aria-hidden="true"
              >
                {step.n}
              </span>
              <h3 className="text-[1.25rem] font-bold tracking-tight">
                {step.title}
              </h3>
              <p className="mt-3 max-w-[38ch] text-[0.9375rem] leading-relaxed text-ink-soft">
                {step.body}
              </p>
              <p className="mark mt-4">{step.cadence}</p>
            </li>
          ))}
        </ol>

        {/* The convergence step. Deliberately not shaped like the three
            above: it is the output, not another input. */}
        <div className="mt-14 border border-ink bg-bone-raised">
          <div className="grid gap-x-12 gap-y-8 p-6 sm:p-10 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <span className="readout text-[0.75rem] text-ink-soft">04</span>
              <h3 className="mt-2 text-[1.5rem] font-bold tracking-tight">
                Risk level, with its reasons attached
              </h3>
              <p className="mt-4 max-w-[44ch] text-[0.9375rem] leading-relaxed text-ink-soft">
                A gradient-boosted model returns the probability that the
                district crosses flood stage inside your horizon. That
                probability becomes a level, and the inputs that pushed it
                there become the plain-language lines shown next to it.
              </p>
            </div>

            <div className="lg:col-span-6 lg:col-start-7">
              <table className="w-full text-left">
                <caption className="mark pb-3 text-left">
                  how a probability becomes a level
                </caption>
                <thead>
                  <tr className="border-y border-rule">
                    <th className="mark py-2.5 font-normal">level</th>
                    <th className="mark py-2.5 font-normal">probability</th>
                    <th className="mark py-2.5 font-normal">what it means</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ["Low", "under 20%", "No action needed", "--color-risk-low"],
                    ["Medium", "20 to 45%", "Watch the forecast", "--color-risk-medium"],
                    ["High", "45 to 70%", "Prepare to move", "--color-risk-high"],
                    ["Severe", "over 70%", "Move now", "--color-risk-severe"],
                  ].map(([level, prob, meaning, token]) => (
                    <tr key={level} className="border-b border-rule">
                      <td className="py-3 text-[0.875rem] font-semibold">
                        <span className="flex items-center gap-2.5">
                          <span
                            aria-hidden="true"
                            className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                            style={{ background: `var(${token})` }}
                          />
                          {level}
                        </span>
                      </td>
                      <td className="readout py-3 text-[0.8125rem] text-ink-soft">
                        {prob}
                      </td>
                      <td className="py-3 text-[0.875rem] text-ink-soft">
                        {meaning}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
