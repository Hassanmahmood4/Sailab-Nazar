import Link from "next/link";
import { Wordmark } from "./wordmark";

/* ──────────────────────────────────────────────────────────────────────
   Footer

   A full-bleed river scene the page sinks into. The depth ramp does the
   atmospheric perspective — shallow sky, mid ranges, deep near bank — so
   the scene is built from the same four flat planes the rest of the site
   uses. No gradients, no shadows, per DESIGN.md.

   The staff gauge standing in the water is the focal object, the same
   instrument the hero is built from: up there it reads a live level, down
   here it is just a painted pole in a calm river.

   The closing call to action sits in the sky above the far range, so the
   scene carries the page's last argument rather than decorating a band
   under it.

   Rendered by app/page.tsx rather than by the layout: this is the landing
   page's ending, not site chrome. /dashboard is a tool and stops at the
   answer, with no scene, no call to action, and nothing to scroll past.

   Static. The hero owns the page's motion budget.
   ────────────────────────────────────────────────────────────────────── */

const START = [
  { href: "/dashboard", label: "Check flood risk" },
  { href: "/#how-it-works", label: "How it works" },
];

const EXPLORE = [
  { href: "/", label: "Home" },
  { href: "/#the-record", label: "The record" },
];

const SOURCES = [
  { label: "satellite flood maps, 2015–2025", value: "Copernicus Global Flood Monitoring" },
  { label: "daily rainfall", value: "CHIRPS v3, Climate Hazards Center" },
  { label: "flood disasters", value: "EM-DAT, CRED / UCLouvain" },
  { label: "district boundaries", value: "OCHA, via HDX" },
];

/**
 * Add real accounts here and the icon row renders itself. Left empty
 * rather than shipping dead `#` links.
 * e.g. { label: "Twitter", href: "https://twitter.com/…", icon: "twitter" }
 */
const SOCIAL: { label: string; href: string; icon: keyof typeof ICONS }[] = [];

const ICONS = {
  twitter: "M18.9 2.5h3.4l-7.4 8.5 8.7 11.5h-6.8l-5.3-7-6.1 7H2l7.9-9.1L1.6 2.5h7l4.8 6.4zm-1.2 18h1.9L7.4 4.4H5.4z",
  linkedin:
    "M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5M3 9h4v12H3zM9 9h3.8v1.7h.05c.53-1 1.83-2.05 3.76-2.05C20.5 8.65 21 11.3 21 14.2V21h-4v-6c0-1.43-.03-3.27-2-3.27-2 0-2.3 1.56-2.3 3.17V21H9z",
  facebook:
    "M22 12a10 10 0 1 0-11.56 9.88v-6.99H7.9V12h2.54V9.8c0-2.5 1.5-3.89 3.77-3.89 1.1 0 2.24.2 2.24.2v2.46h-1.26c-1.24 0-1.63.77-1.63 1.56V12h2.78l-.45 2.89h-2.33v6.99A10 10 0 0 0 22 12",
} as const;

