/**
 * lib/geography.ts is the single source of truth for coverage. The Python
 * service needs the same table, so it is exported rather than retyped —
 * two hand-maintained district lists would drift within a week.
 *
 *   npm run districts:export
 *
 * Reads the RAW tuple rows directly, which keeps this independent of the
 * TypeScript toolchain.
 */

import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";

const SRC = resolve("lib/geography.ts");
const OUT = resolve("service/app/data/districts.json");

const source = readFileSync(SRC, "utf8");

/* Each province block: `  punjab: {` … `label: "Punjab"` … rows … */
/* Terminates on `],` followed by the province's own closing brace, so a
   province written on one line (ICT) is caught as well as a block. */
const PROVINCE =
  /(\w+):\s*\{\s*\n\s*label:\s*"([^"]+)",\s*\n\s*districts:\s*\[([\s\S]*?)\],\s*\n\s*\},/g;
const ROW = /\["([^"]+)",\s*(-?[\d.]+),\s*(-?[\d.]+),\s*"([^"]+)",\s*([\d.]+)\]/g;

const districts = [];
const provinces = [];

for (const [, id, label, body] of source.matchAll(PROVINCE)) {
  provinces.push({ id, label });
  for (const [, name, lat, lng, river, exposure] of body.matchAll(ROW)) {
    districts.push({
      province: id,
      name,
      lat: Number(lat),
      lng: Number(lng),
      river,
      exposure: Number(exposure),
    });
  }
}

if (districts.length === 0) {
  throw new Error(
    `Parsed 0 districts from ${SRC}. The RAW table shape changed — fix the ROW pattern.`,
  );
}

mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(
  OUT,
  `${JSON.stringify(
    {
      generated_by: "npm run districts:export",
      source: "lib/geography.ts",
      provinces,
      districts,
    },
    null,
    2,
  )}\n`,
);

console.log(
  `${districts.length} districts across ${provinces.length} provinces → ${OUT}`,
);
