"""Fit the seasonal model on observed rainfall, and pick the best honest one.

    python -m training.train_seasonal

Candidates are scored by leave-one-season-out PR AUC — every fold holds out
a whole monsoon, so a district's 2022 row is never scored by a model that
saw its neighbours' 2022 rows. PR AUC, not accuracy: 2% of district-seasons
flood, so "no flood, ever" scores 98% accurate and is worth nothing. A
confusion matrix at the best-F1 threshold is reported at the end anyway,
because that is what people mean when they ask.

Feature sets are deliberately small. Twenty-odd positives will let a wide
model memorise the four event years and report a number that means nothing
out of sample.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
