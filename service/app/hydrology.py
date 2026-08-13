"""Daily hydrology process for one district.

This module is the honest centre of the project, so read the caveat first.

Pakistan's real river-stage and rainfall archives (IRSA telemetry, PMD
gauge records) are not bundled with this repository and are not publicly
downloadable in bulk. The model is therefore trained on trajectories
generated here: a deliberately simple, documented rainfall-runoff process
with monsoon seasonality, upstream routing delays, antecedent soil
moisture, and observation noise.

What that buys and what it does not:

- It buys a real, end-to-end machine-learning system. The gradient-boosted
  model has to discover the interactions in this process from data; nothing
  downstream of ``training/`` is hand-tuned to produce an answer.
- It does not buy real-world skill. The reported metrics describe how well
  the model recovers *this process*, not how well it forecasts the Indus.
  Any number this service returns is a demonstration until it is retrained
  on observations.

Swapping in real data is a single seam: produce a frame with the columns in
``features.FEATURES`` plus ``flooded``, and ``training/train.py`` needs no
change. ``providers.py`` is the matching seam for live serving.

Process, per district and day:

    upstream catchment rain  U(t)   monsoon-weighted spike process
    local district rain      R(t)   correlated with U, plus local convection
    soil saturation          S(t)   S(t) = decay*S(t-1) + R(t)/capacity
    routed inflow            I(t)   sum_k w(k) * U(t-k-lag), lag from latitude
    river stage              H(t)   base + gains on I, S, R + AR(1) noise

A district floods on day t when H(t) crosses its flood stage.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Routing kernel: a catchment pulse arrives spread over five days rather
# than all at once. Normalised so total volume is preserved.
ROUTING_KERNEL = np.array([0.30, 0.28, 0.20, 0.13, 0.09])
ROUTING_KERNEL = ROUTING_KERNEL / ROUTING_KERNEL.sum()

# Latitude band of the covered districts, used to place a district on the
# system: the further downstream, the longer an upstream pulse takes.
LAT_NORTH = 36.4
LAT_SOUTH = 24.6
MAX_LAG_DAYS = 6

SOIL_DECAY = 0.90
SOIL_CAPACITY_MM = 110.0


def season_weight(day_of_year: np.ndarray | int) -> np.ndarray | float:
    """Monsoon phase, 0–1, peaking in the first week of August.

    Two cosine lobes: the dominant summer monsoon and a much weaker
    western-disturbance shoulder in late winter, which is what actually
    drives the smaller spring rises in the north.
    """
    doy = np.asarray(day_of_year, dtype=float)
    monsoon = np.cos((doy - 217.0) / 365.0 * 2.0 * np.pi)
    winter = np.cos((doy - 30.0) / 365.0 * 2.0 * np.pi)
    w = 0.42 * (monsoon + 1.0) / 2.0 * 2.0 + 0.10 * (winter + 1.0) / 2.0
    return np.clip(w, 0.05, 1.0)


def routing_lag_days(lat: float) -> int:
    """Days for an upstream pulse to reach this district.

    A proxy for position along the system: Ghanche and Chitral sit at the
    top of the catchment and respond immediately; Thatta and Badin sit at
    the bottom and wait the better part of a week.
    """
    frac = (LAT_NORTH - lat) / (LAT_NORTH - LAT_SOUTH)
    return int(round(np.clip(frac, 0.0, 1.0) * MAX_LAG_DAYS))


def flood_stage_m(exposure: float) -> float:
    """Design flood stage at the district's governing gauge.

    Low-lying, highly exposed districts sit on wide, shallow reaches with a
    lower absolute flood stage; confined upper reaches carry more depth
    before they spill.
    """
    return round(9.6 - exposure * 3.4, 1)


@dataclass(frozen=True)
class DistrictSeries:
    """One district's simulated daily record."""

    dates: np.ndarray  # datetime64[D]
    rain_mm: np.ndarray  # local district rainfall
    upstream_mm: np.ndarray  # catchment rainfall above the district
    soil: np.ndarray  # saturation index, 0–1
    stage_m: np.ndarray  # river stage at the governing gauge
    flood_stage_m: float


