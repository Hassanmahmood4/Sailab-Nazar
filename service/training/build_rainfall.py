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
