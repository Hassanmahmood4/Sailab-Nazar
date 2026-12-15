"""Daily rain for a district and its upstream catchment, for any date.

The model reads rain over the 30 days before the forecast date and over the
window ahead, for the district and for the rivers' catchment upstream of it.
This module finds those numbers, in order of preference:

    recorded    CHIRPS v3 satellite rainfall, 2014-12 → end of the training
                data, saved in the model file (lookups["rain_history"])
    weather     Open-Meteo: recent days and up to 16 days of forecast
                (api.open-meteo.com), older days from its archive
                (archive-api.open-meteo.com); no API key
    typical     the district's average rain for that day of the year, when
                neither covers a day (far future) or the weather service fails

Every day carries its source, so the answer can say what it was built on.
Open-Meteo is asked about a few representative points per area (saved in
lookups["rain_points"]) and the points are averaged with their weights.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

log = logging.getLogger(__name__)

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
PAST_DAYS = 92          # the forecast endpoint also returns this many recent days
FORECAST_DAYS = 16
ARCHIVE_LAG_DAYS = 6    # the archive trails today by about five days
TIMEOUT_S = float(os.environ.get("RAIN_TIMEOUT_S", "6"))
CACHE_S = 30 * 60
LIVE = os.environ.get("RAIN_LIVE", "1") != "0"


@dataclass
class Series:
    """Daily rain (mm) from start, for the district and its upstream catchment."""
    start: date
    local: list[float]
    up: list[float]
    source: list[str]   # per day: "recorded" | "weather" | "typical"

    def day(self, d: date) -> int:
        return (d - self.start).days


_cache: dict[tuple, tuple[float, dict]] = {}
_lock = threading.Lock()


def _get_json(url: str, params: dict) -> object:
    q = urllib.parse.urlencode(params, safe=",")
    req = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": "sailab-nazar-service"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
        return json.loads(r.read().decode())


def _points_daily(points: list[dict], first: date, last: date, today: date) -> dict[date, float]:
    """Weighted mean daily rain over points, from Open-Meteo, for first..last. Missing days are left out."""
    if not points or not LIVE or first > last:
        return {}
    key = (tuple((p["lat"], p["lon"]) for p in points), first, last, today)
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_S:
            return hit[1]
    lat = ",".join(str(p["lat"]) for p in points)
    lon = ",".join(str(p["lon"]) for p in points)
    w = np.array([p["w"] for p in points], dtype=float)
    out: dict[date, float] = {}
    # Recent and future days: the forecast endpoint. Older days: the archive.
    recent_from = max(first, today - timedelta(days=PAST_DAYS - 1))
    recent_to = min(last, today + timedelta(days=FORECAST_DAYS - 1))
    jobs = []
    if recent_from <= recent_to:
        jobs.append((FORECAST_URL, {"past_days": PAST_DAYS, "forecast_days": FORECAST_DAYS}, recent_from, recent_to))
    old_to = min(last, recent_from - timedelta(days=1), today - timedelta(days=ARCHIVE_LAG_DAYS))
    if first <= old_to:
        jobs.append((ARCHIVE_URL, {"start_date": first.isoformat(), "end_date": old_to.isoformat()}, first, old_to))
    for url, extra, a, b in jobs:
        data = _get_json(url, {"latitude": lat, "longitude": lon, "daily": "precipitation_sum",
                               "timezone": "Asia/Karachi", **extra})
        locs = data if isinstance(data, list) else [data]
        days = locs[0]["daily"]["time"]
        vals = np.array([[np.nan if v is None else v for v in loc["daily"]["precipitation_sum"]] for loc in locs],
                        dtype=float)
        for j, ds in enumerate(days):
            d = date.fromisoformat(ds)
            col = vals[:, j]
            ok = ~np.isnan(col)
            if a <= d <= b and ok.any():
                out[d] = float((col[ok] * w[ok]).sum() / w[ok].sum())
    with _lock:
        _cache[key] = (time.time(), out)
    return out


def series(lookups: dict, pcode: str, when: date, before: int, after: int, today: date | None = None) -> Series:
    """Rain for when-before … when+after, for one district (OCHA pcode)."""
    today = today or date.today()
    start, end = when - timedelta(days=before), when + timedelta(days=after)
    n = (end - start).days + 1
    local = [np.nan] * n
    up = [np.nan] * n
    src = ["typical"] * n

    hist = lookups.get("rain_history")
    if hist:
        h0 = date.fromisoformat(hist["start"])
        row = hist["pcodes"].index(pcode) if pcode in hist["pcodes"] else None
        if row is not None:
            L, U = hist["local"], hist["up"]
            for k in range(n):
                i = (start + timedelta(days=k) - h0).days
                if 0 <= i < L.shape[1]:
                    local[k], up[k], src[k] = float(L[row, i]), float(U[row, i]), "recorded"

    missing = [start + timedelta(days=k) for k in range(n) if src[k] == "typical"]
    if missing:
        pts = lookups.get("rain_points", {}).get(pcode)
        if pts:
            try:
                a, b = min(missing), max(missing)
                lo = _points_daily(pts["local"], a, b, today)
                hi = _points_daily(pts["upstream"], a, b, today) if pts.get("upstream") else lo
                for k in range(n):
                    d = start + timedelta(days=k)
                    if src[k] == "typical" and d in lo:
                        local[k], up[k], src[k] = lo[d], hi.get(d, lo[d]), "weather"
            except Exception as exc:  # network, timeout, bad payload: fall back to typical rain
                log.warning("rain: weather service unavailable (%s); using typical rain", exc)

    typ_l = lookups["typical_rain_mm"][pcode]
    typ_u = lookups.get("typical_up_rain_mm", {}).get(pcode, typ_l)
    for k in range(n):
        if src[k] == "typical":
            doy = (start + timedelta(days=k)).timetuple().tm_yday
            local[k], up[k] = float(typ_l[doy - 1]), float(typ_u[doy - 1])
    return Series(start, local, up, src)


def inputs(s: Series, when: date, h: int, heavy_now: bool) -> dict[str, float]:
    """The model's rain inputs. The heavy-rain box means at least 25 mm today."""
    i = s.day(when)
    L, U = s.local, s.up
    today = max(L[i], 25.0) if heavy_now else L[i]
    return {
        "rain_today": today,
        "rain_prev3": sum(L[i - 2:i]) + today,
        "rain_prev7": sum(L[i - 6:i]) + today,
        "rain_prev30": sum(L[i - 29:i]) + today,
        "rain_next": sum(L[i + 1:i + h + 1]),
        "up_prev3": sum(U[i - 2:i + 1]),
        "up_prev7": sum(U[i - 6:i + 1]),
        "up_next": sum(U[i + 1:i + h + 1]),
    }
