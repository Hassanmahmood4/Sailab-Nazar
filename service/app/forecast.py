"""Turn the dashboard form into a forecast.

The form gives province, district, date, window (24h / 3d / 7d) and whether
heavy rain is falling now. Everything else comes from the tables the
notebook saved inside the model file (``bundle.extras["lookups"]``):

    river / plains model   learned from satellite flood maps (Copernicus GFM)
    flash / urban model    learned from disaster records (EM-DAT)

The answer is the higher of the two, and says which kind of flood it is.
A longer window never shows a lower chance than a shorter one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from .model import Bundle, occlusion

HORIZON_DAYS = {"24h": 1, "3d": 3, "7d": 7}
WINDOW_PROSE = {1: "the next 24 hours", 3: "the next 3 days", 7: "the next 7 days"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

PROVINCES = {
    "punjab": "Punjab", "sindh": "Sindh", "kp": "Khyber Pakhtunkhwa", "balochistan": "Balochistan",
    "ajk": "Azad Kashmir", "gb": "Gilgit Baltistan", "ict": "Islamabad",
}

# Dashboard names that differ from the OCHA district list, or cover several OCHA districts.
ALIASES = {
    ("punjab", "layyah"): ["Leiah"],
    ("sindh", "qambar shahdadkot"): ["Kambar Shahdad Kot"],
    ("sindh", "shaheed benazirabad"): ["Shaheed Benazir Abad"],
    ("sindh", "karachi"): ["Central Karachi", "East Karachi", "Korangi Karachi",
                           "Malir Karachi", "South Karachi", "West Karachi"],
    ("kp", "dera ismail khan"): ["D. I. Khan"],
    ("kp", "kohistan"): ["Kohistan Upper", "Kohistan Lower", "Kolai Palas Kohistan"],
    ("kp", "dir lower"): ["Lower Dir"],
    ("kp", "chitral"): ["Chitral Upper", "Chitral Lower"],
    ("balochistan", "naseerabad"): ["Nasirabad"],
    ("gb", "diamer"): ["Diamir"],
}

# Wide river beds that fill every summer: satellites count the normal spread as flooding.
RIVER_SPREAD = {"Bhakkar", "Leiah", "Khushab", "Lakki Marwat"}

LEVELS = ((35.0, "Severe"), (15.0, "High"), (5.0, "Medium"), (0.0, "Low"))


class UnknownDistrict(LookupError):
    pass


class NotAFloodModel(RuntimeError):
    """The loaded bundle has no lookup tables, so the form cannot be turned into features."""


def level_for(probability_pct: float) -> str:
    return next(name for cut, name in LEVELS if probability_pct >= cut)


@dataclass
class Score:
    probability: float          # 0–1
    kind: str                   # "river" | "flash"
    pcode: str
    horizon_days: int
    contributions: dict[str, float]
    values: dict[str, float]


def resolve(bundle: Bundle, province: str, district: str) -> list[str]:
    lookups = _lookups(bundle)
    label = PROVINCES.get(province)
    if label is None:
        raise UnknownDistrict(f"Unknown province: {province}")
    wanted = ALIASES.get((province, district.casefold()), [district])
    by_name = {(d["province"], d["district"].casefold()): p for p, d in lookups["districts"].items()}
    pcodes = [by_name[(label, n.casefold())] for n in wanted if (label, n.casefold()) in by_name]
    if not pcodes:
        raise UnknownDistrict(f"{district} ({label}) is not in the model's district table.")
    return pcodes


def _lookups(bundle: Bundle) -> dict:
    lookups = bundle.extras.get("lookups")
    if not lookups:
        raise NotAFloodModel("The loaded model has no district lookup tables; retrain it with the flood notebook.")
    return lookups


def typical_rain(lookups: dict, pcode: str, doy: int, days: range) -> list[float]:
    series = lookups["typical_rain_mm"][pcode]
    return [float(series[(doy + k - 1) % 366]) for k in days]


def river_values(lookups: dict, pcode: str, doy: int, month: int, h: int, heavy: bool) -> dict[str, float]:
    d = lookups["districts"][pcode]
    return {
        "horizon_days": float(h), "heavy_rain_now": float(heavy), "day_of_year": float(doy),
        "typical_rain_mm": sum(typical_rain(lookups, pcode, doy, range(1, h + 1))),
        "district_flood_rate": d["flood_rate"], "district_season_rate": d["season_rate"][month - 1],
        "lat": d["lat"], "lon": d["lon"], "area_sqkm": d["area_sqkm"],
    }


def flash_values(lookups: dict, pcode: str, doy: int, month: int, h: int, heavy: bool) -> dict[str, float]:
    season = math.log(lookups["flash_month_share"][str(month)] if str(month) in lookups["flash_month_share"]
                      else lookups["flash_month_share"][month])
    rain = sum(typical_rain(lookups, pcode, doy, range(1, h + 1)))
    return {
        "log_district_rate": math.log(lookups["flash_district_rate"][pcode]), "log_season": season,
        "heavy_rain_now": float(heavy), "log_horizon": math.log(h), "log_typical_rain": math.log1p(rain),
        "heavy_x_season": float(heavy) * season,
    }


def score_all(bundle: Bundle, pcodes: list[str], when: date, heavy: bool) -> dict[int, Score]:
    """Best score for each window, after making longer windows at least as likely as shorter ones.

    A dashboard district that covers several OCHA districts (Karachi, Chitral, Kohistan)
    gets the average of its parts, and the explanation of the part closest to that average.
    """
    lookups = _lookups(bundle)
    flash = bundle.extras.get("flash")
    doy, month = when.timetuple().tm_yday, when.month
    models = [("river", bundle.model, bundle.feature_names, bundle.medians, river_values)]
    if flash:
        models.append(("flash", flash["model"], [f["name"] for f in flash["features"]], flash["medians"], flash_values))
    best: dict[int, Score] = {}
    for h in sorted(HORIZON_DAYS.values()):
        candidates = []
        for kind, mdl, names, medians, make in models:
            parts = []
            for pc in pcodes:
                v = make(lookups, pc, doy, month, h, heavy)
                p, c = occlusion(mdl, names, medians, v)
                parts.append(Score(p, kind, pc, h, c, v))
            mean = sum(x.probability for x in parts) / len(parts)
            rep = min(parts, key=lambda x: abs(x.probability - mean))
            candidates.append(Score(mean, kind, rep.pcode, h, rep.contributions, rep.values))
        top = max(candidates, key=lambda s: s.probability)
        shorter = [best[k] for k in best if k < h]
        if shorter and shorter[-1].probability > top.probability:
            top = shorter[-1]
        best[h] = top
    return best


def factors(bundle: Bundle, s: Score, district_name: str, when: date, heavy: bool) -> list[dict]:
    """The winning model's contributions, merged and worded for people."""
    c = s.contributions
    month = MONTHS[when.month - 1]
    lookups = _lookups(bundle)
    d = lookups["districts"][s.pcode]
    rain = sum(typical_rain(lookups, s.pcode, when.timetuple().tm_yday, range(1, s.horizon_days + 1)))
    window = WINDOW_PROSE[s.horizon_days]
    heavy_text = "Heavy rain falling in the area now" if heavy else "No heavy rain reported right now"
    if s.kind == "river":
        seen = d["observed_monthly_flood_share"][when.month - 1]
        seen_text = (f"Satellites saw {d['district']} flooded in {seen * 100:.0f}% of {month} weeks, 2015–2025"
                     if seen == seen and seen > 0.005 else f"Satellites rarely saw {d['district']} flooded in {month}")
        groups = {
            heavy_text: ["heavy_rain_now"],
            seen_text: ["district_season_rate"],
            f"How often {district_name} floods across the year": ["district_flood_rate"],
            f"Time of year: {month}": ["day_of_year"],
            f"About {rain:.0f} mm of rain is typical here over {window}": ["typical_rain_mm"],
            "Where the district lies and its size": ["lat", "lon", "area_sqkm"],
            f"Looking {window.removeprefix('the ')}": ["horizon_days"],
        }
    else:
        groups = {
            heavy_text: ["heavy_rain_now", "heavy_x_season"],
            f"Flood disasters recorded in {district_name} since 2001 (EM-DAT)": ["log_district_rate"],
            f"{month} is {'a peak' if c.get('log_season', 0) > 0 else 'a quiet'} month for flash and city floods":
                ["log_season"],
            f"About {rain:.0f} mm of rain is typical here over {window}": ["log_typical_rain"],
            f"Looking {window.removeprefix('the ')}": ["log_horizon"],
        }
    rows = [(text, sum(c.get(n, 0.0) for n in names)) for text, names in groups.items()]
    rows = [(t, v) for t, v in rows if abs(v) > 1e-6]
    top = max((abs(v) for _, v in rows), default=0.0) or 1.0
    rows.sort(key=lambda r: abs(r[1]), reverse=True)
    return [
        {"text": t, "direction": "raises" if v > 0 else "lowers",
         "weight": round(max(0.08, abs(v) / top), 3), "points": round(v * 100, 2)}
        for t, v in rows[:4]
    ]


