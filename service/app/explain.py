"""Why the model said what it said.

The interface promises that a level never ships alone, so the factors
beside it have to be derived from the model rather than written by hand.
If they were hand-written thresholds they would eventually disagree with
the number they sit next to, and the explanation would be a decoration.

Method: occlusion against the training median. For each feature, replace
just that value with the median seen in training, re-score, and measure how
far the probability moves.

    contribution(f) = p(actual) - p(actual with f set to its median)

Positive means this reading pushed the risk up relative to a typical day;
negative means it held it down. Magnitudes are normalised against the
largest contributor to give the 0–1 weight the interface draws its bars
from.

This is a one-at-a-time ablation, so it attributes an interaction to
whichever feature is removed rather than splitting it the way Shapley
values would. That is the trade accepted here: it needs one extra
prediction per feature and no additional dependency, and for ten
independent-ish readings it orders them the same way in practice. If exact
attribution ever matters more than latency, swap this for ``shap``'s
``TreeExplainer`` — the rest of the module would not change.

Phrasing is chosen by comparing the value to that same median, and a
factor is only shown when the model's sign agrees with the direction the
reading itself points — every feature here is monotone in risk by physics,
so more rain, wetter ground, or a higher river can only push risk up.

Disagreements do get produced, and they are not always noise: a river that
rose half a metre three days ago may have already passed its crest, so the
model can legitimately read a *rise* as lowering three-day risk once the
upstream rainfall is accounted for. That is real, and it is still dropped
here, because "the river has risen 0.5 m — lowers risk" reads as a bug to
someone who did not see the interaction. A dropped line costs less trust
than a line that appears to contradict itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

from .districts import District
from .features import FEATURES, FeatureRow
from .providers import Observation

# Below this, a factor is noise and listing it would imply a precision the
# model does not have.
MIN_ABS_CONTRIBUTION = 0.004

MAX_FACTORS = 4

# Every feature is monotone in risk: a larger value can only mean more
# danger, never less. Used to drop attributions whose sign disagrees with
# the reading — see the module docstring for why those are suppressed.
RISK_INCREASING: frozenset[str] = frozenset(FEATURES)


@dataclass(frozen=True)
class Factor:
    text: str
    direction: str  # "raises" | "lowers"
    weight: float


@dataclass(frozen=True)
class Context:
    """Everything the sentence templates may mention."""

    district: District
    observation: Observation
    horizon: str


HORIZON_PROSE = {
    "24h": "the next 24 hours",
    "3d": "the next 3 days",
    "7d": "the next 7 days",
}

WINDOW = {"24h": "A 24-hour window", "3d": "A 3-day window", "7d": "A 7-day window"}

# One template per feature: (above-median phrasing, at-or-below phrasing).
# Sentences name readings, never feature columns — "142 mm of rain", not
# "rain_upstream_7d_mm = 142".
Phrase = Callable[[Context], str]

TEMPLATES: dict[str, tuple[Phrase, Phrase]] = {
    # Phrased around "stage on the …" rather than "the … is": several
    # districts are governed by two channels ("Chenab and Indus"), and the
    # verb agreement breaks on those.
    "stage_ratio": (
        lambda c: (
            f"Stage on the {c.district.river} is {c.observation.stage_m:.1f} m against a "
            f"{c.observation.flood_stage_m:.1f} m flood stage"
        ),
        lambda c: (
            f"Stage on the {c.district.river} is well down, at {c.observation.stage_m:.1f} m "
            f"of a {c.observation.flood_stage_m:.1f} m flood stage"
        ),
    ),
    "stage_rise_3d_m": (
        lambda c: (
            f"The river has risen {c.observation.stage_m - c.observation.stage_3d_ago_m:.1f} m "
            "in the past three days"
        ),
        lambda c: (
            f"The river has fallen {abs(c.observation.stage_m - c.observation.stage_3d_ago_m):.1f} m "
            "in the past three days"
        ),
    ),
    "rain_district_7d_mm": (
        lambda c: (
            f"{c.observation.rain_district_7d_mm:.0f} mm of rain fell on the district "
            "in the past week"
        ),
        lambda c: (
            f"Only {c.observation.rain_district_7d_mm:.0f} mm of rain fell on the district "
            "in the past week"
        ),
    ),
    "rain_upstream_7d_mm": (
        lambda c: (
            f"{c.observation.rain_upstream_7d_mm:.0f} mm of rain fell on the catchment "
            "upstream in the past week"
        ),
        lambda c: (
            f"The catchment upstream stayed dry, with {c.observation.rain_upstream_7d_mm:.0f} mm "
            "in the past week"
        ),
    ),
    "rain_forecast_mm": (
        lambda c: (
            f"{c.observation.rain_forecast_mm:.0f} mm more is forecast over "
            f"{HORIZON_PROSE[c.horizon]}"
        ),
        lambda c: (
            f"Little further rain is forecast over {HORIZON_PROSE[c.horizon]}, "
            f"about {c.observation.rain_forecast_mm:.0f} mm"
        ),
    ),
    "soil_saturation": (
        lambda c: (
            f"The ground is already {min(c.observation.soil_saturation, 1.0):.0%} saturated, "
            "so new rain runs off instead of soaking in"
        ),
        lambda c: "The ground is dry enough to absorb the first of any new rain",
    ),
    "exposure": (
        lambda c: f"Low-lying ground on the floodplain of the {c.district.river}",
        lambda c: f"Higher ground, set back from the {c.district.river}",
    ),
    "horizon_days": (
        lambda c: (
            f"Looking {HORIZON_PROSE[c.horizon]} gives the river more chances to crest"
        ),
        lambda c: f"{WINDOW[c.horizon]} leaves less time for a crest to arrive",
    ),
    "season_weight": (
        lambda c: "Peak monsoon window for this catchment",
        lambda c: "Outside the main monsoon window for this catchment",
    ),
    "heavy_rain_now": (
        lambda c: "Heavy rain reported in the district right now",
        lambda c: "No heavy rain reported in the district right now",
    ),
}


def contributions(
    model,
    row: FeatureRow,
    medians: dict[str, float],
) -> tuple[float, dict[str, float]]:
    """Probability, and each feature's occlusion contribution to it."""
    vector = np.array(row.to_vector(), dtype=float)

    # One batch: the actual row first, then one row per occluded feature.
    batch = np.repeat(vector[None, :], len(FEATURES) + 1, axis=0)
    for i, name in enumerate(FEATURES, start=1):
        batch[i, i - 1] = medians[name]

    probabilities = model.predict_proba(batch)[:, 1]
    actual = float(probabilities[0])
    return actual, {
        name: actual - float(probabilities[i])
        for i, name in enumerate(FEATURES, start=1)
    }


