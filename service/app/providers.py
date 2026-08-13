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
