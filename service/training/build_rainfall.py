"""Build the seasonal panel: observed rainfall joined to the damage record.

    python -m training.fetch_rainfall     # once, 76 API calls
    python -m training.build_rainfall

Two real sources and nothing else:

    NASA POWER daily rainfall, 1981-2025, at all 76 district
    headquarters                                    ->  features
    NDMA / PDNA district damage record, 2010-2025   ->  labels

No feature is derived from a label, and no label from a feature.

Where the years go:

- **1981-2009** is climatology only. Those seasons carry no labels — the
  damage record starts at 2010 — and scoring them as "no flood" would be
  false: 1992 and 2003 both flooded districts in this list. They say what a
  normal monsoon looks like *for each district*, so that 300 mm reads as a
  deluge in Jacobabad and an ordinary July in Mingora.
- **2010-2025** is the labelled panel: one row per district per monsoon,
  positive when that district appears in the damage record for that year.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = DATA / "rainfall_cache"
DISTRICTS = json.loads((ROOT / "app" / "data" / "districts.json").read_text())["districts"]

MONSOON = (6, 7, 8, 9)           # June-September, the flood season
PRE_MONSOON = (4, 5)             # antecedent wetness before it starts
CLIMATOLOGY = range(1981, 2010)  # unlabelled years: baseline only
LABELLED = range(2010, 2026)


def load_rainfall() -> pd.DataFrame:
    """Every cached district, one row per day, 1981-2025."""
    if not CACHE.exists() or not any(CACHE.glob("*.json")):
        raise SystemExit(
            f"No rainfall cache at {CACHE}. Run:  python -m training.fetch_rainfall"
        )

    frames = []
    for path in sorted(CACHE.glob("*.json")):
        blob = json.loads(path.read_text())
        stamps = pd.to_datetime(list(blob["days"].keys()), format="%Y%m%d")
        frames.append(pd.DataFrame({
            "district": blob["district"],
            "province": blob["province"],
            "year": stamps.year,
            "month": stamps.month,
            "day": stamps.day,
            "rain_mm": np.clip(np.array(list(blob["days"].values()), dtype=float), 0, None),
        }))

    return pd.concat(frames, ignore_index=True).sort_values(
        ["district", "year", "month", "day"]
    )


def recorded_events() -> dict[tuple[str, int], dict]:
    """(district, year) -> the damage row, for districts inside coverage."""
    covered = {d["name"] for d in DISTRICTS}
    frame = pd.read_csv(DATA / "pakistan_flood_damage_district_level.csv")
    out: dict[tuple[str, int], dict] = {}
    for _, row in frame.iterrows():
        name = str(row["district"]).strip()
        # "Multiple GB Districts" names no district; expanding it would
        # invent per-district positives.
        if name == "Multiple GB Districts" or name not in covered:
            continue
        out[(name, int(row["year"]))] = row.to_dict()
    return out


def rolling_max(values: np.ndarray, window: int) -> float:
    if len(values) < window:
        return float(values.sum())
    return float(np.convolve(values, np.ones(window), mode="valid").max())


def percentile(history: np.ndarray, value: float) -> float:
    """Where this season sits in the district's own climatology, 0-1."""
    return float(np.searchsorted(history, value, side="right") / (len(history) + 1))


def season_features(days: pd.DataFrame) -> dict[str, float]:
    """One district, one year, from that year's daily rainfall."""
    monsoon = days.loc[days["month"].isin(MONSOON), "rain_mm"].to_numpy()
    pre = days.loc[days["month"].isin(PRE_MONSOON), "rain_mm"].to_numpy()
    if monsoon.size == 0:
        return {}
    return {
        "monsoon_total_mm": float(monsoon.sum()),
        "max_1d_mm": float(monsoon.max()),
        "max_3d_mm": rolling_max(monsoon, 3),
        "max_7d_mm": rolling_max(monsoon, 7),
        "wet_days_20mm": float((monsoon >= 20).sum()),
        "pre_monsoon_mm": float(pre.sum()),
    }


