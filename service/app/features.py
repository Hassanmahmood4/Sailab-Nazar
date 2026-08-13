"""The feature contract.

One definition, used by training and by serving. If these two ever drift,
the model is scoring inputs it never saw, so everything routes through
``FEATURES`` and ``build_row``.

Each feature is something a reader could check for themselves — a river
level, a rainfall total, a fact about the ground — because the explanation
layer turns whichever ones moved the answer into plain sentences. There are
no opaque embeddings here on purpose: a factor the user cannot verify is a
factor they cannot trust.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

FEATURES: tuple[str, ...] = (
    "stage_ratio",
    "stage_rise_3d_m",
    "rain_district_7d_mm",
    "rain_upstream_7d_mm",
    "rain_forecast_mm",
    "soil_saturation",
    "exposure",
    "horizon_days",
    "season_weight",
    "heavy_rain_now",
)

HORIZON_DAYS: dict[str, int] = {"24h": 1, "3d": 3, "7d": 7}


@dataclass(frozen=True)
class FeatureRow:
    """One scoring row. Field order is irrelevant; ``to_vector`` uses FEATURES."""

    stage_ratio: float
    """Current river stage as a fraction of the district's flood stage."""

    stage_rise_3d_m: float
    """Metres risen over the past three days. Negative when falling."""

    rain_district_7d_mm: float
    """Observed rainfall over the district itself, past seven days."""

    rain_upstream_7d_mm: float
    """Observed rainfall over the catchment above the district, past seven days."""

    rain_forecast_mm: float
    """Forecast rainfall across the requested horizon. Carries forecast error."""

    soil_saturation: float
    """Antecedent wetness index, 0–1.4. Saturated ground turns rain into runoff."""

    exposure: float
    """Floodplain exposure of the district, 0–1, from lib/geography.ts."""

    horizon_days: int
    """1, 3, or 7. More days means more chances to cross the stage."""

    season_weight: float
    """Monsoon phase, 0–1, peaking in early August."""

    heavy_rain_now: int
    """1 when the user reports heavy rain on the ground right now."""

    def to_vector(self) -> list[float]:
        d = asdict(self)
        return [float(d[name]) for name in FEATURES]


def build_row(
    *,
    stage_m: float,
    flood_stage_m: float,
    stage_3d_ago_m: float,
    rain_district_7d_mm: float,
    rain_upstream_7d_mm: float,
    rain_forecast_mm: float,
    soil_saturation: float,
    exposure: float,
    horizon: str,
    season_weight: float,
    heavy_rain_now: bool,
) -> FeatureRow:
    return FeatureRow(
        stage_ratio=stage_m / flood_stage_m,
        stage_rise_3d_m=stage_m - stage_3d_ago_m,
        rain_district_7d_mm=rain_district_7d_mm,
        rain_upstream_7d_mm=rain_upstream_7d_mm,
        rain_forecast_mm=rain_forecast_mm,
        soil_saturation=soil_saturation,
        exposure=exposure,
        horizon_days=HORIZON_DAYS[horizon],
        season_weight=season_weight,
        heavy_rain_now=int(heavy_rain_now),
    )
