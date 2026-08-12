"""Train and calibrate the flood-risk classifier.

    python -m training.train

Two decisions matter more than the estimator choice:

**The split is temporal, not random.** Rows from the same district on
consecutive days are near-identical, and wet years cluster. A random split
would leak the answer across the boundary and report an AUC that means
nothing. Train is the earliest years, calibration the middle, test the most
recent — the only arrangement that answers "would this have worked on a
season it had never seen".

**Every feature is constrained monotone in risk.** Left free, the model
finds effects that are true of the data but indefensible in an interface:
that reporting heavy rain on the ground *lowers* your risk, for instance,
because the rain has already been counted in the seven-day totals and a
storm overhead can mean the crest has passed. Real, and unusable — the
dashboard offers that toggle to the public, and an input that reduces the
number when you report worse conditions destroys trust in the whole
instrument. ``monotonic_cst`` forbids it, which also makes the explanation
layer's polarity guard true by construction rather than by filtering.

**Probabilities are calibrated.** The interface prints "58% chance of
crossing flood stage" and derives the risk level from that number, so it has
to mean what it says. A raw gradient-boosted score is ranked well but
poorly calibrated, so an isotonic layer is fitted on the held-out middle
years and the Brier score and reliability table are reported on test.

Both the model and the training medians are written to the bundle: the
medians are the baseline that ``app/explain.py`` occludes against when it
works out which readings moved a given answer.
"""

from __future__ import annotations

import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
