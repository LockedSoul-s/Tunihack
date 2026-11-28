"""ai_text.py -- stylistic text features computed without any model.

owner: dev-forensics. These are MEASURABLE surface statistics (not "AI
detection"): template seams, specificity, code-switch coherence. They are
recorded as features_available entries in the verdict so reviewers see what
the heuristic path actually looked at. Deterministic, stdlib-only.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

_URL = re.compile(r"https?://\S+")
_FR_STOP = ("le", "la", "les", "de", "du", "des", "vous", "votre", "nous", "pour")
_GENERIC = ("cher client", "votre compte", "cliquez ici", "urgent", "attention")


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[\w'@.\-]+", text.lower())


def analyze(text: str) -> dict[str, Any]:
    """Surface statistics for one message body (+subject). Never a verdict."""
    tokens = _tokenize(text)
    n = len(tokens)
    counts = Counter(tokens)
    urls = _URL.findall(text)
    # type-token ratio, damped for short texts (a 5-word mail is not "diverse")
    ttr = (len(counts) / n) if n >= 20 else None
    generic_hits = [g for g in _GENERIC if g in text.lower()]
    fr_stop = sum(1 for t in tokens if t in _FR_STOP)
    digits = sum(ch.isdigit() for ch in text)
    return {
        "ai_text_token_count": n,
        "ai_text_type_token_ratio": round(ttr, 4) if ttr is not None else None,
        "ai_text_url_count": len(urls),
        "ai_text_url_token_ratio": round(len(urls) / n, 4) if n else None,
        "ai_text_generic_phrase_hits": generic_hits,
        "ai_text_specificity_score": round(math.log1p(digits + fr_stop), 4),
    }

