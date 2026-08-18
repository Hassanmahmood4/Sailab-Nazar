"""Seasonal flood likelihood, from observed rainfall and the damage record.

This is the one model in the service fitted on real observations. It
answers a coarser question than ``/predict`` does, and the two must never
be presented as the same claim:

    /predict   simulated daily hydrology   ->  will this district cross
                                               flood stage in 1/3/7 days
    /history   NASA POWER rainfall +       ->  does this district record a
               NDMA/PDNA damage record         major flood in a monsoon
                                               that runs this wet

Inputs, both real:

- **NASA POWER daily rainfall, 1981-2025**, pulled at all 76 district
  headquarters. 1981-2009 sets each district's climatology; 2010-2025 is
  the labelled panel.
- **NDMA / PDNA district damage record, 2010-2025**, supplying the labels.

Serving needs no live feed. Each district ships two observed season
profiles — its median monsoon and its wettest on record — so the interface
can show what a normal year and a 2022-scale year mean *for that place*.

Limits, inherited from the record and repeated wherever the number is
shown: presence-only labels (absence means no *reported* event), 24
positive district-seasons, and four event years carrying all of them.
"""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
