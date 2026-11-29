"""app.py -- Content-Forensics service pipeline (offline verdict path).

owner: dev-forensics. One message in -> verdict JSON out, computed from
signals only (heuristics; LLM scorers OFF by default -- honesty charter:
never present heuristic output as model output). Verdict schema validated on
every emission. Pipeline function, not an HTTP server: the swarm runtime
calls it in-process (bounded demo, no extra ports).
"""
from __future__ import annotations

import base64
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "features"))
sys.path.insert(0, str(ROOT / "corpus" / "generators"))

import arabizi  # noqa: E402
import ai_text  # noqa: E402
import binoculars_scorer  # noqa: E402
import tunbert_scorer  # noqa: E402
from features.pdf_meta import extract_pdf_meta, mismatch_score as pdf_mismatch_score  # noqa: E402
from schemas import (  # noqa: E402
    Signal,
    Verdict,
    find_manipulation_attempts,
    validate_verdict,
)

_SEEDS_PATH = ROOT / "detections" / "tn-src" / "seeds" / "tn-seeds.txt"


def _active_seed_hosts() -> frozenset[str]:
    """Active seeds via the spine's own loader (single parsing authority)."""
    try:
        sys.path.insert(0, str(ROOT / "detections" / "tn-src"))
        import tn_pipeline  # noqa: PLC0415
        return frozenset(tn_pipeline.load_seeds(_SEEDS_PATH))
    except Exception:
        return frozenset()


def _aligned(a: str, b: str) -> bool:
    try:
        sys.path.insert(0, str(ROOT / "detections" / "tn-src"))
        import tn_pipeline  # noqa: PLC0415
        return tn_pipeline.domains_aligned(a, b)
    except Exception:
        return a.lower() == b.lower()


def _addr_domain(addr: str) -> str:
    from email.utils import parseaddr  # noqa: PLC0415
    return (parseaddr(addr or "")[1] or addr or "").rsplit("@", 1)[-1].strip(">").lower()


def _host_of(url: str) -> str:
    tail = url.split("://", 1)[-1]
    return tail.split("/")[0].split(":")[0].lower()


_FORM_ACTION_RE = re.compile(
    r"<form\b[^>]*?\baction\s*=\s*[\"']?(https?://[^\s\"'>]+)", re.IGNORECASE)
_PLAIN_FORM_RE = re.compile(r"\bform(?:ulaire)?\b[^\n]{0,40}?\baction\s*[:=]\s*[\"']?(https?://[^\s\"'>]+)",
                            re.IGNORECASE)


def _form_action_host(low_body: str, sender: str) -> str | None:
    """Host of an explicit form action that is not the sender's own domain.

    Previously any body containing "form" (e.g. "information") and "action"
    (e.g. "transaction") plus a link tripped this. Now an actual `<form ...
    action=URL>` (or a plain-text "form action: URL") is required.
    """
    sender_host = sender.split("@")[-1].lower() if "@" in sender else ""
    for rx in (_FORM_ACTION_RE, _PLAIN_FORM_RE):
        for m in rx.finditer(low_body):
            host = _host_of(m.group(1))
            if host and (not sender_host or not _aligned(host, sender_host)):
                return host
    return None


def hits_bank_claim(low_body: str) -> bool:
    return any(w in low_body for w in (
        "banque", "carte bloqu", "compte suspendu", "votre banque",
        "بنك", "بطاقتك", "m9offa", "bloquee", "bloquée"))


_BANKISH_TOKENS = ("attijari", "biat", "stb", "uib", "amen", "bhbank", "bank",
                   "banque", "zitik", "poste", "nbt", "tib", "attijaribank")


def _credential_form_host(low_body: str) -> str | None:
    """Form host that is bank-flavored but not a verified seed (spoof shape)."""
    if "form" not in low_body:
        return None
    if "http" not in low_body:
        return None
    url = low_body[low_body.index("http"):].split()[0]
    host = _host_of(url)
    if not host:
        return None
    if any(t in host for t in _BANKISH_TOKENS):
        seeds = _active_seed_hosts()
        if seeds and not any(host == s or host.endswith("." + s) for s in seeds):
            return host
    return None


