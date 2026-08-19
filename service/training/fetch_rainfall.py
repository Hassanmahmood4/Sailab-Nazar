"""Pull daily rainfall for every covered district from NASA POWER.

    python -m training.fetch_rainfall

NASA POWER serves satellite-and-model daily meteorology for any point on
earth, free and unauthenticated, back to 1981. That is the same source
behind the published Pakistan rainfall datasets, but going to the API
directly buys two things those cannot:

- **All 76 districts**, at the headquarters coordinates already in
  ``lib/geography.ts``, instead of the dozen-odd stations a packaged
  dataset happens to include.
- **A rebuild path.** Anyone with this repository can regenerate the
  rainfall record from scratch; nothing depends on a file being handed
  around.

Responses are cached one file per district under ``data/rainfall_cache``
(gitignored — 76 files, a few megabytes) so a rebuild costs nothing.
PRECTOTCORR is bias-corrected total precipitation in mm/day.
"""

from __future__ import annotations

import json
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "rainfall_cache"
DISTRICTS = json.loads((ROOT / "app" / "data" / "districts.json").read_text())["districts"]

# Python installed from python.org ships no system trust store, so build
# the context from certifi rather than leaning on the platform default.
try:
    import certifi

    SSL_CONTEXT: ssl.SSLContext | None = ssl.create_default_context(cafile=certifi.where())
except ImportError:  # pragma: no cover - certifi ships with the deps
    SSL_CONTEXT = None

START, END = "19810101", "20251231"
ENDPOINT = "https://power.larc.nasa.gov/api/temporal/daily/point"
MISSING = -999.0


def fetch(district: dict, attempts: int = 4) -> tuple[str, int]:
    target = CACHE / f"{district['province']}-{district['name'].replace(' ', '_')}.json"
    if target.exists():
        return district["name"], json.loads(target.read_text())["days"].__len__()

    query = urllib.parse.urlencode({
        "parameters": "PRECTOTCORR",
        "community": "AG",
        "longitude": district["lng"],
        "latitude": district["lat"],
        "start": START,
        "end": END,
        "format": "JSON",
    })

    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(
                f"{ENDPOINT}?{query}", timeout=180, context=SSL_CONTEXT
            ) as response:
                payload = json.load(response)
            break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt == attempts - 1:
                raise SystemExit(f"{district['name']}: {exc}")
            time.sleep(3 * (attempt + 1))

    series = payload["properties"]["parameter"]["PRECTOTCORR"]
    days = {day: mm for day, mm in series.items() if mm != MISSING}

    CACHE.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({
        "district": district["name"],
        "province": district["province"],
        "lat": district["lat"],
        "lng": district["lng"],
        "source": "NASA POWER PRECTOTCORR, daily, mm",
        "days": days,
    }))
    return district["name"], len(days)


def main() -> None:
    print(f"fetching {len(DISTRICTS)} districts, {START[:4]}–{END[:4]}, from NASA POWER")
    done = 0
    # Four at a time: enough to finish in minutes, gentle on a free API.
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, days in pool.map(fetch, DISTRICTS):
            done += 1
            print(f"  [{done:>2}/{len(DISTRICTS)}] {name:<22} {days:>6} days", flush=True)
    print(f"cached in {CACHE.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
