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

const SHADE = "var(--color-river-shade)";
const MID = "var(--color-river-mid)";

/* Every item travels the same distance — off the left edge, across the
 * 1440-unit frame, off the right — and loops. Speed is set by `pass`, not
 * by distance, which is what lets the stream run for as long as the water
 * is up without anything parking on screen or popping back into view.
 *
 * Spin is always a multiple of 360 so each item finishes a pass at exactly
 * the orientation it started, and the loop has no visible seam.
 */
const TRAVEL = 1760;

/* Deeper, darker items move slower; the ones nearer the surface are taken
   faster. That difference is the only parallax here and it is enough. */
const ROCKS: Debris[] = [
  { x: -180, y: 812, scale: 1.5, pass: 3.1, delay: -0.2, spin: 360, fill: SHADE },
  { x: -140, y: 848, scale: 1.1, pass: 2.7, delay: -1.6, spin: -360, fill: SHADE },
  { x: -240, y: 826, scale: 1.9, pass: 3.4, delay: -2.4, spin: 360, fill: SHADE },
  { x: -160, y: 860, scale: 0.9, pass: 2.4, delay: -0.9, spin: -720, fill: SHADE },
  { x: -220, y: 776, scale: 1.3, pass: 2.9, delay: -1.9, spin: 360, fill: MID },
  { x: -130, y: 792, scale: 0.75, pass: 2.2, delay: -0.5, spin: -720, fill: MID },
];

const FISH: Debris[] = [
  { x: -200, y: 296, scale: 1.5, dir: 1, pass: 1.9, delay: -0.3, spin: -360, tilt: -22, fill: SHADE },
  { x: -150, y: 214, scale: 1.15, dir: 1, pass: 1.7, delay: -1.2, spin: 360, tilt: 34, fill: SHADE },
  { x: -260, y: 470, scale: 0.85, dir: -1, pass: 2.3, delay: -0.7, spin: -360, tilt: 18, fill: MID },
  { x: -170, y: 588, scale: 1.3, dir: 1, pass: 2.0, delay: -1.5, spin: 360, tilt: -40, fill: SHADE },
  { x: -230, y: 690, scale: 0.7, dir: -1, pass: 2.4, delay: -2.0, spin: -360, tilt: 26, fill: MID },
  { x: -120, y: 372, scale: 0.95, dir: 1, pass: 1.8, delay: -0.9, spin: 720, tilt: -15, fill: MID },
];

function Carried({ item, d }: { item: Debris; d: string }) {
  const facing = (item.dir ?? 1) * item.scale;

  return (
    <g
      className="flood-intro-debris"
      style={{
        // @ts-expect-error -- custom property consumed by the keyframes
        "--sweep": `${TRAVEL - item.x}px`,
        animationDuration: `${item.pass}s`,
        animationDelay: `${item.delay}s`,
      }}
    >
      <g transform={`translate(${item.x} ${item.y}) scale(${facing} ${item.scale})`}>
        {/* Tilt is a custom property rather than an inline transform: the
            tumble animates `transform` and would otherwise overwrite it. */}
        <g
          className="flood-intro-tumble"
          style={{
            // @ts-expect-error -- custom properties consumed by the keyframes
            "--spin": `${item.spin}deg`,
            "--tilt": `${item.tilt ?? 0}deg`,
            animationDuration: `${item.pass}s`,
            animationDelay: `${item.delay}s`,
          }}
        >
          <path d={d} fill={item.fill} />
        </g>
      </g>
    </g>
  );
}

export function FloodLife() {
  return (
    <svg
      viewBox="0 0 1440 900"
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
      focusable="false"
      className="flood-intro-life"
    >
      {/* Bed load first: the fish are carried in front of the rocks. */}
      {ROCKS.map((r, i) => (
        <Carried key={`rock-${r.x}-${r.y}`} item={r} d={ROCK_PATHS[i % ROCK_PATHS.length]} />
      ))}
      {FISH.map((f) => (
        <Carried key={`fish-${f.x}-${f.y}`} item={f} d={FISH_PATH} />
      ))}
    </svg>
  );
}
