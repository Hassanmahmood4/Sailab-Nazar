"""The coverage table, exported from lib/geography.ts.

Regenerate with ``npm run districts:export`` from the repository root. Do
not edit ``data/districts.json`` by hand — the frontend's copy is the
source of truth, and a divergence would let the dashboard offer a district
the model has never been told about.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "districts.json"


@dataclass(frozen=True)
class District:
    province: str
    name: str
    lat: float
    lng: float
    river: str
    exposure: float


@lru_cache(maxsize=1)
def _table() -> tuple[dict[str, District], dict[str, str]]:
    raw = json.loads(DATA.read_text())
    districts = {
        f"{d['province']}|{d['name'].casefold()}": District(**d) for d in raw["districts"]
    }
    provinces = {p["id"]: p["label"] for p in raw["provinces"]}
    return districts, provinces


def find(province: str, name: str) -> District | None:
    districts, _ = _table()
    return districts.get(f"{province}|{name.casefold()}")


def all_districts() -> list[District]:
    districts, _ = _table()
    return list(districts.values())


def province_label(province: str) -> str | None:
    _, provinces = _table()
    return provinces.get(province)


def provinces() -> dict[str, str]:
    _, table = _table()
    return dict(table)
