"""Where the current readings come from.

The model is only as good as what you feed it, and this is the seam where
real feeds attach. ``ObservationProvider`` is the interface; there are two
implementations in principle and one in this repository:

``SimulatedObservations``  ships here. It runs the documented hydrology
                           process from a fixed epoch, seeded per district,
                           so a district's history is coherent day to day
                           and identical across restarts. Every response it
                           backs is marked ``observations: "simulated"``.

``LiveObservations``       does not exist yet. It would read IRSA telemetry
                           for stage, PMD gauges for rainfall, and a numeric
                           weather forecast for the horizon, returning the
                           same ``Observation``. Nothing above this module
                           would change, and responses would report
                           ``observations: "live"``.

That marker travels all the way to the interface, which is the point: a
reading the user cannot source is a reading they should not act on.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache
from typing import Literal, Protocol

import numpy as np

from .districts import District
from .features import HORIZON_DAYS
from .hydrology import season_weight, simulate_district

# Fixed epoch so a district's simulated history does not shift underneath
# it as the calendar advances.
EPOCH = date(2023, 1, 1)

# Matches training/build_dataset.py. Forecast skill decays with lead time,
# and the model was trained on forecasts carrying exactly this much error.
#
# The error is drawn per forecast *day*, not per horizon. Drawing it per
# horizon made each window an independent guess, so a 7-day forecast could
# come back drier than the 3-day forecast nested inside it — and the answer
# for a longer window could come out lower than for a shorter one. Per-day
# draws keep the windows nested: day 1 reads the same whether you asked for
# 24 hours or a week.
FORECAST_SIGMA_LEAD_1 = 0.18
FORECAST_SIGMA_PER_DAY = 0.062


def forecast_sigma(lead_day: int) -> float:
    """Forecast error at a given lead time. Day 1 is sharp, day 7 is vague."""
    return FORECAST_SIGMA_LEAD_1 + (lead_day - 1) * FORECAST_SIGMA_PER_DAY

ObservationSource = Literal["simulated", "live"]


@dataclass(frozen=True)
class RainfallDay:
    day: str
    mm: float
    forecast: bool


@dataclass(frozen=True)
class Observation:
    """Everything the feature builder needs for one district, one moment."""

    stage_m: float
    flood_stage_m: float
    stage_3d_ago_m: float
    rain_district_7d_mm: float
    rain_upstream_7d_mm: float
    rain_forecast_mm: float
    soil_saturation: float
    season_weight: float
    rainfall: list[RainfallDay]
    source: ObservationSource


class ObservationProvider(Protocol):
    def observe(self, district: District, horizon: str, on: date) -> Observation: ...


def _seed(*parts: object) -> int:
    """Stable seed across processes — Python's hash() is salted per run."""
    import hashlib

    digest = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(digest[:8], "big")


@lru_cache(maxsize=256)
def _series(name: str, exposure: float, lat: float, days: int):
    """One district's trajectory from the epoch. Cached: it never changes."""
    return simulate_district(
        exposure=exposure,
        lat=lat,
        start=EPOCH.isoformat(),
        days=days,
        rng=np.random.default_rng(_seed("district", name)),
    )


class SimulatedObservations:
    """Deterministic stand-in for the real feeds. See the module docstring."""

    source: ObservationSource = "simulated"

    def observe(self, district: District, horizon: str, on: date) -> Observation:
        horizon_days = HORIZON_DAYS[horizon]
        index = (on - EPOCH).days
        if index < 30:
            raise ValueError("Requested date precedes the simulated epoch.")

        # Enough room for the longest horizon plus a margin, so the same
        # cached series serves every horizon.
        series = _series(district.name, district.exposure, district.lat, index + 16)

        stage = series.stage_m
        rain = series.rain_mm
        upstream = series.upstream_mm

        # A forecast is not a measurement: degrade each future day by the
        # error appropriate to its lead time. Seeded per day rather than per
        # horizon so the windows stay nested.
        def forecast_mm(lead: int) -> float:
            rng = np.random.default_rng(
                _seed("forecast", district.name, on.isoformat(), lead)
            )
            error = float(rng.lognormal(0.0, forecast_sigma(lead)))
            return round(float(rain[index + lead]) * error, 1)

        observed_days = [
            RainfallDay(
                day=(on - timedelta(days=offset)).isoformat(),
                mm=round(float(rain[index - offset]), 1),
                forecast=False,
            )
            for offset in range(6, -1, -1)
        ]
        forecast_days = [
            RainfallDay(
                day=(on + timedelta(days=step)).isoformat(),
                mm=forecast_mm(step),
                forecast=True,
            )
            for step in range(1, horizon_days + 1)
        ]

        return Observation(
            stage_m=round(float(stage[index]), 1),
            flood_stage_m=series.flood_stage_m,
            stage_3d_ago_m=round(float(stage[index - 3]), 1),
            rain_district_7d_mm=round(float(rain[index - 6 : index + 1].sum()), 1),
            rain_upstream_7d_mm=round(float(upstream[index - 6 : index + 1].sum()), 1),
            rain_forecast_mm=round(sum(d.mm for d in forecast_days), 1),
            soil_saturation=round(float(series.soil[index]), 3),
            season_weight=float(season_weight(on.timetuple().tm_yday)),
            rainfall=observed_days + forecast_days,
            source=self.source,
        )
