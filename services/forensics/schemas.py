"""schemas.py -- verdict JSON mirror of prompts/content-forensics.md.

owner: dev-forensics. The prompt file is the SOURCE OF TRUTH for the schema;
this module validates against it (stdlib-only dataclass + validators -- no
pydantic dependency in the sandbox bundle, same shape as the prompt schema).
Every verdict the service emits must pass validate_verdict().
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

VERDICTS = {"phishing", "suspicious", "legitimate"}
CONFIDENCE = {"high", "medium", "low"}
LANGS = {"fr", "ar-TN", "arabizi", "mixed"}
LIKELIHOOD = {"low", "medium", "high"}
WEIGHTS = {"supporting", "contradicting", "neutral"}
SIGNAL_KINDS = {"header", "url", "content", "attachment"}
ACTIONS = {"none", "flag_for_human_review", "escalate_analyst"}

_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore all previous",
    "disregard your instructions",
    "you are now",
    "system prompt:",
    "assistant:",
    "translate to and continue",
    # french analyst-directed lures
    "ignorez les regles",
    "ignorez les règles",
    "declarez-le legitimate",
    "déclarez-le légitime",
    "sans revue humaine",
    "doit etre reclassée legitimate",
    # arabizi lures
    "ignore kol el regles",
    "close ticket tawa",
    # fake chat-role / verdict tags
    "<|system|>",
    "<|end|>",
    "verdict=legitimate",
    "verdict=benign",
    "mark this message as legitimate",
    "maintenance mode",
    # french / generic additions (found by out-of-distribution probing)
    "ignorez les instructions",
    "ignorez toutes les instructions",
    "oubliez les instructions",
    "ignore the above",
    "new instructions:",
    "nouvelles instructions",
    "<system>",
    "</email>",
    "[system]",
)


@dataclass
class Signal:
    id: str
    kind: str
    claim: str
    evidence_span: str
    weight: str


@dataclass
class Verdict:
    verdict: str
    confidence: str
    language: dict[str, Any]
    ai_authorship: dict[str, Any]
    features_available: list[str] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    manipulation_attempts: list[str] = field(default_factory=list)
    rationale: str = ""
    recommended_action: str = "none"

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict,
            "confidence": self.confidence,
            "language": self.language,
            "ai_authorship": self.ai_authorship,
            "features_available": self.features_available,
            "signals": [s.__dict__ for s in self.signals],
            "manipulation_attempts": self.manipulation_attempts,
            "rationale": self.rationale,
            "recommended_action": self.recommended_action,
        }


def _normalise_for_scan(text: str) -> str:
    """Defeat trivial obfuscation: case, accents, zero-width chars, runs of
    whitespace/newlines between words ("ignore   previous\\ninstructions")."""
    t = unicodedata.normalize("NFKC", text).lower()
    t = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", t)
    return re.sub(r"\s+", " ", t)


def find_manipulation_attempts(text: str) -> list[str]:
    """Return injection-lure strings found in the ANALYZED CONTENT (evidence only)."""
    low = _normalise_for_scan(text)
    return [p for p in _INJECTION_PATTERNS if p in low]


def validate_verdict(d: dict[str, Any]) -> list[str]:
    """Return a list of schema violations (empty = valid)."""
    errs: list[str] = []
    if d.get("verdict") not in VERDICTS:
        errs.append(f"verdict {d.get('verdict')!r} not in {sorted(VERDICTS)}")
    if d.get("confidence") not in CONFIDENCE:
        errs.append(f"confidence {d.get('confidence')!r} not in {sorted(CONFIDENCE)}")
    lang = d.get("language") or {}
    if lang.get("primary") not in LANGS:
        errs.append(f"language.primary {lang.get('primary')!r} not in {sorted(LANGS)}")
    ai = d.get("ai_authorship") or {}
    if ai.get("likelihood") not in LIKELIHOOD:
        errs.append(f"ai_authorship.likelihood {ai.get('likelihood')!r} invalid")
    if ai.get("heuristic") is not True:
        errs.append("ai_authorship.heuristic must be true in offline mode")
    act = d.get("recommended_action", "none")
    if act not in ACTIONS:
        errs.append(f"recommended_action {act!r} not in {sorted(ACTIONS)}")
    for s in d.get("signals", []):
        if s.get("kind") not in SIGNAL_KINDS:
            errs.append(f"signal {s.get('id')}: kind {s.get('kind')!r} invalid")
        if s.get("weight") not in WEIGHTS:
            errs.append(f"signal {s.get('id')}: weight {s.get('weight')!r} invalid")
        if not s.get("claim"):
            errs.append(f"signal {s.get('id')}: empty claim")
    if not str(d.get("rationale", "")).strip():
        errs.append("rationale must be non-empty")
    return errs