def forecast(bundle: Bundle, province: str, district: str, horizon: str, heavy: bool, when: date) -> dict:
    lookups = _lookups(bundle)
    pcodes = resolve(bundle, province, district)
    h = HORIZON_DAYS[horizon]
    scores = score_all(bundle, pcodes, when, heavy)
    s = scores[h]
    pct = round(s.probability * 100, 1)
    doy = when.timetuple().tm_yday

    # Typical rain: the week before, then the window ahead (averaged over merged districts).
    past, ahead = range(-6, 1), range(1, h + 1)
    def mean(days):
        series = [typical_rain(lookups, pc, doy, days) for pc in pcodes]
        return [sum(col) / len(col) for col in zip(*series)]
    rainfall = [
        {"day": date.fromordinal(when.toordinal() + k).isoformat(), "mm": round(mm, 1), "ahead": k > 0}
        for days in (past, ahead) for k, mm in zip(days, mean(days))
    ]

    months = []
    for m in range(12):
        vals = [lookups["districts"][pc]["observed_monthly_flood_share"][m] for pc in pcodes]
        vals = [v for v in vals if v == v]  # drop NaN (never observed)
        months.append({"month": MONTHS[m][:3], "pct": round(100 * sum(vals) / len(vals), 1) if vals else None})

    names = [lookups["districts"][pc]["district"] for pc in pcodes]
    notes = []
    if s.kind == "flash":
        notes.append("Flash and city flood risk comes from disaster records (EM-DAT). "
                     "Read it as elevated or not, rather than exact odds.")
    else:
        notes.append("River and plains flood risk comes from satellite flood maps, 2015–2025.")
    if RIVER_SPREAD & set(names):
        notes.append("Satellites also count the river's normal summer spread over its bed here, "
                     "so this district reads higher than its disaster record.")
    if when.month in (11, 12, 1, 2, 3, 4) and pct < 1:
        notes.append("Outside the monsoon, floods are rare almost everywhere.")

    return {
        "level": level_for(pct),
        "probability": pct,
        "kind": s.kind,
        "horizon_probabilities": {k: round(scores[v].probability * 100, 1) for k, v in HORIZON_DAYS.items()},
        "factors": factors(bundle, s, district, when, heavy),
        "rainfall": rainfall,
        "flood_months": months,
        "notes": notes,
        "date": when.isoformat(),
        "districts": names,
    }
