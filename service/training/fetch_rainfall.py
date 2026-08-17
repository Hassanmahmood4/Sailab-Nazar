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
