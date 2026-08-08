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
  { label: "river levels", value: "Indus River System Authority" },
  { label: "rainfall", value: "Pakistan Meteorological Department" },
  { label: "terrain", value: "Copernicus DEM, 30 m" },
];
