"""binoculars_scorer.py -- Binoculars (ICML 2024) wrapper, OFF unless real.

owner: dev-forensics. Honesty charter: this module NEVER returns a number
when the model is not physically loaded -- an unavailable scorer says so.
The score itself is a perplexity-ratio between two local instruction-tuned
LLMs; weights are NOT shipped (license check pending, docs/DISCLOSURE.md).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402


def available() -> bool:
    return config.binoculars_available()


def score(text: str) -> dict[str, Any] | None:
    """{'binoculars_score': float} when loaded; None when unavailable.

    None is CONTRACT: the verdict carries binoculars_score: null and lists
    the scorer as unavailable rather than guess. ImportError counts as
    unavailable too -- torch/transformers absent is a fact, not a fallback.
    """
    if not available():
        return None
    try:
        from binoculars_infer import compute_binoculars_score  # type: ignore
    except ImportError:
        return None
    return {"binoculars_score": compute_binoculars_score(text)}