function LinkColumn({
  title,
  items,
}: {
  title: string;
  items: { href: string; label: string }[];
}) {
  return (
    <div>
      <h3 className="mark text-river-shallow">{title}</h3>
      <ul className="mt-3.5 space-y-2.5">
        {items.map((item) => (
          <li key={item.href + item.label}>
            <Link
              href={item.href}
              className="rounded-[4px] text-[0.9375rem] text-bone transition-colors duration-150 hover:text-river-shallow"
            >
              {item.label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function SiteFooter() {
  return (
    <footer className="relative bg-river-deep text-bone">
      {/* ── Scene ─────────────────────────────────────────────────────
          Absolutely positioned and bottom-anchored (`xMidYMax slice`), so
          the ranges keep their proportions at every width and the near
          bank always lands on the content block below. Decorative: the
          footer reads identically with it removed. */}
      <div className="relative overflow-hidden">
        <svg
          viewBox="0 0 1440 460"
          preserveAspectRatio="xMidYMax slice"
          aria-hidden="true"
          focusable="false"
          className="absolute inset-0 h-full w-full"
        >
          {/* Sky */}
          <rect width="1440" height="460" fill="var(--color-river-shallow)" />

          {/* Far range: the Karakoram the Indus starts in. */}
          <path
            d="M0,286 L96,232 L150,258 L232,196 L286,228 L352,172 L420,224 L474,198 L556,246 L622,210 L694,252 L768,206 L838,244 L910,190 L982,238 L1052,204 L1124,248 L1196,214 L1268,250 L1342,220 L1440,262 L1440,306 L0,306 Z"
            fill="var(--color-river)"
          />

          {/* Near range */}
          <path
            d="M0,308 L84,278 L164,302 L238,266 L318,300 L404,272 L482,304 L560,282 L648,312 L722,288 L802,314 L884,284 L964,310 L1046,286 L1132,312 L1214,292 L1298,316 L1380,294 L1440,310 L1440,346 L0,346 Z"
            fill="var(--color-river-mid)"
          />

          {/* Water: the channel between the ranges and the near bank. */}
          <rect y="340" width="1440" height="68" fill="var(--color-river)" />
          {/* Surface streaks. Flat marks, never a gradient. */}
          <g fill="var(--color-river-shallow)" opacity="0.55">
            <rect x="80" y="352" width="150" height="3" />
            <rect x="300" y="366" width="96" height="3" />
            <rect x="470" y="356" width="180" height="3" />
            <rect x="760" y="372" width="120" height="3" />
            <rect x="980" y="354" width="164" height="3" />
            <rect x="1230" y="368" width="130" height="3" />
          </g>

          {/* Staff gauge standing in the channel. The focal object: metre
              bands painted on a pole, waterline cutting across it. */}
          <g transform="translate(646 238)">
            <rect x="0" y="0" width="19" height="150" fill="var(--color-bone)" />
            <g fill="var(--color-river-shade)">
              <rect x="0" y="0" width="19" height="19" />
              <rect x="0" y="38" width="19" height="19" />
              <rect x="0" y="76" width="19" height="19" />
              <rect x="0" y="114" width="19" height="19" />
            </g>
            {/* Waterline on the pole, level with the channel surface. */}
            <rect
              x="-9"
              y="101"
              width="37"
              height="3"
              fill="var(--color-river-shade)"
            />
          </g>

          {/* Ferry on the water, silhouetted the way the far bank is. */}
          <g fill="var(--color-river-shade)">
            <path d="M986,374 L1082,374 L1070,390 L998,390 Z" />
            <rect x="1028" y="346" width="3" height="28" />
            <path d="M1031,348 L1062,370 L1031,370 Z" />
          </g>

          {/* Near bank: the ground the content sits on. */}
          <path
            d="M0,406 C120,390 240,400 364,406 C520,414 610,398 742,402 C880,406 972,416 1108,408 C1236,400 1340,406 1440,400 L1440,460 L0,460 Z"
            fill="var(--color-river-deep)"
          />
          {/* Reeds along the bank. */}
          <g
            stroke="var(--color-river-deep)"
            strokeWidth="3"
            strokeLinecap="round"
            fill="none"
          >
            <path d="M172,406 C168,394 166,386 170,376" />
            <path d="M186,407 C186,396 188,388 194,380" />
            <path d="M200,406 C198,397 196,390 198,382" />
            <path d="M1258,404 C1254,393 1252,385 1256,375" />
            <path d="M1272,405 C1272,394 1274,386 1280,378" />
            <path d="M1286,404 C1284,395 1282,388 1284,380" />
          </g>
        </svg>

        {/* Closing line sits in the sky, clear of the ranges. */}
        <div className="relative mx-auto flex max-w-[1400px] flex-col gap-x-10 gap-y-7 px-5 pt-[clamp(3rem,6vw,5rem)] pb-[clamp(11rem,26vw,17rem)] sm:px-8 lg:flex-row lg:items-end lg:justify-between">
          <h2 className="display max-w-[16ch] text-[clamp(1.875rem,4vw,3.25rem)] font-extrabold text-ink">
            Pick a district.
            <br />
            Get an answer.
          </h2>
        </div>
      </div>

      {/* ── Content, sitting on the near bank ─────────────────────────
          -mt-px closes the subpixel seam with the scene above. */}
      <div className="-mt-px px-5 pb-10 sm:px-8">
        <div className="mx-auto grid max-w-[1400px] gap-x-10 gap-y-12 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <Link
              href="/"
              className="inline-block rounded-[4px] text-bone transition-opacity duration-150 hover:opacity-75"
            >
              <Wordmark />
              <span className="sr-only">Home</span>
            </Link>

            <p className="mt-5 max-w-[46ch] text-[0.875rem] leading-relaxed text-river-wash">
              Forecasts are estimates, not warnings. For evacuation orders and
              official alerts, follow the National Disaster Management Authority
              and your provincial PDMA.
            </p>

            {SOCIAL.length > 0 && (
              <ul className="mt-6 flex items-center gap-5">
                {SOCIAL.map((s) => (
                  <li key={s.label}>
                    <a
                      href={s.href}
                      rel="noreferrer noopener"
                      target="_blank"
                      className="block rounded-[4px] text-river-wash transition-colors duration-150 hover:text-bone"
                    >
                      <svg
                        width="19"
                        height="19"
                        viewBox="0 0 24 24"
                        fill="currentColor"
                        aria-hidden="true"
                      >
                        <path d={ICONS[s.icon]} />
                      </svg>
                      <span className="sr-only">{s.label}</span>
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <nav
            aria-label="Footer"
            className="grid grid-cols-2 gap-x-10 gap-y-10 sm:grid-cols-3 lg:col-span-7"
          >
            <LinkColumn title="get started" items={START} />
            <LinkColumn title="explore" items={EXPLORE} />

            {/* Sources, not links: there is no page behind them, and a dead
                `#` would be worse than plain text. */}
            <dl className="col-span-2 sm:col-span-1">
              <dt className="mark text-river-shallow">sources</dt>
              <dd className="mt-3.5 space-y-2.5">
                {SOURCES.map((s) => (
                  <div key={s.label}>
                    <span className="block text-[0.9375rem] text-bone">
                      {s.value}
                    </span>
                    <span className="readout text-[0.6875rem] text-river-wash">
                      {s.label}
                    </span>
                  </div>
                ))}
              </dd>
            </dl>
          </nav>
        </div>

        <div className="mx-auto mt-12 max-w-[1400px] border-t border-river-mid pt-5">
          <p className="readout text-[0.6875rem] text-river-wash">
            © 2026 sailab nazar · seasonal forecast tool
          </p>
        </div>
      </div>
    </footer>
  );
}
