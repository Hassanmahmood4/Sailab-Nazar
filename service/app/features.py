"""The feature contract.

One definition, used by training and by serving. If these two ever drift,
the model is scoring inputs it never saw, so everything routes through
``FEATURES`` and ``build_row``.

Each feature is something a reader could check for themselves — a river
level, a rainfall total, a fact about the ground — because the explanation
layer turns whichever ones moved the answer into plain sentences. There are
no opaque embeddings here on purpose: a factor the user cannot verify is a
factor they cannot trust.
"""

from __future__ import annotations
