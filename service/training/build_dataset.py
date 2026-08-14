"""Build the training frame from simulated district trajectories.

    python -m training.build_dataset --years 2012 2025 --out artifacts/dataset.parquet

For every district, every sampled day, and every horizon, this emits the
features a forecaster would have had at that moment and the label of what
happened afterwards. Nothing downstream sees the process that generated it.

Two rules keep the exercise honest:

1. Features use information available up to and including day t. The only
   forward-looking input is ``rain_forecast_mm``, and it is degraded with
   horizon-dependent error, because a real forecast is wrong too.
2. The label is the future: did the stage cross flood stage on any day in
   (t, t + horizon]. Days where the district is *already* over stage are
   dropped — the question is whether a flood is coming, not whether one is
   already here.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.features import FEATURES, HORIZON_DAYS, build_row
from app.hydrology import season_weight, simulate_district

ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = json.loads((ROOT / "app" / "data" / "districts.json").read_text())

# Forecast skill decays with lead time: a 24-hour rainfall forecast is far
# better than a 7-day one. Drawn per forecast day rather than per horizon,
# so the windows nest — see app/providers.py, which must match this exactly
# or the model scores a feature distribution it never trained on.
from app.providers import forecast_sigma

# The user's "heavy rain right now" toggle is a human report, not a gauge.
REPORT_THRESHOLD_MM = 18.0
REPORT_MISS_RATE = 0.20
REPORT_FALSE_RATE = 0.06

WARMUP_DAYS = 30


def build(years: tuple[int, int], stride: int, seed: int) -> pd.DataFrame:
    start, end = years
    total_days = (np.datetime64(f"{end}-12-31", "D") - np.datetime64(f"{start}-01-01", "D")).astype(
        int
    ) + 1
    rng = np.random.default_rng(seed)
    frames: list[pd.DataFrame] = []

    for district in DISTRICTS["districts"]:
        series = simulate_district(
            exposure=district["exposure"],
            lat=district["lat"],
            start=f"{start}-01-01",
            days=int(total_days),
            rng=rng,
        )

        stage = series.stage_m
        flood = series.flood_stage_m
        rain = series.rain_mm
        upstream = series.upstream_mm
        soil = series.soil
        dates = series.dates

        doy = (
            dates.astype("datetime64[D]") - dates.astype("datetime64[Y]").astype("datetime64[D]")
        ).astype(int) + 1
        season = np.asarray(season_weight(doy), dtype=float)

        # Rolling sums, right-aligned and inclusive of day t.
        rain_7d = pd.Series(rain).rolling(7, min_periods=1).sum().to_numpy()
        upstream_7d = pd.Series(upstream).rolling(7, min_periods=1).sum().to_numpy()

        rows: list[dict] = []
        for horizon, h_days in HORIZON_DAYS.items():
            last = len(stage) - h_days - 1
            for t in range(WARMUP_DAYS, last, stride):
                # Already flooding: not a forecasting question.
                if stage[t] >= flood:
                    continue

                window = stage[t + 1 : t + 1 + h_days]
                flooded = bool((window >= flood).any())

                noisy_forecast = float(
                    sum(
                        rain[t + lead] * rng.lognormal(0.0, forecast_sigma(lead))
                        for lead in range(1, h_days + 1)
                    )
                )

                if rain[t] >= REPORT_THRESHOLD_MM:
                    reported = rng.random() > REPORT_MISS_RATE
                else:
                    reported = rng.random() < REPORT_FALSE_RATE

                row = build_row(
                    stage_m=float(stage[t]),
                    flood_stage_m=flood,
                    stage_3d_ago_m=float(stage[t - 3]),
                    rain_district_7d_mm=float(rain_7d[t]),
                    rain_upstream_7d_mm=float(upstream_7d[t]),
                    rain_forecast_mm=noisy_forecast,
                    soil_saturation=float(soil[t]),
                    exposure=float(district["exposure"]),
                    horizon=horizon,
                    season_weight=float(season[t]),
                    heavy_rain_now=reported,
                )

                rows.append(
                    {
                        **{name: value for name, value in zip(FEATURES, row.to_vector())},
                        "flooded": int(flooded),
                        "date": dates[t],
                        "district": district["name"],
                        "province": district["province"],
                        "horizon": horizon,
                    }
                )

        frames.append(pd.DataFrame(rows))

    frame = pd.concat(frames, ignore_index=True)
    return frame.sort_values("date").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs=2, type=int, default=(2012, 2025))
    parser.add_argument(
        "--stride",
        type=int,
        default=2,
        help="Sample every Nth day. Consecutive days are near-duplicates.",
    )
    parser.add_argument("--seed", type=int, default=20260815)
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "dataset.parquet")
    args = parser.parse_args()

    frame = build(tuple(args.years), args.stride, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(args.out, index=False)

    rate = frame["flooded"].mean()
    print(f"rows           {len(frame):,}")
    print(f"districts      {frame['district'].nunique()}")
    print(f"date range     {frame['date'].min()} → {frame['date'].max()}")
    print(f"positive rate  {rate:.3%}")
    for horizon in HORIZON_DAYS:
        sub = frame[frame["horizon"] == horizon]
        print(f"  {horizon:>3}          {sub['flooded'].mean():.3%}  ({len(sub):,} rows)")
    print(f"written        {args.out}")


if __name__ == "__main__":
    main()