def simulate_district(
    *,
    exposure: float,
    lat: float,
    start: str,
    days: int,
    rng: np.random.Generator,
) -> DistrictSeries:
    """Generate one district's daily series."""
    dates = np.arange(
        np.datetime64(start, "D"), np.datetime64(start, "D") + days, dtype="datetime64[D]"
    )
    doy = (
        dates.astype("datetime64[D]") - dates.astype("datetime64[Y]").astype("datetime64[D]")
    ).astype(int) + 1
    season = np.asarray(season_weight(doy), dtype=float)

    # Interannual variability: some monsoons simply arrive stronger. Held
    # constant within a year so wet and dry years appear as blocks, which
    # is what makes a temporal train/test split meaningful.
    years = dates.astype("datetime64[Y]").astype(int)
    year_factor = {y: rng.normal(1.0, 0.22) for y in np.unique(years)}
    annual = np.array([np.clip(year_factor[y], 0.5, 1.7) for y in years])

    wet = season * annual

    # Upstream catchment rainfall: frequent light rain plus heavy-tail
    # spikes. The spikes are what actually produce floods.
    upstream = rng.gamma(shape=0.9, scale=3.4, size=days) * wet
    spike = rng.random(days) < 0.075 * wet
    upstream = upstream + spike * rng.gamma(shape=3.4, scale=21.0, size=days) * wet

    # Local rainfall shares the synoptic system with the catchment but has
    # its own convective component.
    shared = rng.beta(2.2, 2.2, size=days)
    local = rng.gamma(shape=0.8, scale=2.9, size=days) * wet
    local_spike = rng.random(days) < 0.040 * wet
    local = local + local_spike * rng.gamma(shape=2.6, scale=13.0, size=days) * wet
    rain = 0.55 * shared * upstream + local

    # Antecedent soil moisture: ground that is already saturated turns the
    # next storm into runoff instead of absorbing it.
    soil = np.empty(days)
    s = 0.25
    for t in range(days):
        s = SOIL_DECAY * s + rain[t] / SOIL_CAPACITY_MM
        s = min(s, 1.4)
        soil[t] = s
    soil = np.clip(soil, 0.0, 1.4)

    # Routed upstream inflow: spread the catchment pulse over the kernel,
    # then delay the whole response by the district's travel time.
    #   routed(t) = sum_k kernel[k] * upstream[t - lag - k]
    lag = routing_lag_days(lat)
    spread = np.convolve(upstream, ROUTING_KERNEL)[:days]
    routed = np.concatenate([np.zeros(lag), spread])[:days]

    flood = flood_stage_m(exposure)

    # Stage response. Exposed districts sit on reaches that rise faster for
    # the same inflow, because the floodplain is flatter and wider.
    gain_inflow = 0.075 + exposure * 0.070
    gain_soil = 0.9 + exposure * 0.8
    gain_local = 0.012 + exposure * 0.010

    base = flood * (0.30 + 0.09 * exposure)
    seasonal_base = base * (1.0 + 0.30 * season)

    # AR(1) noise: gauge readings are autocorrelated, not independent.
    noise = np.empty(days)
    e = 0.0
    for t in range(days):
        e = 0.72 * e + rng.normal(0.0, 0.16)
        noise[t] = e

    stage = (
        seasonal_base
        + gain_inflow * routed
        + gain_soil * soil
        + gain_local * rain
        + noise
    )
    stage = np.clip(stage, 0.2, None)

    return DistrictSeries(
        dates=dates,
        rain_mm=np.round(rain, 1),
        upstream_mm=np.round(upstream, 1),
        soil=soil,
        stage_m=np.round(stage, 2),
        flood_stage_m=flood,
    )
