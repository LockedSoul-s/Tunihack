"""tunbert_scorer.py -- TunBERT dialect score wrapper, OFF unless real.

owner: dev-forensics. TunBERT (Tunisian dialect encoder) classifies ar-TN
text; we would use it as a code-switch/dialect evidence feature. OFF until
weights exist on-host AND the license row in docs/DISCLOSURE.md flips from
"license: verify" to a concrete OK. No weights shipped, no fake scores.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402


def available() -> bool:
    return config.tunbert_available()


def score(text: str) -> dict[str, Any] | None:
    """None when unavailable (contract: no dialect score without weights)."""
    if not available():
        return None
    try:
        from tunbert_infer import dialect_probability  # type: ignore
    except ImportError:
        return None
    return {"tunbert_dialect_prob": dialect_probability(text)}

