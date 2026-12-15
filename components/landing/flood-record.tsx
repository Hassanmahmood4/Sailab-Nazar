/**
 * The record. A ruled ledger of the last three major flood years, not a
 * stat-card grid. 2022 gets the emphasis band because it is the reference
 * event everything downstream is calibrated against.
 */

type Entry = {
  year: string;
  headline: string;
  figures: { value: string; unit: string; label: string }[];
  note: string;
  emphasis?: boolean;
  provisional?: boolean;
};

const RECORD: Entry[] = [
  {
    year: "2010",
    headline: "The Indus overtopped along its entire length",
    figures: [
      { value: "20", unit: " million", label: "people affected" },
      { value: "1,985", unit: "", label: "deaths" },
      { value: "78", unit: "", label: "districts hit" },
    ],
    note: "A single monsoon system stalled over the upper catchment and moved down-country for six weeks.",
  },
  {
    year: "2022",
    headline: "A third of the country was under water",
    figures: [
      { value: "33", unit: " million", label: "people affected" },
      { value: "1,739", unit: "", label: "deaths" },
      { value: "94", unit: "", label: "districts declared calamity-hit" },
    ],
    note: "Sindh and Balochistan received five to six times their thirty-year August average. Damage and loss was assessed at about $30 billion.",
    emphasis: true,
  },
  {
    year: "2025",
    headline: "Punjab saw its worst river flooding since 1988",
    figures: [
      { value: "2", unit: " million", label: "people displaced" },
      { value: "1,000", unit: "+", label: "deaths nationwide" },
      { value: "3", unit: "", label: "rivers in high flood at once" },
    ],
    note: "The Ravi, Chenab, and Sutlej peaked within days of each other. Evacuation notice in the worst-hit tehsils ran to hours, not days.",
    provisional: true,
  },
];

export function FloodRecord() {
  return (
    <section
      id="the-record"
      className="scroll-mt-16 border-b border-rule px-5 py-[clamp(4rem,9vw,7.5rem)] sm:px-8"
    >
      <div className="mx-auto grid max-w-[1400px] gap-x-12 gap-y-12 lg:grid-cols-12">
        <div className="lg:col-span-4">
          <h2 className="display text-[clamp(1.875rem,3.4vw,3rem)] font-extrabold">
            The water is measured. The warning is not.
          </h2>
          <p className="mt-5 max-w-[42ch] leading-relaxed text-ink-soft">
            Satellites have mapped every flood in Pakistan since 2015, rainfall
            is recorded daily on a 5 km grid, and every flood disaster is on
            record. The data exists. What has been missing is the last step:
            turning it into an answer for one specific district, early enough
            to matter.
          </p>
          <p className="mark mt-6">
            figures as reported by ndma and un ocha
          </p>
        </div>

        <div className="lg:col-span-7 lg:col-start-6">
          <ol className="border-t border-ink">
            {RECORD.map((entry) => (
              <li
                key={entry.year}
                className={`border-b border-rule px-4 py-7 sm:px-6 ${
                  entry.emphasis ? "bg-river-wash" : ""
                }`}
              >
                <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
                  <span className="display-wide readout text-[clamp(2rem,4vw,2.75rem)] leading-none font-bold">
                    {entry.year}
                  </span>
                  <h3 className="text-[0.9375rem] font-semibold">
                    {entry.headline}
                  </h3>
                  {entry.provisional && (
                    <span className="mark rounded-[4px] border border-rule-strong px-1.5 py-0.5">
                      provisional
                    </span>
                  )}
                </div>

                <dl className="mt-5 flex flex-wrap gap-x-10 gap-y-4">
                  {entry.figures.map((f) => (
                    <div key={f.label} className="flex flex-col-reverse">
                      <dt className="mark mt-1.5">{f.label}</dt>
                      <dd className="readout text-[1.5rem] leading-none font-medium tracking-tight">
                        {f.value}
                        <span className="text-[0.8125rem] text-ink-soft">
                          {f.unit}
                        </span>
                      </dd>
                    </div>
                  ))}
                </dl>

                <p className="mt-5 max-w-[62ch] text-[0.875rem] leading-relaxed text-ink-soft">
                  {entry.note}
                </p>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}
