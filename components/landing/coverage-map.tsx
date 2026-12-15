import { DISTRICTS } from "@/lib/geography";
import coverage from "@/lib/coverage.json";

/**
 * Coverage. All 160 districts of Pakistan at their real outlines (OCHA
 * boundaries), shaded by how often satellites saw each one flooded in
 * July–September, 2015–2025 — the record the river model learned from.
 * Outlines arrive already projected into SVG space from
 * service/datasets/scripts/export_coverage.py, so the page ships paths,
 * not GeoJSON, and nothing here needs a tile server.
 *
 * Static SVG, rendered on the server. Leaflet stays on /dashboard where an
 * interactive map is worth its weight.
 */

/* Must match export_coverage.py, which projects the outlines. */
const LAT = { min: 23.6, max: 37.2 };
const LNG = { min: 61.2, max: 77.4 };
const W = coverage.width;
const H = coverage.height;

const x = (lng: number) => ((lng - LNG.min) / (LNG.max - LNG.min)) * W;
const y = (lat: number) => ((LAT.max - lat) / (LAT.max - LAT.min)) * H;

const PARALLELS = [25, 30, 35];
const MERIDIANS = [65, 70, 75];

/* Share of monsoon weeks seen flooded → fill. Never-seen districts stay on
   the panel colour: satellites miss flash and city floods, and the
   dashboard covers those from disaster records instead. */
const BANDS = [
  { min: 15, label: "15%+", opacity: 1 },
  { min: 5, label: "5–15%", opacity: 0.62 },
  { min: 0.05, label: "under 5%", opacity: 0.3 },
] as const;

function band(pct: number) {
  return BANDS.find((b) => pct >= b.min);
}

const seen = coverage.districts.filter((d) => d.monsoon_pct >= 0.05).length;

const SHOWS = [
  {
    term: "Real outline",
    detail:
      "The district's official boundary, filled in the colour of the level the model returned, and the map zooms to fit it. Karachi's six districts are drawn together.",
  },
  {
    term: "Marker and label",
    detail:
      "District name and risk level pinned to the headquarters point, readable without hovering.",
  },
  {
    term: "No tile server",
    detail:
      "The outlines ship with the site, so the map needs no API key and nothing outside it can break.",
  },
  {
    term: "Text equivalent",
    detail:
      "The same information written out for screen readers. The map is never the only route to the answer.",
  },
];

export function CoverageMap() {
  return (
    <section
      id="coverage"
      className="scroll-mt-16 border-b border-rule px-5 py-[clamp(4rem,9vw,7.5rem)] sm:px-8"
    >
      <div className="mx-auto grid max-w-[1400px] items-start gap-x-12 gap-y-12 lg:grid-cols-12">
        {/* ── Plot ──────────────────────────────────────────────────── */}
        <figure className="lg:col-span-6">
          <div className="border border-ink bg-bone-raised">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-rule px-4 py-3">
              <p className="mark">all {coverage.districts.length} districts</p>
              <p className="readout text-[0.6875rem] text-ink-soft">
                {LAT.min.toFixed(0)}°–{LAT.max.toFixed(0)}°N · {LNG.min.toFixed(0)}
                °–{LNG.max.toFixed(0)}°E
              </p>
            </div>

            <div className="p-3 sm:p-5">
              <svg
                viewBox={`0 0 ${W} ${H}`}
                className="h-auto w-full"
                role="img"
                aria-label={`Map of Pakistan's ${coverage.districts.length} districts at their real outlines. ${seen} were seen flooded by satellite during the monsoon at least once in 2015–2025; the most often flooded lie along the Indus and its tributaries in Punjab and Sindh.`}
              >
                {/* Graticule. Instrument furniture, not decoration: it
                    makes the plot readable as a projection. */}
                <g stroke="var(--color-rule)" strokeWidth="1">
                  {PARALLELS.map((lat) => (
                    <line key={lat} x1="0" x2={W} y1={y(lat)} y2={y(lat)} />
                  ))}
                  {MERIDIANS.map((lng) => (
                    <line key={lng} y1="0" y2={H} x1={x(lng)} x2={x(lng)} />
                  ))}
                </g>
                {/* District outlines, shaded by the monsoon flood record. */}
                <g stroke="var(--color-rule-strong)" strokeWidth="0.5" strokeLinejoin="round">
                  {coverage.districts.map((d) => {
                    const b = band(d.monsoon_pct);
                    return (
                      <path
                        key={d.pcode}
                        d={d.d}
                        fill={b ? "var(--color-river-deep)" : "var(--color-bone-raised)"}
                        fillOpacity={b ? b.opacity : 1}
                      >
                        <title>
                          {`${d.name}, ${d.province}: ${
                            b ? `seen flooded in ${d.monsoon_pct}% of monsoon weeks` : "never seen flooded by satellite"
                          }`}
                        </title>
                      </path>
                    );
                  })}
                </g>
                <g
                  className="readout"
                  fill="var(--color-ink-soft)"
                  fontSize="10"
                  aria-hidden="true"
                >
                  {PARALLELS.map((lat) => (
                    <text key={lat} x="4" y={y(lat) - 5}>
                      {lat}°N
                    </text>
                  ))}
                  {MERIDIANS.map((lng) => (
                    <text key={lng} x={x(lng) + 5} y={H - 5}>
                      {lng}°E
                    </text>
                  ))}
                </g>

              </svg>
            </div>

            {/* Shade legend. */}
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-rule px-4 py-3">
              <p className="mark">monsoon weeks seen flooded, 2015–2025</p>
              <div className="flex flex-wrap items-center gap-3">
                {[...BANDS].reverse().map((b) => (
                  <span key={b.label} className="flex items-center gap-1.5">
                    <span
                      aria-hidden="true"
                      className="inline-block h-2.5 w-3.5 rounded-[2px] border border-rule-strong"
                      style={{ background: "var(--color-river-deep)", opacity: b.opacity }}
                    />
                    <span className="readout text-[0.6875rem] text-ink-soft">{b.label}</span>
                  </span>
                ))}
                <span className="flex items-center gap-1.5">
                  <span
                    aria-hidden="true"
                    className="inline-block h-2.5 w-3.5 rounded-[2px] border border-rule-strong bg-bone-raised"
                  />
                  <span className="readout text-[0.6875rem] text-ink-soft">never seen</span>
                </span>
              </div>
            </div>
          </div>
        </figure>

        {/* ── Copy ──────────────────────────────────────────────────── */}
        <div className="lg:col-span-5 lg:col-start-8">
          <h2 className="display text-[clamp(1.875rem,3.4vw,3rem)] font-extrabold">
            Every district, at its real outline.
          </h2>

          <p className="mt-5 max-w-[44ch] leading-relaxed text-ink-soft">
            The model learned from all {coverage.districts.length} districts of
            Pakistan; the dashboard offers the {DISTRICTS.length} where people
            most need an answer. The shading is the record behind the river
            model: how often satellites saw each district under water in the
            monsoon. The pale ones are not safe — their floods are flash
            floods and city flooding, which the dashboard reads from disaster
            records instead.
          </p>

          <p className="mt-4 max-w-[44ch] leading-relaxed text-ink-soft">
            Pick a district on the dashboard and its outline fills in the
            colour of the level it returned.
          </p>

          <dl className="mt-9 border-t border-ink">
            {SHOWS.map((item) => (
              <div key={item.term} className="border-b border-rule py-4">
                <dt className="text-[0.9375rem] font-semibold">{item.term}</dt>
                <dd className="mt-1.5 max-w-[46ch] text-[0.875rem] leading-relaxed text-ink-soft">
                  {item.detail}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}
