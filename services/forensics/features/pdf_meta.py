"""features/pdf_meta.py -- invoice attachment metadata extractor.

owner: dev-forensics. Feeds attachment_meta into the spine's rule-7
evaluation (PDF producer/author/created vs claimed company). Pure-stdlib
parsing of the PDF trailer for /Producer, /Author, /CreationDate -- enough
for the demo corpus, honest about its limits (no object-stream expansion).
"""
from __future__ import annotations

import re
from typing import Any

_PATTERNS = {
    "producer": re.compile(rb"/Producer\s*\((.*?)\)"),
    "author": re.compile(rb"/Author\s*\((.*?)\)"),
    "created": re.compile(rb"/CreationDate\s*\((.*?)\)"),
}


def extract_pdf_meta(raw: bytes) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    for key, pat in _PATTERNS.items():
        m = pat.search(raw)
        if m:
            meta[key] = m.group(1).decode("latin-1", errors="replace")
    if "created" in meta:
        # PDF date format D:YYYYMMDDHHmmSS -> ISO date prefix
        d = meta["created"]
        digits = re.sub(r"[^0-9]", "", d)
        if len(digits) >= 8:
            meta["created"] = f"{digits[0:4]}-{digits[4:6]}-{digits[6:8]}"
    return meta


def mismatch_score(meta: dict[str, Any], claimed_company: str) -> dict[str, Any]:
    """Heuristic: does the PDF author field contradict the claimed sender?"""
    author = str(meta.get("author", "")).lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", claimed_company.lower()) if len(t) > 2]
    if author and tokens and not any(t in author for t in tokens):
        personal = len(author.split()) <= 3 and "@" not in author
        return {"mismatch": True, "personal_author": personal}
    return {"mismatch": False, "personal_author": False}
