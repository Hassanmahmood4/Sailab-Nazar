"use client";

import { Circle, CircleMarker, MapContainer, TileLayer, Tooltip } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import type { District } from "@/lib/geography";
import { RISK_META, type RiskLevel } from "@/lib/risk";

/**
 * Loaded through next/dynamic with ssr disabled: Leaflet touches window on
 * import. The map is illustrative, not the answer, so a full text
 * equivalent sits beside it in the result panel.
 */
export default function DistrictMap({
  district,
  level,
}: {
  district: District;
  level: RiskLevel;
}) {
  const color = `var(${RISK_META[level].token})`;
  const center: [number, number] = [district.lat, district.lng];

  return (
    <MapContainer
      key={`${district.province}-${district.name}`}
      center={center}
      zoom={8}
      scrollWheelZoom={false}
      className="h-full w-full"
      attributionControl
    >
      <TileLayer
        url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
        maxZoom={19}
      />

      {/* Approximate district extent. Boundary polygons replace this once
          the service ships district GeoJSON. */}
      <Circle
        center={center}
        radius={32000}
        pathOptions={{
          color,
          weight: 1.5,
          fillColor: color,
          fillOpacity: 0.14,
          dashArray: "4 5",
        }}
      />
      <CircleMarker
        center={center}
        radius={7}
        pathOptions={{
          color: "var(--color-ink)",
          weight: 1.5,
          fillColor: color,
          fillOpacity: 1,
        }}
      >
        <Tooltip direction="top" offset={[0, -10]} permanent>
          <span className="text-[0.75rem] font-semibold">
            {district.name} · {level}
          </span>
        </Tooltip>
      </CircleMarker>
    </MapContainer>
  );
}
