"""Tests never call the weather service: days past the recorded rain use typical rain.

A test that needs the weather path turns it back on and fakes the answer (see test_rain.py).
"""

import pytest

from app import rain


@pytest.fixture(autouse=True)
def no_live_rain(monkeypatch):
    monkeypatch.setattr(rain, "LIVE", False)
    rain._cache.clear()
