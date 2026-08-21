/**
 * The seasonal record, from `GET /history/{province}/{district}`.
 *
 * The one number on the site with real observations behind it: the chance a
 * district records a major flood across a whole monsoon, fitted on NASA
 * POWER rainfall since 1981 and NDMA/PDNA damage reporting since 2010. Kept
 * deliberately apart from the daily forecast in `predict.ts`, which runs on
 * simulated hydrology — merging them would hide which half is evidence.
 *
 * Never throws. The forecast is the answer; this is context beside it, so a
 * service without the seasonal bundle simply shows nothing.
 */

const API = process.env.NEXT_PUBLIC_API_URL;

export type RecordedFlood = {
  year: number;
  event: string;
  deaths: number;
  peopleAffected: number;
  floodType: string;
  source: string;
};

export type SeasonRecord = {
  district: string;
  seasonsOnRecord: number;
  floods: RecordedFlood[];
  typicalSeasonPct: number;
  wettestSeasonPct: number;
  typicalMonsoonMm: number;
  wettestMonsoonMm: number;
  wettestMax3dMm: number;
  wettestYear: number;
  basis: string;
  rows: number;
  positives: number;
};

type ApiShape = {
  district: string;
  seasons_on_record: number;
  recorded_floods: {
    year: number;
    event: string;
    deaths: number;
    people_affected: number;
    flood_type: string;
    source: string;
  }[];
  typical_season_pct: number;
  wettest_season_pct: number;
  typical_monsoon_mm: number;
  wettest_monsoon_mm: number;
  wettest_max_3d_mm: number;
  wettest_year: number;
  basis: string;
  rows: number;
  positives: number;
};

export async function fetchSeasonRecord(
  province: string,
  district: string,
): Promise<SeasonRecord | null> {
  if (!API) return null;

  try {
    const res = await fetch(
      `${API.replace(/\/$/, "")}/history/${province}/${encodeURIComponent(district)}`,
      { signal: AbortSignal.timeout(8_000) },
    );
    if (!res.ok) return null;

    const raw = (await res.json()) as ApiShape;
    return {
      district: raw.district,
      seasonsOnRecord: raw.seasons_on_record,
      floods: raw.recorded_floods.map((f) => ({
        year: f.year,
        event: f.event,
        deaths: f.deaths,
        peopleAffected: f.people_affected,
        floodType: f.flood_type,
        source: f.source,
      })),
      typicalSeasonPct: raw.typical_season_pct,
      wettestSeasonPct: raw.wettest_season_pct,
      typicalMonsoonMm: raw.typical_monsoon_mm,
      wettestMonsoonMm: raw.wettest_monsoon_mm,
      wettestMax3dMm: raw.wettest_max_3d_mm,
      wettestYear: raw.wettest_year,
      basis: raw.basis,
      rows: raw.rows,
      positives: raw.positives,
    };
  } catch {
    return null;
  }
}
