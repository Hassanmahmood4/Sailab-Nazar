"""Build a PDF of every district's risk level, grouped by province.

    python -m scripts.risk_report                     # needs the service running
    python -m scripts.risk_report --out ~/report.pdf

Queries the running service for all three horizons and lays the answers out
as one table per province, districts ordered most exposed first.

The caveat block on page one is not decoration. This document looks exactly
like something a reader would forward to a colleague, so it has to carry its
own provenance: which model produced it, on what date, and the fact that the
readings behind it are simulated rather than gauge observations.
"""

from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

from fpdf import FPDF
