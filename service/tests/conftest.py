"""Tests never call the weather or flood service: days past the records use typical rain and flow.

A test that needs the weather path turns it back on and fakes the answer (see test_rain.py).
"""

import pytest

from app import flow, rain


@pytest.fixture(autouse=True)
def no_live_rain(monkeypatch):
    monkeypatch.setattr(rain, "LIVE", False)
    rain._cache.clear()
    flow._cache.clear()
