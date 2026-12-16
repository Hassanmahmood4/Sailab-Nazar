"""Turn the dashboard form into a forecast.

The form gives province, district, date, window (24h / 3d / 7d) and whether
heavy rain is falling now. Everything else comes from the tables the
notebook saved inside the model file (``bundle.extras["lookups"]``), and,
for models trained on rain, from app/rain.py: rain over the past 30 days and
the window ahead, in the district and upstream of it (recorded, weather
service, or typical for the season, in that order). Models trained on river
flow also get the main river's flow from app/flow.py (recorded, GloFAS
forecast, or typical).

    river / plains model   learned from satellite flood maps (Copernicus GFM)
    flash / urban model    learned from disaster records (EM-DAT)

The answer is the higher of the two, and says which kind of flood it is.
A longer window never shows a lower chance than a shorter one.
"""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
from datetime import date

from . import flow as riverflow
from . import rain as rainfall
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

# Inputs that need rain data. A model without any of them never calls the weather service.
RAIN_INPUTS = {"rain_today", "rain_prev3", "rain_prev7", "rain_prev30", "rain_next",
               "up_prev3", "up_prev7", "up_next"}
PAST_DAYS, MAX_DAYS = 29, 7


class UnknownDistrict(LookupError):
    pass


class NotAFloodModel(RuntimeError):
    """The loaded bundle has no lookup tables, so the form cannot be turned into features."""


def level_for(probability_pct: float) -> str:
    return next(name for cut, name in LEVELS if probability_pct >= cut)


LEVEL_NAMES = ("Low", "Medium", "High", "Severe")


def level_index(lookups: dict, kind: str, probability: float) -> int:
    """0 Low … 3 Severe. Each model has its own cut-offs (lookups["levels"]); older bundles share the river ones."""
    severe, high, medium = (lookups.get("levels") or {}).get(kind) or (0.35, 0.15, 0.05)
    return 3 if probability >= severe else 2 if probability >= high else 1 if probability >= medium else 0


def calibrated(lookups: dict, kind: str, p: float, contributions: dict[str, float]) -> tuple[float, dict[str, float]]:
    """The model's raw chance corrected to the flood rate actually seen (lookups["calibration"], river only),
    and each contribution re-measured on the corrected scale. Bundles without a correction pass through."""
    m = (lookups.get("calibration") or {}).get(kind)
    if not m:
        return p, contributions
    f = lambda x: float(np.interp(x, m["x"], m["y"]))
    shown = f(p)
    return shown, {k: shown - f(p - c) for k, c in contributions.items()}


def rank(lookups: dict, s: "Score") -> tuple[int, float]:
    """Order answers by level (each model against its own cut-offs), then by the chance shown, so that at the
    same level a longer window never shows a smaller number."""
    return level_index(lookups, s.kind, s.probability), s.probability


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


def river_values(lookups: dict, pcode: str, doy: int, month: int, h: int, heavy: bool,
                 r: dict[str, float] | None = None) -> dict[str, float]:
    d = lookups["districts"][pcode]
    return {
        "horizon_days": float(h), "heavy_rain_now": float(heavy), "day_of_year": float(doy),
        "typical_rain_mm": sum(typical_rain(lookups, pcode, doy, range(1, h + 1))),
        "district_flood_rate": d["flood_rate"], "district_season_rate": d["season_rate"][month - 1],
        "lat": d["lat"], "lon": d["lon"], "area_sqkm": d["area_sqkm"],
        "log_upland": d.get("log_upland", 0.0), "big_river_km": d.get("big_river_km", 0.0),
        **(r or {}),
    }


def flash_values(lookups: dict, pcode: str, doy: int, month: int, h: int, heavy: bool,
                 r: dict[str, float] | None = None) -> dict[str, float]:
    season = math.log(lookups["flash_month_share"][str(month)] if str(month) in lookups["flash_month_share"]
                      else lookups["flash_month_share"][month])
    rain = sum(typical_rain(lookups, pcode, doy, range(1, h + 1)))
    v = {
        "log_district_rate": math.log(lookups["flash_district_rate"][pcode]), "log_season": season,
        "heavy_rain_now": float(heavy), "log_horizon": math.log(h), "log_typical_rain": math.log1p(rain),
        "heavy_x_season": float(heavy) * season,
    }
    if r:
        v.update(r)  # raw millimetres and m³/s, for the wording of the reasons; the model reads only its own inputs
    if r and "rain_prev3" in r:
        for k in ("rain_today", "rain_prev3", "rain_next", "up_prev3", "up_next", "rain_prev30"):
            v["l_" + k] = math.log1p(max(0.0, r[k]))
        v["rain_x_season"] = v["l_rain_today"] * season
    return v


