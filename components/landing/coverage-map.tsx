import { DISTRICTS, PROVINCES } from "@/lib/geography";

/**
 * Coverage. Every district the service carries, plotted at its real
 * headquarters coordinates — the same numbers the dashboard map centres
 * on. Not a screenshot of the map and not a decorative outline of the
 * country: the dot cloud traces the Indus basin on its own, because that
 * is where the districts are.
 *
 * Dot area encodes floodplain exposure, so the plain reads as a risk
 * surface rather than a distribution of towns. Exposure is the same
 * baseline weight the local model uses.
 *
 * Static SVG, computed once on the server. Leaflet stays on /dashboard
 * where an interactive map is worth its weight.
 */

/* Equirectangular, corrected for longitude convergence at the mid
   latitude so the country is not stretched east to west. */
const LAT = { min: 23.6, max: 37.2 };
const LNG = { min: 61.2, max: 77.4 };
const MID_LAT_SCALE = Math.cos((((LAT.min + LAT.max) / 2) * Math.PI) / 180);

const H = 512;
const W = Math.round(
  (H * (LNG.max - LNG.min) * MID_LAT_SCALE) / (LAT.max - LAT.min),
);

const x = (lng: number) => ((lng - LNG.min) / (LNG.max - LNG.min)) * W;
const y = (lat: number) => ((LAT.max - lat) / (LAT.max - LAT.min)) * H;

const PARALLELS = [25, 30, 35];
const MERIDIANS = [65, 70, 75];

const SHOWS = [
  {
    term: "Extent ring",
    detail:
      "The district drawn at its approximate reach, tinted by the level the model returned. Boundary polygons replace the ring once district GeoJSON ships.",
  },
  {
    term: "Marker and label",
    detail:
      "District name and risk level pinned to the headquarters point, readable without hovering.",
  },
  {
    term: "Coordinates",
    detail:
      "Latitude and longitude in mono beside the panel, so the place you are reading about is unambiguous.",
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
              <p className="mark">district coverage</p>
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
                aria-label={`Plot of the ${DISTRICTS.length} districts covered, positioned at their real coordinates across ${PROVINCES.length} provinces and territories. Dot size shows floodplain exposure; the largest sit along the Indus in Sindh and southern Punjab.`}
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

                {/* Districts, least exposed first so the floodplain sits
                    on top where the cloud is dense. */}
                <g stroke="var(--color-bone-raised)" strokeWidth="0.75">
                  {[...DISTRICTS]
                    .sort((a, b) => a.exposure - b.exposure)
                    .map((d) => (
                      <circle
                        key={`${d.province}-${d.name}`}
                        cx={x(d.lng)}
                        cy={y(d.lat)}
                        r={2.4 + d.exposure * 3.4}
                        fill="var(--color-river-deep)"
                        fillOpacity={0.45 + d.exposure * 0.55}
                      />
                    ))}
                </g>
              </svg>
            </div>

            {/* Size legend. Exposure is encoded by area, so it needs a key. */}
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-rule px-4 py-3">
              <p className="mark">floodplain exposure</p>
              <div className="flex items-center gap-3">
                {[0.35, 0.65, 0.95].map((e) => (
                  <span key={e} className="flex items-center gap-1.5">
                    <svg width="12" height="12" aria-hidden="true">
                      <circle
                        cx="6"
                        cy="6"
                        r={2.4 + e * 3.4}
                        fill="var(--color-river-deep)"
                        fillOpacity={0.45 + e * 0.55}
                      />
                    </svg>
                    <span className="readout text-[0.6875rem] text-ink-soft">
                      {e.toFixed(2)}
                    </span>
                  </span>
                ))}
              </div>
            </div>
          </div>
        </figure>

        {/* ── Copy ──────────────────────────────────────────────────── */}
        <div className="lg:col-span-5 lg:col-start-8">
          <h2 className="display text-[clamp(1.875rem,3.4vw,3rem)] font-extrabold">
            Every district, at its real coordinates.
          </h2>

          <p className="mt-5 max-w-[44ch] leading-relaxed text-ink-soft">
            Pick a district on the dashboard and the map centres on that point,
            rings its extent in the colour of the level it returned, and puts
            the coordinates in mono beside it. It is there so you can see which
            channel the district actually sits on — the answer itself is
            written out in full next to it.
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
