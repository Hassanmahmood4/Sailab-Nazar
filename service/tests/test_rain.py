"""app/rain.py: where each day's rain comes from, and the inputs built from it."""

from datetime import date, timedelta

import numpy as np
import pytest

from app import rain


def lookups(days: int = 60) -> dict:
    local = np.arange(days, dtype=np.float32)[None, :]          # day k of history = k mm
    return {
        "rain_history": {"start": "2025-01-01", "pcodes": ["PK1"], "local": local, "up": local * 2},
        "typical_rain_mm": {"PK1": [0.5] * 366},
        "typical_up_rain_mm": {"PK1": [1.5] * 366},
        "rain_points": {"PK1": {"local": [{"lat": 30.0, "lon": 70.0, "w": 1.0}], "upstream": None}},
    }


def test_recorded_days_come_from_the_history(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", False)
    s = rain.series(lookups(), "PK1", date(2025, 1, 31), 29, 7, today=date(2026, 6, 1))
    assert s.source == ["recorded"] * 37
    assert s.local[29] == 30.0 and s.up[29] == 60.0       # 31 Jan = history day 30


def test_days_past_the_history_fall_back_to_typical_when_offline(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", False)
    s = rain.series(lookups(), "PK1", date(2025, 2, 28), 29, 7, today=date(2026, 6, 1))
    assert s.source[0] == "recorded" and s.source[-1] == "typical"
    assert s.local[-1] == 0.5 and s.up[-1] == 1.5


def test_weather_service_fills_the_gap(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", True)
    rain._cache.clear()

    def fake(url, params):
        start = date(2026, 5, 1) - timedelta(days=rain.PAST_DAYS - 1)
        n = rain.PAST_DAYS + rain.FORECAST_DAYS - 1
        return {"daily": {"time": [(start + timedelta(days=k)).isoformat() for k in range(n)],
                          "precipitation_sum": [7.0] * n}}

    monkeypatch.setattr(rain, "_get_json", fake)
    s = rain.series(lookups(), "PK1", date(2026, 5, 1), 29, 7, today=date(2026, 5, 1))
    assert set(s.source) == {"weather"}
    assert s.local[29] == 7.0 and s.up[29] == 7.0         # no upstream catchment: the district's own points


def test_weather_requests_are_small_and_shared(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", True)
    rain._cache.clear()
    calls = []

    def fake(url, params):
        calls.append(params)
        start = date(2026, 5, 1) - timedelta(days=rain.PAST_DAYS - 1)
        n = rain.PAST_DAYS + rain.FORECAST_DAYS - 1
        one = {"daily": {"time": [(start + timedelta(days=k)).isoformat() for k in range(n)],
                         "precipitation_sum": [1.0] * n}}
        return [one] * len(params["latitude"].split(","))   # Open-Meteo: one answer per point

    monkeypatch.setattr(rain, "_get_json", fake)
    lk = lookups()
    lk["rain_points"]["PK1"]["local"] = [{"lat": 30.0 + i, "lon": 70.0, "w": w} for i, w in enumerate((.1, .5, .4))]
    for when in (date(2026, 5, 1), date(2026, 4, 30)):       # two forecasts, same day: one request
        rain.series(lk, "PK1", when, 29, 7, today=date(2026, 5, 1))
    assert len(calls) == 1
    assert calls[0]["latitude"] == "31.0,32.0"                 # the two heaviest points only
    assert calls[0]["past_days"] + calls[0]["forecast_days"] <= 40


def test_weather_failure_is_not_an_error(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", True)
    rain._cache.clear()

    def boom(url, params):
        raise TimeoutError("no answer")

    monkeypatch.setattr(rain, "_get_json", boom)
    s = rain.series(lookups(), "PK1", date(2026, 5, 1), 29, 7, today=date(2026, 5, 1))
    assert set(s.source) == {"typical"}


@pytest.mark.parametrize("heavy, today", [(False, 30.0), (True, 30.0)])
def test_inputs_sum_the_right_days(monkeypatch, heavy, today) -> None:
    monkeypatch.setattr(rain, "LIVE", False)
    s = rain.series(lookups(), "PK1", date(2025, 1, 31), 29, 7, today=date(2026, 6, 1))
    x = rain.inputs(s, date(2025, 1, 31), 3, heavy)
    assert x["rain_today"] == today
    assert x["rain_prev3"] == 28 + 29 + 30
    assert x["rain_prev30"] == sum(range(1, 31))
    assert x["rain_next"] == 31 + 32 + 33
    assert x["up_next"] == 2 * (31 + 32 + 33)


def test_heavy_box_means_at_least_25_mm(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", False)
    s = rain.series(lookups(), "PK1", date(2025, 1, 5), 29, 7, today=date(2026, 6, 1))
    assert rain.inputs(s, date(2025, 1, 5), 1, True)["rain_today"] == 25.0
