/**
 * Districts of Pakistan with headquarters coordinates, the channel that
 * governs their flood behaviour, and a baseline exposure weight (0–1)
 * derived from floodplain position. Exposure feeds the local fallback
 * model; the real service recomputes it from terrain.
 *
 * Tuple: [name, lat, lng, river, exposure]
 */

export type District = {
  name: string;
  lat: number;
  lng: number;
  river: string;
  exposure: number;
  province: ProvinceId;
};

export type ProvinceId =
  | "punjab"
  | "sindh"
  | "kp"
  | "balochistan"
  | "ajk"
  | "gb"
  | "ict";

type Row = [string, number, number, string, number];
