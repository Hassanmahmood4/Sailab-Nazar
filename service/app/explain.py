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
