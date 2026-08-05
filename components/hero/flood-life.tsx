/**
 * What the flood is carrying.
 *
 * Not an aquarium. Nothing here is holding position: the rocks are being
 * rolled along the bed and the fish are being taken with the water, all in
 * the same direction, at speeds that differ only because some of it is
 * nearer the surface. A fish swimming calmly across a flood would say the
 * opposite of everything else on the page.
 *
 * Flat silhouettes in the two darkest water tones, so they read as things
 * seen *through* water rather than objects sitting on top of it — the same
 * vocabulary as the footer scene.
 *
 * Three nested groups per item, because each transform has a different
 * owner and they must not clobber each other:
 *
 *   outer   CSS   the sweep downstream
 *   middle  attr  placement, scale, and facing
 *   inner   CSS   tumble, about the shape's own centre
 *
 * It all lives inside the deepest stratum, so it rises and settles with
 * the water instead of being a separate layer to keep in sync.
 */

type Debris = {
  /** Start position, always off the left edge so the loop never pops. */
  x: number;
  y: number;
  scale: number;
  /** Facing. Irrelevant to a rock, which is why only fish set it. */
  dir?: 1 | -1;
  /** Seconds for one pass. Slower is deeper. */
  pass: number;
  /** Negative, so the item is already mid-pass when the water arrives. */
  delay: number;
  /** Degrees of tumble per pass. Always a multiple of 360 — see below. */
  spin: number;
  /** Static tilt, so nothing is carried perfectly level. */
  tilt?: number;
  fill: string;
};

/** Body and tail in one closed path, drawn nose-first from the origin. */
const FISH_PATH = "M0 0C7-7 21-9 31 0 21 9 7 7 0 0Z M31 0 44-9 44 9Z";

/* Rocks: faceted polygons, never smooth blobs.
 *
 * A rounded ovoid does not read as stone at any size — it reads as almost
 * anything else. Boulders are angular and squat, so these are 7–9 straight
 * facets, wider than tall (ratios 1.5–1.9), with irregular vertices and no
 * curve anywhere. Centred on the origin so they tumble about their middle.
 */
const ROCK_PATHS = [
  "M-23 5 L-17 -6 L-5 -12 L8 -11 L18 -4 L21 6 L7 12 L-11 11 Z",
  "M-19 7 L-21 -3 L-9 -10 L5 -9 L16 -1 L13 10 L-3 12 Z",
  "M-25 3 L-19 -8 L-7 -12 L4 -13 L15 -7 L23 1 L17 10 L-1 13 L-15 10 Z",
  "M-14 6 L-16 -4 L-6 -9 L6 -8 L12 -2 L10 8 L-2 10 Z",
];