def to_factors(
    contributions_by_feature: dict[str, float],
    row: FeatureRow,
    medians: dict[str, float],
    context: Context,
) -> list[Factor]:
    """Turn contributions into at most four plain-language lines."""
    values = dict(zip(FEATURES, row.to_vector()))

    def agrees(name: str, contribution: float) -> bool:
        """Does the model's sign match the direction the reading points?"""
        above = values[name] > medians[name]
        raises = contribution > 0
        return (above == raises) if name in RISK_INCREASING else True

    ranked = sorted(
        (
            (name, contribution)
            for name, contribution in contributions_by_feature.items()
            if agrees(name, contribution)
        ),
        key=lambda kv: abs(kv[1]),
        reverse=True,
    )
    strong = [(f, c) for f, c in ranked if abs(c) >= MIN_ABS_CONTRIBUTION]

    # Always say something: on a quiet day out of season every contribution
    # is small, and silence would read as a missing answer rather than as a
    # calm one.
    if len(strong) < 2:
        strong = ranked[:2]

    largest = max((abs(c) for _, c in strong), default=1.0) or 1.0

    factors: list[Factor] = []
    for name, contribution in strong[:MAX_FACTORS]:
        above, below = TEMPLATES[name]
        phrase = above if values[name] > medians[name] else below
        factors.append(
            Factor(
                text=phrase(context),
                direction="raises" if contribution > 0 else "lowers",
                weight=round(min(1.0, max(0.08, abs(contribution) / largest)), 3),
            )
        )
    return factors
