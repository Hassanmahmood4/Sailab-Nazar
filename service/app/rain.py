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

Open-Meteo's free tier counts every location, and every two weeks of days, as
a separate call, and Vercel's outgoing addresses are shared. So each request
asks only for the heaviest few points and the days the model reads (30 back,
8 ahead), one answer per area per day is cached and reused by every forecast,
and a refusal (429) is retried once before falling back to typical rain.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

log = logging.getLogger(__name__)

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
PAST_DAYS = 31          # recent days asked of the forecast endpoint: the model reads 30 back
FORECAST_DAYS = 8       # days ahead: today plus the longest window (7)
MAX_POINTS = {"local": 2, "upstream": 4}
ARCHIVE_LAG_DAYS = 6    # the archive trails today by about five days
TIMEOUT_S = float(os.environ.get("RAIN_TIMEOUT_S", "6"))
CACHE_S = 60 * 60
RETRY_AFTER_S = 1.5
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
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 2:
                raise
            time.sleep(RETRY_AFTER_S)


def heaviest(points: list[dict] | None, k: int) -> list[dict]:
    """The k points that stand for the most area, weights summing to one."""
    if not points:
        return []
    top = sorted(points, key=lambda p: p["w"], reverse=True)[:k]
    total = sum(p["w"] for p in top) or 1.0
    return [{**p, "w": p["w"] / total} for p in top]


def _fetch(url: str, points: list[dict], extra: dict, key: tuple) -> dict[date, float]:
    """One Open-Meteo request for all points, weighted mean per day; cached by key."""
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_S:
            return hit[1]
    data = _get_json(url, {"latitude": ",".join(str(p["lat"]) for p in points),
                           "longitude": ",".join(str(p["lon"]) for p in points),
                           "daily": "precipitation_sum", "timezone": "Asia/Karachi", **extra})
    locs = data if isinstance(data, list) else [data]
    # One answer per point, in order; if the count ever differs, weigh what came back equally.
    w = np.array([p["w"] for p in points], dtype=float) if len(locs) == len(points) else np.ones(len(locs))
    vals = np.array([[np.nan if v is None else v for v in loc["daily"]["precipitation_sum"]] for loc in locs],
                    dtype=float)
    out = {}
    for j, ds in enumerate(locs[0]["daily"]["time"]):
        col = vals[:, j]
        ok = ~np.isnan(col)
        if ok.any():
            out[date.fromisoformat(ds)] = float((col[ok] * w[ok]).sum() / w[ok].sum())
    with _lock:
        _cache[key] = (time.time(), out)
    return out


def _points_daily(points: list[dict], first: date, last: date, today: date) -> dict[date, float]:
    """Weighted mean daily rain over points, from Open-Meteo, for first..last. Missing days are left out."""
    if not points or not LIVE or first > last:
        return {}
    where = tuple((p["lat"], p["lon"]) for p in points)
    out: dict[date, float] = {}
    # Recent and future days: one fixed request per area per day (today-30 … today+7), shared by every forecast.
    recent_from = today - timedelta(days=PAST_DAYS - 1)
    recent_to = today + timedelta(days=FORECAST_DAYS - 1)
    if first <= recent_to and last >= recent_from:
        got = _fetch(FORECAST_URL, points, {"past_days": PAST_DAYS - 1, "forecast_days": FORECAST_DAYS},
                     ("recent", where, today))
        out.update({d: v for d, v in got.items() if first <= d <= last})
    # Older days (past the recorded rain, before the recent window): the archive, only the days asked for.
    old_to = min(last, recent_from - timedelta(days=1), today - timedelta(days=ARCHIVE_LAG_DAYS))
    if first <= old_to:
        got = _fetch(ARCHIVE_URL, points, {"start_date": first.isoformat(), "end_date": old_to.isoformat()},
                     ("archive", where, first, old_to))
        out.update(got)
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
                lo = _points_daily(heaviest(pts["local"], MAX_POINTS["local"]), a, b, today)
                up_pts = heaviest(pts.get("upstream"), MAX_POINTS["upstream"])
                hi = _points_daily(up_pts, a, b, today) if up_pts else lo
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
