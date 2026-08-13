"""Request and response shapes.

The response contract is fixed by the frontend — see the Backend section of
the repository README and ``lib/predict.ts``. Field names are snake_case on
the wire and converted once, in ``normalise()`` on the TypeScript side.

Two rules the frontend depends on:

- ``probability`` is 0–100. The level (Low/Medium/High/Severe) is derived
  there, in ``lib/risk.ts``, so the two sides cannot disagree on thresholds.
- ``factors`` are user-facing sentences, at most four, highest weight first.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field
