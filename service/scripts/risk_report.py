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

# The risk ramp from DESIGN.md, converted from OKLCH to sRGB.
LEVEL_COLOR = {
    "Low": (74, 126, 82),
    "Medium": (184, 130, 24),
    "High": (216, 96, 28),
    "Severe": (178, 3, 0),
}
INK = (19, 31, 45)
INK_SOFT = (82, 99, 117)
RULE = (204, 213, 220)
BONE = (238, 244, 248)
RIVER_DEEP = (20, 66, 109)


def level_for(probability: float) -> str:
    if probability >= 70:
        return "Severe"
    if probability >= 45:
        return "High"
    if probability >= 20:
        return "Medium"
    return "Low"


def fetch(api: str, district: dict, horizon: str) -> float:
    request = urllib.request.Request(
        f"{api.rstrip('/')}/predict",
        data=json.dumps(
            {
                "province": district["province"],
                "district": district["name"],
                "horizon": horizon,
                "heavy_rain_now": False,
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)["probability"]


class Report(FPDF):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        if EMBEDDED:
            self.add_font(SANS_NAME, "", str(SANS))
            self.add_font(SANS_NAME, "B", str(SANS_BOLD))
            self.add_font(MONO_NAME, "", str(MONO))

    def _out_text(self, text: str) -> str:
        return text if EMBEDDED else ascii_fallback(text)

    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font(SANS_NAME, "B", 9)
        self.set_text_color(*INK)
        self.cell(0, 6, self._out_text("Sailab Nazar — flood risk by district"), align="L")
        self.set_font(MONO_NAME, "", 8)
        self.set_text_color(*INK_SOFT)
        self.cell(0, 6, self.issued, align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*RULE)
        self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
        self.ln(4)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font(MONO_NAME, "", 7.5)
        self.set_text_color(*INK_SOFT)
        self.cell(
            0,
            5,
            self._out_text(
                "forecasts are estimates, not warnings \u00b7 follow NDMA and your provincial PDMA"
            ),
            align="L",
        )
        self.cell(0, 5, f"{self.page_no()}", align="R")


def build(rows: dict, issued: str, model_trained_at: str, observations: str) -> Report:
    pdf = Report(orientation="P", unit="mm", format="A4")
    pdf.issued = issued
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(16, 14, 16)
    pdf.add_page()

    # ── Title ──────────────────────────────────────────────────────────
    pdf.set_font(SANS_NAME, "B", 26)
    pdf.set_text_color(*INK)
    pdf.cell(0, 12, "Flood risk by district", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(SANS_NAME, "", 11)
    pdf.set_text_color(*INK_SOFT)
    pdf.cell(
        0,
        7,
        f"Pakistan · all {len(DISTRICTS['districts'])} covered districts · issued {issued}",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # ── Provenance ─────────────────────────────────────────────────────
    pdf.set_fill_color(255, 244, 240)
    pdf.set_draw_color(*LEVEL_COLOR["Severe"])
    top = pdf.get_y()
    pdf.set_font(SANS_NAME, "B", 10)
    pdf.set_text_color(*LEVEL_COLOR["Severe"])
    pdf.set_xy(pdf.l_margin + 4, top + 4)
    pdf.cell(0, 5, "Read this before acting on anything below", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(pdf.l_margin + 4)
    pdf.set_font(SANS_NAME, "", 9)
    pdf.set_text_color(*INK)
    note = (
        f"These levels come from a model trained on simulated hydrology, and the readings behind "
        f"them are {observations} rather than river-gauge observations. They demonstrate the system; "
        f"they are not a forecast for Pakistan today and must not be used for any real decision "
        f"about evacuation, travel, or property. For live warnings follow the National Disaster "
        f"Management Authority and your provincial PDMA."
    )
    pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - 8, 4.6, note)
    bottom = pdf.get_y()
    pdf.rect(pdf.l_margin, top, pdf.w - pdf.l_margin - pdf.r_margin, bottom - top + 4)
    pdf.set_y(bottom + 9)

    # ── How to read a level ────────────────────────────────────────────
    pdf.set_font(SANS_NAME, "B", 12)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, "The four levels", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    meaning = [
        ("Low", "under 20%", "No action needed. Check again if heavy rain is forecast."),
        ("Medium", "20 to 45%", "Watch the forecast. Move valuables off the ground floor."),
        ("High", "45 to 70%", "Prepare to move. Ready livestock, documents, and a route out."),
        ("Severe", "over 70%", "Move now, before the road floods. Follow PDMA instructions."),
    ]
    for name, band, action in meaning:
        pdf.set_font(SANS_NAME, "B", 9.5)
        pdf.set_text_color(*LEVEL_COLOR[name])
        pdf.cell(20, 6, name)
        pdf.set_font(MONO_NAME, "", 8.5)
        pdf.set_text_color(*INK_SOFT)
        pdf.cell(24, 6, band)
        pdf.set_font(SANS_NAME, "", 9)
        pdf.set_text_color(*INK)
        pdf.cell(0, 6, action, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)
    pdf.set_font(SANS_NAME, "", 9)
    pdf.set_text_color(*INK_SOFT)
    pdf.multi_cell(
        0,
        4.6,
        "A district's level depends on the horizon as well as the district: a longer window gives "
        "the river more chances to cross flood stage, so a district can read Low over 24 hours and "
        "Medium over a week. All three are listed for every district.",
    )
    pdf.ln(4)

    # ── Summary ────────────────────────────────────────────────────────
    pdf.set_font(SANS_NAME, "B", 12)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, "Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    widths = [34, 32, 32, 32, 32]
    pdf.set_font(MONO_NAME, "", 8)
    pdf.set_text_color(*INK_SOFT)
    pdf.set_fill_color(*BONE)
    for width, head in zip(widths, ["horizon", "low", "medium", "high", "severe"]):
        pdf.cell(width, 7, head, border=0, fill=True)
    pdf.ln()

    for key, label in HORIZONS:
        counts = {"Low": 0, "Medium": 0, "High": 0, "Severe": 0}
        for district in DISTRICTS["districts"]:
            counts[level_for(rows[key][district["name"]])] += 1
        pdf.set_font(SANS_NAME, "B", 9)
        pdf.set_text_color(*INK)
        pdf.cell(widths[0], 7, label)
        pdf.set_font(MONO_NAME, "", 9)
        for index, name in enumerate(["Low", "Medium", "High", "Severe"], start=1):
            pdf.set_text_color(*(LEVEL_COLOR[name] if counts[name] else INK_SOFT))
            pdf.cell(widths[index], 7, str(counts[name]))
        pdf.ln()
        pdf.set_draw_color(*RULE)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + sum(widths), pdf.get_y())

    # ── Per-province tables ────────────────────────────────────────────
    for province in DISTRICTS["provinces"]:
        members = [d for d in DISTRICTS["districts"] if d["province"] == province["id"]]
        if not members:
            continue
        members.sort(key=lambda d: rows["7d"][d["name"]], reverse=True)

        needed = 24 + len(members) * 7
        if pdf.get_y() + needed > pdf.h - 24:
            pdf.add_page()
        else:
            pdf.ln(9)

        pdf.set_font(SANS_NAME, "B", 13)
        pdf.set_text_color(*RIVER_DEEP)
        pdf.cell(0, 8, province["label"], new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(MONO_NAME, "", 8)
        pdf.set_text_color(*INK_SOFT)
        pdf.cell(
            0,
            5,
            f"{len(members)} districts · ordered by one-week risk",
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1)

        col = [42, 34, 26, 26, 26, 26]
        pdf.set_font(MONO_NAME, "", 7.5)
        pdf.set_text_color(*INK_SOFT)
        pdf.set_fill_color(*BONE)
        for width, head in zip(
            col, ["district", "governing channel", "24 hours", "3 days", "1 week", "exposure"]
        ):
            pdf.cell(width, 6, head, fill=True)
        pdf.ln()

        for district in members:
            if pdf.get_y() > pdf.h - 26:
                pdf.add_page()
                pdf.set_font(MONO_NAME, "", 7.5)
                pdf.set_text_color(*INK_SOFT)
                pdf.set_fill_color(*BONE)
                for width, head in zip(
                    col,
                    ["district", "governing channel", "24 hours", "3 days", "1 week", "exposure"],
                ):
                    pdf.cell(width, 6, head, fill=True)
                pdf.ln()

            pdf.set_font(SANS_NAME, "B", 9)
            pdf.set_text_color(*INK)
            pdf.cell(col[0], 6.6, district["name"])

            pdf.set_font(SANS_NAME, "", 7.5)
            pdf.set_text_color(*INK_SOFT)
            channel = district["river"]
            if pdf.get_string_width(channel) > col[1] - 2:
                while pdf.get_string_width(channel + "...") > col[1] - 2 and len(channel) > 4:
                    channel = channel[:-1]
                channel += "..."
            pdf.cell(col[1], 6.6, channel)

            for index, (key, _) in enumerate(HORIZONS, start=2):
                probability = rows[key][district["name"]]
                level = level_for(probability)
                pdf.set_font(SANS_NAME, "B", 8)
                pdf.set_text_color(*LEVEL_COLOR[level])
                pdf.cell(col[index], 6.6, f"{level} {probability:g}%")

            pdf.set_font(MONO_NAME, "", 7.5)
            pdf.set_text_color(*INK_SOFT)
            pdf.cell(col[5], 6.6, f"{district['exposure']:.2f}")
            pdf.ln()
            pdf.set_draw_color(*RULE)
            pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + sum(col), pdf.get_y())

    # ── Method ─────────────────────────────────────────────────────────
    pdf.add_page()
    pdf.set_font(SANS_NAME, "B", 13)
    pdf.set_text_color(*INK)
    pdf.cell(0, 9, "How these numbers were produced", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.set_font(SANS_NAME, "", 9.5)
    pdf.set_text_color(*INK)

    for heading, body in [
        (
            "Model",
            "A gradient-boosted classifier (scikit-learn HistGradientBoostingClassifier, 516 trees) "
            "with an isotonic calibration layer, reading ten inputs: river stage against flood "
            "stage, three-day stage change, rainfall over the district and over the catchment "
            "upstream, forecast rainfall across the horizon, soil saturation, floodplain exposure, "
            "horizon length, monsoon phase, and any heavy rain reported on the ground. Every input "
            "is constrained monotone in risk, so worse conditions can never lower the answer. "
            f"Model trained {model_trained_at}.",
        ),
        (
            "What the percentage means",
            "The probability that the district crosses its flood stage at least once inside the "
            "horizon. It is calibrated: across held-out years, cases the model put at 40% flooded "
            "about 40% of the time.",
        ),
        (
            "Measured performance",
            "On 81,356 held-out cases from years the model never saw: ROC AUC 0.980, PR AUC 0.583 "
            "against a 2.23% base rate, Brier score 0.0132 against 0.0218 for always predicting "
            "the base rate. Acting on Medium or above catches 76.1% of floods; acting only on "
            "Severe catches 21.6% but is right 85.2% of the time. Raw accuracy is 98.2%, which is "
            "not a useful figure here \u2014 always predicting 'no flood' scores 97.8%.",
        ),
        (
            "The limitation that matters",
            "All of the above measures how well the model recovers the simulated process it was "
            "trained on. Pakistan's real IRSA river telemetry and PMD rainfall archives are not "
            "part of this system yet, so none of these figures is evidence of skill against the "
            "actual Indus, and no level in this document describes real conditions on the ground.",
        ),
    ]:
        pdf.set_font(SANS_NAME, "B", 10)
        pdf.cell(0, 6, heading, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(SANS_NAME, "", 9)
        pdf.set_text_color(*INK_SOFT)
        pdf.multi_cell(0, 4.6, body)
        pdf.set_text_color(*INK)
        pdf.ln(3)

    return pdf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8010")
    parser.add_argument("--out", type=Path, default=ROOT.parent / "docs" / "flood-risk-by-district.pdf")
    args = parser.parse_args()

    try:
        with urllib.request.urlopen(f"{args.api.rstrip('/')}/health", timeout=10) as response:
            health = json.load(response)
    except urllib.error.URLError as exc:
        raise SystemExit(
            f"No service at {args.api} ({exc}). Start it:\n"
            f"  cd service && uvicorn app.main:app --port 8010"
        ) from exc

    rows: dict[str, dict[str, float]] = {}
    for key, _ in HORIZONS:
        rows[key] = {d["name"]: fetch(args.api, d, key) for d in DISTRICTS["districts"]}
        print(f"  fetched {key}")

    issued = date.today().strftime("%-d %B %Y")
    pdf = build(rows, issued, health.get("model_trained_at", "unknown"), health.get("data_source", "simulated"))
    pdf.output(str(args.out))
    print(f"\nwritten {args.out}  ({args.out.stat().st_size / 1024:.0f} KB, {pdf.page_no()} pages)")


if __name__ == "__main__":
    main()
