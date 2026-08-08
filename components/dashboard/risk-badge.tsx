import { RISK_META, type RiskLevel } from "@/lib/risk";

/**
 * The level is carried three ways: name, colour, and a filled tick count.
 * It survives greyscale and colour blindness, so hue is never the only cue.
 *
 * The badge sits on the same plain surface as every other panel on the
 * page at all four levels: bone-raised ground, hairline rule border. Only
 * the level name and the ticks carry colour. Severity is read from the
 * word, the ramp, and the tick count rather than from a coloured box, so
 * the page never changes its whole surface treatment to make a point.
 */
export function RiskBadge({
  level,
  probability,
}: {
  level: RiskLevel;
  probability: number;
}) {
  const meta = RISK_META[level];
  const color = `var(${meta.token})`;

  return (
    <div className="rounded-[12px] border border-rule bg-bone-raised p-5 sm:p-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="mark">flood risk</p>
          <p
            className="display mt-1 text-[clamp(2.25rem,6vw,3.25rem)] font-extrabold"
            style={{ color }}
          >
            {level}
          </p>
        </div>

        <div className="text-right">
          <p className="readout text-[1.75rem] leading-none font-medium">
            {probability < 1 ? "<1" : Math.round(probability)}
            <span className="text-[0.9375rem] text-ink-soft">%</span>
          </p>
          <p className="mark mt-1.5 max-w-[18ch] text-right">
            chance of crossing flood stage
          </p>
        </div>
      </div>

      <div
        className="mt-5 flex gap-1.5"
        role="img"
        aria-label={`Level ${meta.ticks} of 4`}
      >
        {[1, 2, 3, 4].map((i) => (
          <span
            key={i}
            className="h-1.5 flex-1 rounded-[2px]"
            style={{ background: i <= meta.ticks ? color : "var(--color-rule)" }}
          />
        ))}
      </div>

      <p className="mt-4 text-[0.9375rem] leading-relaxed font-medium">
        {meta.action}
      </p>
    </div>
  );
}
