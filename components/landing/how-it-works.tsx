/**
 * Pipeline. The three records the models learned from, on one baseline,
 * then the output, which gets its own full-width treatment so the sequence
 * reads as convergence rather than as four identical cards.
 */

const INPUTS = [
  {
    n: "01",
    title: "Satellite flood maps",
    body: "Copernicus Global Flood Monitoring: every Sentinel-1 radar pass over Pakistan since 2015, about 74,000 scenes, reduced to how much of each district stood under water that day.",
    cadence: "2015–2025 · teaches the river and plains model",
  },
  {
    n: "02",
    title: "Rainfall",
    body: "CHIRPS v3 daily rainfall on a 5 km grid, averaged over each district. It marks heavy-rain days (20 mm or more) and gives the typical rain for any district and date.",
    cadence: "daily · 2015–2025",
  },
  {
    n: "03",
    title: "Disaster records",
    body: "EM-DAT, the international disaster database: 73 flood and wet-landslide disasters since 2001, naming 117 districts. It covers what radar cannot see — flash floods in valleys and water in city streets.",
    cadence: "2001–2025 · teaches the flash and city model",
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
            Three records in, one answer out.
          </h2>
          <p className="mark max-w-[30ch]">
            you give it a district, a date, a window and whether heavy rain is
            falling. eleven years of what actually happened does the rest.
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
                Two models answer at once. Gradient-boosted trees, trained on
                the satellite record, give the chance of river and plains
                flooding; a logistic regression, trained on disaster records,
                gives the chance of flash and city flooding. The higher of the
                two becomes the level, and the reasons that moved it are
                written out beside it.
              </p>
              <p className="mt-3 max-w-[44ch] text-[0.875rem] leading-relaxed text-ink-soft">
                Tested on 2024 and 2025, years it never saw; checked against
                the TU Wien map of the 2022 flood and NDMA&apos;s district
                records. Floods are rare, so the cut-offs sit low.
              </p>
            </div>

            <div className="lg:col-span-6 lg:col-start-7">
              <table className="w-full text-left">
                <caption className="mark pb-3 text-left">
                  how a chance becomes a level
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
                    ["Low", "under 5%", "No action needed", "--color-risk-low"],
                    ["Medium", "5 to 15%", "Watch the forecast", "--color-risk-medium"],
                    ["High", "15 to 35%", "Prepare to move", "--color-risk-high"],
                    ["Severe", "35% and over", "Move now", "--color-risk-severe"],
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
