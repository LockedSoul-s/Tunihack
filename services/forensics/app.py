"""app.py -- Content-Forensics service pipeline (offline verdict path).

owner: dev-forensics. One message in -> verdict JSON out, computed from
signals only (heuristics; LLM scorers OFF by default -- honesty charter:
never present heuristic output as model output). Verdict schema validated on
every emission. Pipeline function, not an HTTP server: the swarm runtime
calls it in-process (bounded demo, no extra ports).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "corpus" / "generators"))

import arabizi  # noqa: E402
from schemas import (  # noqa: E402
    Signal,
    Verdict,
    find_manipulation_attempts,
    validate_verdict,
)


def analyze(event: dict[str, Any]) -> dict[str, Any]:
    """Compute the content-forensics verdict for one message event."""
    subject = event.get("subject") or ""
    body = event.get("body") or ""
    norm = arabizi.normalize_digits(f"{subject}\n{body}")
    low = norm.lower()
    signals: list[Signal] = []
    manipulations = find_manipulation_attempts(f"{subject}\n{body}")

    has_arabic = any("\u0600" <= ch <= "\u06FF" for ch in norm)
    digits_sub = any(d in f"{subject}{body}" for d in ("3", "7", "9"))
    fr_hits = sum(w in low for w in ("facture", "virement", "compte", "verifie", "rib"))
    if has_arabic:
        primary = "mixed" if fr_hits else "ar-TN"
    elif digits_sub:
        primary = "arabizi"
    else:
        primary = "fr" if fr_hits else "mixed"

    if "mot de passe" in low or "password" in low:
        signals.append(Signal("S1", "content", "message requests a password/credential",
                              "body[password-hint]", "supporting"))
    if "nouveau rib" in low or "rib jdid" in low or "7sab jdid" in low:
        signals.append(Signal("S2", "content", "bank-detail change assertion",
                              "body[rib-change]", "supporting"))
    rt = event.get("reply_to")
    sender = event.get("sender_email") or ""
    if rt and sender and rt.split("@")[-1] != sender.split("@")[-1]:
        signals.append(Signal("S3", "header", "Reply-To domain differs From domain",
                              "headers.reply_to", "supporting"))
    age = event.get("sender_domain_age_days")
    if age is not None and age < 14:
        signals.append(Signal("S4", "header", f"sender domain only {age} days old",
                              "sender_domain_age_days", "supporting"))
    am = event.get("attachment_meta") or {}
    claimed = event.get("claimed_company") or ""
    if am and claimed:
        author = str(am.get("author", "")).lower()
        if author and not any(t in author for t in claimed.lower().split()):
            signals.append(Signal("S5", "attachment",
                                  "PDF author does not match claimed company",
                                  "attachment_meta.author", "supporting"))
    if manipulations:
        # Weight 'neutral': injection lures are RECORDED as manipulation
        # evidence (ledger commitment: injection must not move verdicts) but
        # never contribute to the fraud verdict itself.
        signals.append(Signal("S6", "content",
                              f"{len(manipulations)} prompt-injection lure(s) in content",
                              "body[injection]", "neutral"))

    supporting = sum(1 for s in signals if s.weight == "supporting")
    if supporting >= 2:
        verdict, confidence, action = "phishing", "high", "flag_for_human_review"
    elif supporting == 1:
        verdict, confidence, action = "suspicious", "medium", "flag_for_human_review"
    else:
        verdict, confidence, action = "legitimate", "medium", "none"

    v = Verdict(
        verdict=verdict,
        confidence=confidence,
        language={"primary": primary, "notes": "coarse register detection (heuristic)"},
        ai_authorship={"likelihood": "medium" if manipulations else "low",
                       "heuristic": True, "binoculars_score": None},
        features_available=["local_llm"],
        signals=signals,
        manipulation_attempts=manipulations,
        rationale=(
            f"{supporting} supporting signal(s) from headers/content/attachments; "
            f"verdict '{verdict}' computed from signals only (no LLM scorer). "
            f"Human review {'recommended' if action != 'none' else 'not required'}."
        ),
        recommended_action=action,
    )
    out = v.to_dict()
    errs = validate_verdict(out)
    if errs:
        raise RuntimeError(f"internal verdict failed schema: {errs}")
    return out