def needs_rain(bundle: Bundle) -> bool:
    flash = bundle.extras.get("flash") or {}
    names = set(bundle.feature_names) | {f["name"] for f in flash.get("features", [])}
    return bool(names & (RAIN_INPUTS | {"l_" + n for n in RAIN_INPUTS}))


def needs_flow(bundle: Bundle) -> bool:
    return "q_level" in set(bundle.feature_names)


def flow_series(bundle: Bundle, pcodes: list[str], when: date) -> dict[str, riverflow.Series | None] | None:
    if not needs_flow(bundle):
        return None
    lookups = _lookups(bundle)
    with ThreadPoolExecutor(max_workers=min(8, len(pcodes))) as pool:
        return dict(zip(pcodes, pool.map(lambda pc: riverflow.series(lookups, pc, when), pcodes)))


def rain_series(bundle: Bundle, pcodes: list[str], when: date) -> dict[str, rainfall.Series] | None:
    if not needs_rain(bundle):
        return None
    lookups = _lookups(bundle)
    # Karachi is six OCHA districts: ask about them side by side, not one after another.
    with ThreadPoolExecutor(max_workers=min(8, len(pcodes))) as pool:
        got = pool.map(lambda pc: rainfall.series(lookups, pc, when, PAST_DAYS, MAX_DAYS), pcodes)
        return dict(zip(pcodes, got))


