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

ROOT = Path(__file__).resolve().parents[1]

# PDF core fonts are latin-1 only, which would mangle the em dashes and
# middle dots this project's copy uses. Embed real Unicode faces where they
# exist (macOS paths) and fall back to the core fonts elsewhere — the
# report still renders, it just loses the punctuation.
SANS = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
SANS_BOLD = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
MONO = Path("/System/Library/Fonts/Monaco.ttf")
EMBEDDED = SANS.exists() and SANS_BOLD.exists() and MONO.exists()

SANS_NAME = "Sans" if EMBEDDED else "Helvetica"
MONO_NAME = "Mono" if EMBEDDED else "Courier"


def ascii_fallback(text: str) -> str:
    """Only used when no Unicode font could be embedded."""
    return text.replace("\u2014", "-").replace("\u00b7", "-").replace("\u2019", "'")


DISTRICTS = json.loads((ROOT / "app" / "data" / "districts.json").read_text())

HORIZONS = [("24h", "24 hours"), ("3d", "3 days"), ("7d", "1 week")]
