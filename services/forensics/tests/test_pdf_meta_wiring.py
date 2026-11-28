"""test_pdf_meta_wiring.py -- rule-7/S5 uses the shared pdf_meta extractor.

owner: dev-forensics. Failing-first tests for the session-4 wiring: the
content-forensics service must (a) extract attachment metadata itself when
the event carries raw PDF bytes (b64, JSON-safe) instead of silently
requiring a pre-enriched field, and (b) delegate the mismatch decision to
features/pdf_meta.mismatch_score so forensics and the spine share one
heuristic instead of two divergent copies.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from features.pdf_meta import extract_pdf_meta, mismatch_score  # noqa: E402
from app import analyze  # noqa: E402


def _pdf(author: str, producer: str) -> str:
    raw = f"%PDF-1.4\n/Author ({author})\n/Producer ({producer})\n%%EOF"
    return base64.b64encode(raw.encode("latin-1")).decode("ascii")


def _s5(verdict: dict) -> list[dict]:
    return [s for s in verdict.get("signals", []) if s.get("id") == "S5"]


def test_extract_pdf_meta_roundtrip():
    meta = extract_pdf_meta(b"%PDF-1.4\n/Author (John Doe)\n/Producer (Skia/PDF)\n/CreationDate (D:20261128101500)")
    assert meta["author"] == "John Doe"
    assert meta["producer"] == "Skia/PDF"
    assert meta["created"] == "2026-11-28"
    assert extract_pdf_meta(b"%PDF-1.4\n%%EOF") == {}


def test_analyze_extracts_meta_from_raw_pdf_bytes():
    # no attachment_meta supplied: the service must extract from bytes itself
    ev = {"subject": "Facture", "body": "voir la facture jointe",
          "attachment_raw_b64": _pdf("John Doe", "Microsoft: Print To PDF"),
          "claimed_company": "Ste Amine SARL"}
    verdict = analyze(ev)
    assert _s5(verdict), "S5 must fire when raw PDF bytes contradict the claimed company"


def test_analyze_matching_author_is_quiet():
    ev = {"subject": "Facture", "body": "voir la facture jointe",
          "attachment_raw_b64": _pdf("finance Ste Amine SARL", "Microsoft: Print To PDF"),
          "claimed_company": "Ste Amine SARL"}
    verdict = analyze(ev)
    assert not _s5(verdict), "S5 must stay quiet when the author matches the claim"


def test_mismatch_decision_delegates_to_pdf_meta():
    # contract pin: a claim whose tokens are all <=2 chars yields no
    # comparison tokens -> mismatch_score says False -> S5 stays quiet.
    # (the pre-wiring inline copy used raw whitespace split and fired here)
    assert mismatch_score({"author": "john doe"}, "Xi") == {"mismatch": False, "personal_author": False}
    ev = {"subject": "Facture", "body": "x",
          "attachment_meta": {"author": "john doe", "producer": ""},
          "claimed_company": "Xi"}
    assert not _s5(analyze(ev)), "S5 must follow mismatch_score, not a private copy"


def test_pre_enriched_meta_still_works():
    ev = {"subject": "Facture", "body": "x",
          "attachment_meta": {"author": "john doe", "producer": "Microsoft: Print To PDF"},
          "claimed_company": "Ste Amine SARL"}
    assert _s5(analyze(ev)), "existing enriched-field path must not regress"


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"[PASS] {name}")
            except AssertionError as e:
                print(f"[FAIL] {name}: {e}")
                fails += 1
    sys.exit(1 if fails else 0)