def score_all(bundle: Bundle, pcodes: list[str], when: date, heavy: bool,
              rain: dict[str, rainfall.Series] | None = None,
              flows: dict[str, riverflow.Series | None] | None = None) -> dict[int, Score]:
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
                r = rainfall.inputs(rain[pc], when, h, heavy) if rain else {}
                if flows is not None:
                    r = {**r, **riverflow.inputs(lookups, pc, flows[pc], when, h)}
                v = make(lookups, pc, doy, month, h, heavy, r)
                p, c = calibrated(lookups, kind, *occlusion(mdl, names, medians, v))
                parts.append(Score(p, kind, pc, h, c, v))
            mean = sum(x.probability for x in parts) / len(parts)
            rep = min(parts, key=lambda x: abs(x.probability - mean))
            candidates.append(Score(mean, kind, rep.pcode, h, rep.contributions, rep.values))
        top = max(candidates, key=lambda s: rank(lookups, s))
        shorter = [best[k] for k in best if k < h]
        if shorter and rank(lookups, shorter[-1]) > rank(lookups, top):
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
    v = s.values
    if "rain_prev3" in v:
        recent = f"Rain in the last 3 days: about {v['rain_prev3']:.0f} mm"
        month_rain = f"Rain over the past month: about {v['rain_prev30']:.0f} mm"
        ahead = f"Rain expected over {window}: about {v['rain_next']:.0f} mm"
        upstream = (f"Rain upstream in the river catchment: about {v['up_prev3']:.0f} mm in 3 days, "
                    f"{v['up_next']:.0f} mm expected")
    river_text = None
    if v.get("flow_today_cms") == v.get("flow_today_cms") and "flow_today_cms" in v:
        ratio = (v["flow_today_cms"] + 1) / (v["flow_typical_cms"] + 1)
        state = ("far above normal" if ratio >= 2 else "above normal" if ratio >= 1.25
                 else "below normal" if ratio <= 0.8 else "about normal")
        river_text = (f"Main river: {v['flow_today_cms']:,.0f} m³/s today, {state} for {month} "
                      f"(usually {v['flow_typical_cms']:,.0f}); up to {v['flow_ahead_cms']:,.0f} expected")
    if s.kind == "river" and "rain_prev3" in v:
        groups = {
            recent: ["rain_today", "rain_prev3"],
            ahead: ["rain_next"],
            upstream: ["up_prev3", "up_prev7", "up_next"],
            month_rain: ["rain_prev30", "rain_prev7"],
            f"How often {district_name} floods in {month}": ["district_season_rate"],
            f"How often {district_name} floods across the year": ["district_flood_rate"],
            f"Time of year: {month}": ["day_of_year", "typical_rain_mm"],
            "Size of the rivers that cross the district": ["log_upland", "big_river_km"],
            "Where the district lies and its size": ["lat", "lon", "area_sqkm"],
            f"Looking {window.removeprefix('the ')}": ["horizon_days"],
        }
        if river_text:
            groups[river_text] = ["q_level", "q_anom", "q_rise3", "q_next"]
    elif s.kind == "flash" and "l_rain_prev3" in v:
        groups = {
            recent: ["l_rain_today", "l_rain_prev3", "rain_x_season"],
            ahead: ["l_rain_next"],
            upstream: ["l_up_prev3", "l_up_next"],
            month_rain: ["l_rain_prev30"],
            f"Flood disasters recorded in {district_name} since 2001 (EM-DAT)": ["log_district_rate"],
            f"{month} is {'a peak' if c.get('log_season', 0) > 0 else 'a quiet'} month for flash and city floods":
                ["log_season"],
            f"About {rain:.0f} mm of rain is typical here over {window}": ["log_typical_rain"],
            f"Looking {window.removeprefix('the ')}": ["log_horizon"],
        }
    elif s.kind == "river":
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
    with ThreadPoolExecutor(max_workers=2) as pool:      # rain and river flow side by side
        rain_job = pool.submit(rain_series, bundle, pcodes, when)
        flow_job = pool.submit(flow_series, bundle, pcodes, when)
        rain, flows = rain_job.result(), flow_job.result()
    scores = score_all(bundle, pcodes, when, heavy, rain, flows)
    s = scores[h]
    pct = round(s.probability * 100, 1)
    doy = when.timetuple().tm_yday

    # Rain: the week before, then the window ahead (averaged over merged districts).
    # Recorded or forecast where the model uses rain, else typical for the season.
    past, ahead = range(-6, 1), range(1, h + 1)
    if rain:
        chart = []
        for k in list(past) + list(ahead):
            i = PAST_DAYS + k
            mm = sum(rain[pc].local[i] for pc in pcodes) / len(pcodes)
            srcs = {rain[pc].source[i] for pc in pcodes}
            src = "typical" if "typical" in srcs else ("weather" if "weather" in srcs else "recorded")
            chart.append({"day": date.fromordinal(when.toordinal() + k).isoformat(), "mm": round(mm, 1),
                          "ahead": k > 0, "source": src})
        rainfall_rows = chart
    else:
        def mean(days):
            series = [typical_rain(lookups, pc, doy, days) for pc in pcodes]
            return [sum(col) / len(col) for col in zip(*series)]
        rainfall_rows = [
            {"day": date.fromordinal(when.toordinal() + k).isoformat(), "mm": round(mm, 1), "ahead": k > 0,
             "source": "typical"}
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
        if lookups.get("levels"):
            notes.append("Flash floods are rare on any given day, so a few percent is already well above normal "
                         "for the district; the level takes that into account.")
    else:
        notes.append("River and plains flood risk comes from satellite flood maps, 2015–2025.")
    if RIVER_SPREAD & set(names):
        notes.append("Satellites also count the river's normal summer spread over its bed here, "
                     "so this district reads higher than its disaster record.")
    if rain:
        used = {src for pc in pcodes for src in rain[pc].source}
        if "weather" in used:
            notes.append("Recent and forecast rain from Open-Meteo; earlier rain from CHIRPS satellite records.")
        if "typical" in used:
            notes.append("No rain data for some of these days (too far ahead, or the weather service did not "
                         "answer), so typical rain for the season stands in for them.")
    if flows is not None:
        fused = {src for f in flows.values() if f for src in f.source}
        if not any(flows.values()):
            notes.append("No large river runs through this district in the GloFAS river model, so the forecast "
                         "reads rain alone.")
        elif "typical" in fused:
            notes.append("No river flow data for some of these days, so the river's typical flow for the "
                         "season stands in for them.")
        elif "forecast" in fused:
            notes.append("River flow from GloFAS (Copernicus) via Open-Meteo, including its forecast.")
    if when.month in (11, 12, 1, 2, 3, 4) and pct < 1:
        notes.append("Outside the monsoon, floods are rare almost everywhere.")

    return {
        "level": LEVEL_NAMES[level_index(lookups, s.kind, pct / 100)],  # the level of the number shown
        "probability": pct,
        "kind": s.kind,
        "horizon_probabilities": {k: round(scores[v].probability * 100, 1) for k, v in HORIZON_DAYS.items()},
        "factors": factors(bundle, s, district, when, heavy),
        "rainfall": rainfall_rows,
        "flood_months": months,
        "notes": notes,
        "date": when.isoformat(),
        "districts": names,
    }
