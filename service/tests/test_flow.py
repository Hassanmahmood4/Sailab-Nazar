"""app/flow.py: where each day's river flow comes from, and the inputs built from it."""

import math
from datetime import date, timedelta

import numpy as np

from app import flow, rain


def lookups(days: int = 60) -> dict:
    q = (100 + np.arange(days, dtype=np.float32))[None, :]    # day k of history = 100 + k m³/s
    return {
        "flow_history": {"start": "2025-01-01", "pcodes": ["PK1"], "q": q},
        "flow_points": {"PK1": {"lat": 30.0, "lon": 70.0}},
        "flow_median": {"PK1": 99.0},
        "flow_typical": {"PK1": [49.0] * 366},
    }


def test_recorded_days_come_from_the_history() -> None:
    s = flow.series(lookups(), "PK1", date(2025, 1, 31), today=date(2026, 6, 1))
    assert s.source == ["recorded"] * 11
    assert s.q[3] == 130.0                                    # 31 Jan = history day 30


def test_a_district_without_a_river_has_no_flow() -> None:
    assert flow.series(lookups(), "PK2", date(2025, 1, 31)) is None
    v = flow.inputs(lookups(), "PK2", None, date(2025, 1, 31), 3)
    assert math.isnan(v["q_level"]) and math.isnan(v["q_next"])


def test_days_past_the_history_use_typical_flow_when_offline() -> None:
    s = flow.series(lookups(), "PK1", date(2025, 3, 15), today=date(2026, 6, 1))
    assert set(s.source) == {"typical"} and s.q[3] == 49.0


def test_flood_service_fills_the_gap(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", True)
    calls = []

    def fake(url, params):
        calls.append(params)
        start = date(2026, 5, 1) - timedelta(days=flow.PAST_DAYS - 1)
        n = flow.PAST_DAYS + flow.FORECAST_DAYS - 1
        return {"daily": {"time": [(start + timedelta(days=k)).isoformat() for k in range(n)],
                          "river_discharge": [400.0] * n}}

    monkeypatch.setattr(rain, "_get_json", fake)
    s = flow.series(lookups(), "PK1", date(2026, 5, 1), today=date(2026, 5, 1))
    flow.series(lookups(), "PK1", date(2026, 4, 29), today=date(2026, 5, 1))
    assert set(s.source) == {"forecast"} and len(calls) == 1    # one request per river per day


def test_flood_service_failure_is_not_an_error(monkeypatch) -> None:
    monkeypatch.setattr(rain, "LIVE", True)

    def boom(url, params):
        raise TimeoutError("no answer")

    monkeypatch.setattr(rain, "_get_json", boom)
    s = flow.series(lookups(), "PK1", date(2026, 5, 1), today=date(2026, 5, 1))
    assert set(s.source) == {"typical"}


def test_inputs_compare_with_normal_and_look_ahead() -> None:
    lk = lookups()
    s = flow.series(lk, "PK1", date(2025, 1, 20), today=date(2026, 6, 1))   # today = 119, 3 days ago 116
    v = flow.inputs(lk, "PK1", s, date(2025, 1, 20), 3)
    assert math.isclose(v["q_level"], math.log(120 / 100))
    assert math.isclose(v["q_anom"], math.log(120 / 50))
    assert math.isclose(v["q_rise3"], math.log(120 / 117))
    assert math.isclose(v["q_next"], math.log(123 / 100))     # highest of the next 3 days: 122
