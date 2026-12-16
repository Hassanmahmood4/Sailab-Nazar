"""Daily river flow at a district's main river, for any date.

The model reads how much water the district's main river carries today compared with normal,
whether it is rising, and the highest flow expected in the window. This module finds the daily
flow (m³/s), in order of preference:

    recorded    GloFAS v4 reanalysis, 2014-12 → end of the training data, saved in the model file
                (lookups["flow_history"])
    forecast    Open-Meteo's flood API (GloFAS): recent days and the GloFAS forecast; older days
                by date range; no API key
    typical     the river's usual flow for that day of the year (lookups["flow_typical"]), when
                neither covers a day or the flood API fails

Districts without a river in GloFAS (lookups["flow_points"] has no entry) have no flow: the model
reads rain alone for them.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from dataclasses import dataclass
from datetime import date, timedelta

from . import rain

log = logging.getLogger(__name__)

FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"
PAST_DAYS = 31          # recent days asked of the flood API: the model reads 3 back
FORECAST_DAYS = 8       # today plus the longest window (7)
BEFORE, AFTER = 3, 7
CACHE_S = 60 * 60
FLOW_INPUTS = ("q_level", "q_anom", "q_rise3", "q_next")


@dataclass
class Series:
    """Daily flow (m³/s) from start."""
    start: date
    q: list[float]
    source: list[str]   # per day: "recorded" | "forecast" | "typical"

    def day(self, d: date) -> int:
        return (d - self.start).days


_cache: dict[tuple, tuple[float, dict]] = {}
_lock = threading.Lock()


def _fetch(point: dict, extra: dict, key: tuple) -> dict[date, float]:
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_S:
            return hit[1]
    data = rain._get_json(FLOOD_URL, {"latitude": point["lat"], "longitude": point["lon"],
                                      "daily": "river_discharge", **extra})
    d = (data[0] if isinstance(data, list) else data)["daily"]
    out = {date.fromisoformat(t): float(v) for t, v in zip(d["time"], d["river_discharge"]) if v is not None}
    with _lock:
        _cache[key] = (time.time(), out)
    return out


def _live(point: dict, first: date, last: date, today: date) -> dict[date, float]:
    if not rain.LIVE or first > last:
        return {}
    out: dict[date, float] = {}
    recent_from = today - timedelta(days=PAST_DAYS - 1)
    recent_to = today + timedelta(days=FORECAST_DAYS - 1)
    if first <= recent_to and last >= recent_from:      # one request per river per day, shared by every forecast
        got = _fetch(point, {"past_days": PAST_DAYS - 1, "forecast_days": FORECAST_DAYS},
                     ("recent", point["lat"], point["lon"], today))
        out.update({d: v for d, v in got.items() if first <= d <= last})
    old_to = min(last, recent_from - timedelta(days=1))
    if first <= old_to:
        out.update(_fetch(point, {"start_date": first.isoformat(), "end_date": old_to.isoformat()},
                          ("range", point["lat"], point["lon"], first, old_to)))
    return out


def series(lookups: dict, pcode: str, when: date, today: date | None = None) -> Series | None:
    """Flow for when-3 … when+7 at the district's main river, or None if it has none."""
    point = (lookups.get("flow_points") or {}).get(pcode)
    if not point:
        return None
    today = today or date.today()
    start = when - timedelta(days=BEFORE)
    n = BEFORE + AFTER + 1
    q = [math.nan] * n
    src = ["typical"] * n

    hist = lookups.get("flow_history")
    if hist and pcode in hist["pcodes"]:
        h0, row, Q = date.fromisoformat(hist["start"]), hist["pcodes"].index(pcode), hist["q"]
        for k in range(n):
            i = (start + timedelta(days=k) - h0).days
            if 0 <= i < Q.shape[1] and Q[row, i] == Q[row, i]:
                q[k], src[k] = float(Q[row, i]), "recorded"

    missing = [start + timedelta(days=k) for k in range(n) if src[k] == "typical"]
    if missing:
        try:
            got = _live(point, min(missing), max(missing), today)
            for k in range(n):
                d = start + timedelta(days=k)
                if src[k] == "typical" and d in got:
                    q[k], src[k] = got[d], "forecast"
        except Exception as exc:  # network, timeout, bad payload: typical flow stands in
            log.warning("flow: flood service unavailable (%s); using typical flow", exc)

    typical = lookups["flow_typical"][pcode]
    for k in range(n):
        if src[k] == "typical":
            q[k] = float(typical[(start + timedelta(days=k)).timetuple().tm_yday - 1])
    return Series(start, q, src)


def inputs(lookups: dict, pcode: str, s: Series | None, when: date, h: int) -> dict[str, float]:
    """The model's flow inputs (log ratios), and the raw m³/s for the wording. NaN when there is no river."""
    if s is None:
        return {k: math.nan for k in FLOW_INPUTS}
    i = s.day(when)
    med = lookups["flow_median"][pcode] + 1.0
    today = s.q[i]
    ahead = max(s.q[i:i + h + 1])
    typical = lookups["flow_typical"][pcode][when.timetuple().tm_yday - 1]
    v = {
        "q_level": math.log((today + 1) / med),
        "q_anom": math.log((today + 1) / (typical + 1)),
        "q_rise3": math.log((today + 1) / (s.q[i - 3] + 1)),
        "q_next": math.log((ahead + 1) / med),
        "flow_today_cms": today, "flow_ahead_cms": ahead, "flow_typical_cms": float(typical),
    }
    return v
