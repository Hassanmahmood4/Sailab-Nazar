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