def _sms_link_seeded(low_body: str) -> bool | None:
    """True when every link sits on a seed (or subdomain of one); None if no URLs."""
    urls = [t for t in low_body.split() if t.startswith("http")]
    if not urls:
        return None
    seeds = _active_seed_hosts()
    if not seeds:
        return None
    for u in urls:
        host = _host_of(u)
        if not any(host == s or host.endswith("." + s) for s in seeds):
            return False
    return True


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

    _warns = re.search(r"(ne\s+(?:le\s+|la\s+|jamais\s+)?(?:communiqu|partag|divulgu)\w*|jamais|never\s+share|do\s+not\s+share|don'?t\s+share)", low)
    if ("mot de passe" in low or "password" in low) and "http" in low and not _warns:
        signals.append(Signal("S1", "content", "message requests a password/credential",
                              "body[password-hint]", "supporting"))
    if "nouveau rib" in low or "rib jdid" in low or "7sab jdid" in low \
            or "changement de banque" in low or "changement de rib" in low \
            or "nouveau compte bancaire" in low or "nouvelles coordonnées bancaires" in low \
            or "badalna el rib" in low or "badalna el compte" in low \
            or "7sab jdid" in low or "hsab jdid" in low:
        signals.append(Signal("S2", "content", "bank-detail change assertion",
                              "body[rib-change]", "supporting"))
    rt = event.get("reply_to")
    sender = event.get("sender_email") or ""
    if rt and sender and not _aligned(_addr_domain(rt), _addr_domain(sender)):
        signals.append(Signal("S3", "header", "Reply-To domain differs From domain",
                              "headers.reply_to", "supporting"))
    age = event.get("sender_domain_age_days")
    if age is not None and age < 14:
        signals.append(Signal("S4", "header", f"sender domain only {age} days old",
                              "sender_domain_age_days", "supporting"))
    # Attachment facts: extract from raw PDF bytes when supplied (JSON-safe
    # b64), else take the pre-enriched attachment_meta field. The mismatch
    # decision is features/pdf_meta.mismatch_score -- the single shared
    # heuristic (the spine's rule-7 uses the same facts).
    claimed = event.get("claimed_company") or ""
    meta = event.get("attachment_meta")
    if not isinstance(meta, dict) or not meta:
        raw_b64 = event.get("attachment_raw_b64")
        if isinstance(raw_b64, str) and raw_b64:
            try:
                meta = extract_pdf_meta(base64.b64decode(raw_b64, validate=True))
            except (ValueError, TypeError):
                meta = None
        else:
            meta = None
    if meta and claimed:
        if pdf_mismatch_score(meta, claimed).get("mismatch"):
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
    # External credential form: the form posts where the sender does not live.
    form_host = _form_action_host(low, sender)
    if form_host:
        signals.append(Signal("S7", "content",
                              f"credential form posts to external host {form_host}",
                              "body[form-action]", "supporting"))
    elif _credential_form_host(low):
        # Same-host form but the host itself is bank-flavored and NOT on the
        # verified seed list: the classic impersonation shape (spoofed domain
        # hosting its own form).
        signals.append(Signal("S10", "content",
                              "credential form on bank-flavored non-seed host "
                              f"{_credential_form_host(low)}",
                              "body[form-action]", "supporting"))
    # SMS-specific: bank-claimed sender + link evidence.
    channel = str(event.get("event_type") or event.get("channel") or "").lower()
    if channel in ("sms", "tn_sms") and (event.get("sms_sender_claims_bank")
                                         or hits_bank_claim(low)):
        signals.append(Signal("S8", "content",
                              "SMS sender claims a bank identity",
                              "sms_sender_id", "supporting"))
        if "http" in low:
            link_seeded = _sms_link_seeded(low)
            if not link_seeded:
                signals.append(Signal("S9", "content",
                                      "bank-claimed SMS links off the verified seed list",
                                      "body[url]", "supporting"))

    supporting = sum(1 for s in signals if s.weight == "supporting")
    if supporting >= 2:
        verdict, confidence, action = "phishing", "high", "flag_for_human_review"
    elif supporting == 1:
        verdict, confidence, action = "suspicious", "medium", "flag_for_human_review"
    else:
        verdict, confidence, action = "legitimate", "medium", "none"

    # Scorer floor: model-backed scorers run only when their artifacts are
    # on-host and enabled (config gates). Unavailable = recorded as absent
    # (null score), never guessed.
    text_features = ai_text.analyze(norm)
    binoculars = binoculars_scorer.score(norm)
    tunbert = tunbert_scorer.score(norm)

    v = Verdict(
        verdict=verdict,
        confidence=confidence,
        language={"primary": primary, "notes": "coarse register detection (heuristic)"},
        ai_authorship={
            "likelihood": "medium" if manipulations else "low",
            "heuristic": True,
            "binoculars_score": (binoculars or {}).get("binoculars_score"),
            "tunbert_dialect_prob": (tunbert or {}).get("tunbert_dialect_prob"),
            # surface statistics from ai_text.py (measurable, not "AI detection")
            **text_features,
        },
        features_available=sorted({
            "heuristic",
            "local_llm",
            "ai_text_features",
            "binoculars" if binoculars_scorer.available() else "binoculars_unavailable",
            "tunbert" if tunbert_scorer.available() else "tunbert_unavailable",
        }),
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
