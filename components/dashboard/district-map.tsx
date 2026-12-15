"use client";

import { useEffect, useMemo, useState } from "react";
import { CircleMarker, GeoJSON, MapContainer, Tooltip, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { Feature, FeatureCollection } from "geojson";
import type { District } from "@/lib/geography";
import { RISK_META, type RiskLevel } from "@/lib/risk";

/**
 * District outlines drawn from our own boundary file (public/districts.geojson,
 * OCHA via HDX, made by service/datasets/scripts/export_boundaries.py).
 * No tile server and no API key: nothing outside this site can break it.
 *
 * Loaded through next/dynamic with ssr disabled: Leaflet touches window on
 * import. The map is illustrative, not the answer, so a full text
 * equivalent sits beside it in the result panel.
 */

let boundaries: Promise<FeatureCollection> | null = null;
function loadBoundaries() {
  boundaries ??= fetch("/districts.geojson").then((r) => {
    if (!r.ok) throw new Error(`districts.geojson: ${r.status}`);
    return r.json();
  });
  return boundaries;
}

/* Rivers already cut to each district's outline (public/rivers.geojson, from
   HydroRIVERS via service/datasets/scripts/export_rivers.py), so only the
   rivers crossing the picked district are drawn. Context, not a reading:
   the model does not see rivers, so no names, flows or tooltips. */
let rivers: Promise<FeatureCollection> | null = null;
function loadRivers() {
  rivers ??= fetch("/rivers.geojson").then((r) => {
    if (!r.ok) throw new Error(`rivers.geojson: ${r.status}`);
    return r.json();
  });
  return rivers;
}

/** Line weight by size class: 1 small, 2 river, 3 main stem (Indus, Chenab…). */
const RIVER_WEIGHT: Record<number, number> = { 1: 1.2, 2: 2, 3: 3.2 };

/** Fit the view to the selected district, or centre on its point when the outline is unknown. */
function FitTo({ bounds, center }: { bounds: L.LatLngBounds | null; center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    if (bounds?.isValid()) map.fitBounds(bounds, { padding: [28, 28], maxZoom: 9 });
    else map.setView(center, 8);
  }, [map, bounds, center]);
  return null;
}

export default function DistrictMap({
  district,
  level,
  outlineNames,
}: {
  district: District;
  level: RiskLevel;
  /** Official (OCHA) names of the district's outline(s); Karachi has six. */
  outlineNames: string[];
}) {
  const color = `var(${RISK_META[level].token})`;
  const center = useMemo<[number, number]>(() => [district.lat, district.lng], [district]);
  const [data, setData] = useState<FeatureCollection | null>(null);
  const [failed, setFailed] = useState(false);
  const [riverData, setRiverData] = useState<FeatureCollection | null>(null);

  useEffect(() => {
    loadBoundaries().then(setData, () => setFailed(true));
    // Rivers are a nicety: if they fail, the map simply shows none.
    loadRivers().then(setRiverData, () => {});
  }, []);

  const selected = useMemo(() => new Set(outlineNames.map((n) => n.toLowerCase())), [outlineNames]);
  const isSelected = (f?: Feature) =>
    selected.has(String(f?.properties?.district ?? "").toLowerCase());

  const bounds = useMemo(() => {
    if (!data) return null;
    const picked = data.features.filter((f) => isSelected(f));
    const fc: FeatureCollection = { type: "FeatureCollection", features: picked };
    return picked.length ? L.geoJSON(fc).getBounds() : null;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data, selected]);

  const districtRivers = useMemo<FeatureCollection | null>(() => {
    if (!riverData) return null;
    const features = riverData.features.filter((f) => isSelected(f));
    return features.length ? { type: "FeatureCollection", features } : null;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [riverData, selected]);

  return (
    <MapContainer
      center={center}
      zoom={7}
      scrollWheelZoom={false}
      className="h-full w-full"
      style={{ background: "var(--color-bone-sunk)" }}
      attributionControl
    >
      {data && (
        <GeoJSON
          key={`${[...selected].join("|")}-${level}`}
          data={data}
          attribution="Boundaries: OCHA / HDX"
          style={(f) =>
            isSelected(f)
              ? { color: "var(--color-ink)", weight: 1.8, fillColor: color, fillOpacity: 0.45 }
              : { color: "var(--color-rule-strong)", weight: 0.7, fillColor: "var(--color-bone-raised)", fillOpacity: 1 }
          }
          onEachFeature={(f, layer) => {
            if (!isSelected(f)) layer.bindTooltip(String(f.properties?.district ?? ""), { sticky: true });
          }}
        />
      )}
      {districtRivers && (
        <GeoJSON
          key={`rivers-${[...selected].join("|")}`}
          data={districtRivers}
          attribution="Rivers: HydroSHEDS"
          interactive={false}
          style={(f) => ({
            color: "var(--color-river-deep)",
            weight: RIVER_WEIGHT[Number(f?.properties?.size)] ?? 1.2,
            opacity: 0.9,
            lineCap: "round",
            lineJoin: "round",
          })}
        />
      )}
      <FitTo bounds={bounds} center={center} />
      <CircleMarker
        center={center}
        radius={6}
        pathOptions={{ color: "var(--color-ink)", weight: 1.5, fillColor: color, fillOpacity: 1 }}
      >
        <Tooltip direction="top" offset={[0, -8]} permanent>
          <span className="text-[0.75rem] font-semibold">
            {district.name} · {level}
          </span>
        </Tooltip>
      </CircleMarker>
      {failed && (
        <div className="absolute inset-x-0 bottom-0 z-[1000] bg-bone-raised/90 px-3 py-1.5 text-[0.75rem] text-ink-soft">
          District outlines did not load; the dot marks the district headquarters.
        </div>
      )}
    </MapContainer>
  );
}
