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
