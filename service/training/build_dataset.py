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
