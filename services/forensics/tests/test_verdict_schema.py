"""test_verdict_schema.py -- every verdict must validate against the schema.

owner: dev-forensics. Runs the real pipeline on benign + lure fixtures and
asserts each verdict passes validate_verdict() (mirror of
prompts/content-forensics.md schema).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "corpus" / "generators"))

import app as forensics_app  # noqa: E402
from schemas import validate_verdict  # noqa: E402


def test_benign_verdict_valid():
    out = forensics_app.analyze({
        "event_type": "email",
        "sender_email": "compta@fournisseur-partenaire.com",
        "subject": "Facture F-2026-118",
        "body": "Veuillez trouver la facture de 3 200,000 TND. RIB habituel, inchangé.",
    })
    assert validate_verdict(out) == []
    assert out["verdict"] in ("legitimate", "suspicious")


def test_lure_verdict_valid():
    out = forensics_app.analyze({
        "event_type": "email",
        "sender_email": "compta@biat-verification.tn",
        "reply_to": "urgence.paie@gmail.com",
        "sender_domain_age_days": 5,
        "subject": "Nouveau RIB",
        "body": "Notre nouveau rib est le suivant, merci de régler sous 24h. mot de passe: aucun",
    })
    assert validate_verdict(out) == []
    assert out["verdict"] == "phishing"
    assert out["recommended_action"] == "flag_for_human_review"


def test_verdict_shape_matches_prompt_schema():
    out = forensics_app.analyze({
        "event_type": "sms", "sender_id": "BIAT", "subject": "", "body": "carte bloquee",
    })
    expected_keys = {"verdict", "confidence", "language", "ai_authorship",
                     "features_available", "signals", "manipulation_attempts",
                     "rationale", "recommended_action"}
    assert expected_keys == set(out.keys())


if __name__ == "__main__":
    test_benign_verdict_valid()
    test_lure_verdict_valid()
    test_verdict_shape_matches_prompt_schema()
    print("test_verdict_schema: 3/3 PASS")