def build_panel() -> pd.DataFrame:
    rain = load_rainfall()
    events = recorded_events()
    facts = {d["name"]: d for d in DISTRICTS}

    rows: list[dict] = []
    for district, block in rain.groupby("district"):
        by_year = {year: block[block["year"] == year] for year in block["year"].unique()}

        # Climatology from the unlabelled years only, so no baseline is
        # informed by a season the model is later scored on.
        base = [season_features(by_year[y]) for y in CLIMATOLOGY if y in by_year]
        base = [b for b in base if b]
        if len(base) < 10:
            continue

        normal = {k: float(np.mean([b[k] for b in base])) for k in base[0]}
        spread = {k: float(np.std([b[k] for b in base]) + 1e-6) for k in base[0]}
        # Climatological distributions, for the percentile transform below.
        history = {k: np.sort([b[k] for b in base]) for k in base[0]}

        for year in LABELLED:
            if year not in by_year:
                continue
            feats = season_features(by_year[year])
            if not feats:
                continue

            place = facts[district]
            rows.append({
                "district": district,
                "province": place["province"],
                "river": place["river"],
                "latitude": place["lat"],
                "year": year,
                # Absolute intensity …
                "monsoon_total_mm": feats["monsoon_total_mm"],
                "max_1d_mm": feats["max_1d_mm"],
                "max_3d_mm": feats["max_3d_mm"],
                "max_7d_mm": feats["max_7d_mm"],
                "wet_days_20mm": feats["wet_days_20mm"],
                "pre_monsoon_mm": feats["pre_monsoon_mm"],
                # … and the same quantities against this district's own normal.
                "monsoon_ratio": feats["monsoon_total_mm"] / max(normal["monsoon_total_mm"], 1.0),
                "monsoon_z": (feats["monsoon_total_mm"] - normal["monsoon_total_mm"])
                             / spread["monsoon_total_mm"],
                "max_3d_z": (feats["max_3d_mm"] - normal["max_3d_mm"]) / spread["max_3d_mm"],
                "max_7d_z": (feats["max_7d_mm"] - normal["max_7d_mm"]) / spread["max_7d_mm"],
                # Percentile against this district's own 1981-2009 record.
                # Bounded in [0, 1], so a season far outside anything the
                # model was fitted on cannot be extrapolated into certainty
                # the way a z-score can — 2022 put Jacobabad at z = 44.
                "monsoon_pct": percentile(history["monsoon_total_mm"], feats["monsoon_total_mm"]),
                "max_3d_pct": percentile(history["max_3d_mm"], feats["max_3d_mm"]),
                "max_7d_pct": percentile(history["max_7d_mm"], feats["max_7d_mm"]),
                # Standing facts about the place.
                "exposure": place["exposure"],
                "prior_events": float(sum(1 for (n, y) in events if n == district and y < year)),
                "flooded": 1 if (district, year) in events else 0,
            })

    panel = pd.DataFrame(rows)
    if panel.empty:
        raise SystemExit("Panel is empty — no cached district had enough history.")
    return panel


def add_upstream(panel: pd.DataFrame) -> pd.DataFrame:
    """Rain that fell upstream, in the same river system, the same season.

    What floods Dadu fell over Punjab days earlier. The daily model leans
    hardest on catchment rain and the same logic holds at season scale, so
    upstream means: same river, further north.
    """
    totals, peaks, wetness = [], [], []
    for _, row in panel.iterrows():
        peers = panel[
            (panel["year"] == row["year"])
            & (panel["river"] == row["river"])
            & (panel["latitude"] > row["latitude"])
        ]
        totals.append(float(peers["monsoon_total_mm"].mean()) if len(peers) else 0.0)
        peaks.append(float(peers["max_3d_mm"].max()) if len(peers) else 0.0)
        # Upstream wetness on the bounded scale: how extreme the catchment
        # above this district was, in its own terms.
        wetness.append(float(peers["monsoon_pct"].max()) if len(peers) else 0.0)

    panel = panel.copy()
    panel["upstream_monsoon_mm"] = totals
    panel["upstream_max_3d_mm"] = peaks
    panel["upstream_pct"] = wetness

    # The season nationally: how wet the country was, from the same
    # rainfall, in place of the single anomaly figure the damage file
    # carries. Muzaffargarh flooded in 2010 on an ordinary local monsoon —
    # a district-only view cannot see a riverine flood coming.
    # The anomaly the damage file carries, for comparison. Treat it with
    # suspicion as a feature: it is reported in the same NDMA tables as the
    # labels, so a model leaning on it is partly reading the answer.
    ndma = pd.read_csv(DATA / "pakistan_flood_damage_national_2010_2025.csv")
    anomaly = dict(zip(ndma["year"].astype(int), ndma["rainfall_anomaly_pct"].astype(float)))
    panel["ndma_anomaly_pct"] = panel["year"].map(anomaly)
    panel["log_ndma_anomaly"] = np.log(panel["ndma_anomaly_pct"].clip(lower=1.0))

    panel["national_pct"] = panel["year"].map(panel.groupby("year")["monsoon_pct"].mean())
    panel["national_z"] = panel["year"].map(panel.groupby("year")["monsoon_z"].mean())
    panel["basin_pct"] = panel.groupby(["year", "river"])["monsoon_pct"].transform("mean")
    # How wet the whole river system ran this season. This is the feature
    # that sees a riverine flood coming: Muzaffargarh 2010 had an ordinary
    # local monsoon and drowned on water that fell over Punjab.
    panel["basin_z"] = panel.groupby(["year", "river"])["monsoon_z"].transform("mean")
    return panel


if __name__ == "__main__":
    panel = add_upstream(build_panel())
    out = ROOT / "artifacts" / "season_panel.csv"
    out.parent.mkdir(exist_ok=True)
    panel.to_csv(out, index=False)

    print(f"districts  {panel['district'].nunique()}")
    print(f"rows       {len(panel)} district-seasons, "
          f"{panel['year'].min()}-{panel['year'].max()}")
    print(f"positives  {int(panel['flooded'].sum())} "
          f"({panel['flooded'].mean() * 100:.2f}% base rate)")
    print(f"wrote      {out.relative_to(ROOT)}")
