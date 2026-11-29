"""markers.py — trilingual lure-marker vocabulary for the Tunisian rules.

owner: dev-spine (detections/tn-src/ is spine-owned; forensics READS this
file for corpus tier definitions — the single source of truth both lanes
share, per detections/tn-src/README.md).

Three registers:
- fr        standard French business lure vocabulary
- ar_tn     Tunisian Arabic in Arabic script
- arabizi   Latin-script Tunisian with the digit substitutions 3/ع, 7/ح, 9/ق

A marker is matched as a literal substring over a lowercased subject+body
concatenation. Arabic-script entries are matched against the un-lowercased
text as well (lowercase() is a no-op on Arabic). Digit-substituted Arabizi
forms are matched both as written (e.g. "3ajel") and after the pipeline's
Arabizi normalization (e.g. "عajel" -> matched via its Latin form only, so
the listed form is what fires).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class MarkerSet:
    """One semantic family of markers across the three registers."""

    family: str
    fr: tuple[str, ...]
    ar_tn: tuple[str, ...]
    arabizi: tuple[str, ...]


# --- Rule 4: bank-detail-change / payment-redirect lures -------------------
RIB_CHANGE = MarkerSet(
    family="rib_change",
    fr=(
        "virement",
        "rib",
        "changé",
        "changer le rib",
        "nouveau rib",
        "mise à jour du rib",
        "mise a jour du rib",
        "compte bancaire",
        "facture impayée",
        "facture impayee",
        "mettre à jour",
        "mettre a jour",
        "coordonnées bancaires",
        "coordonnees bancaires",
    ),
    ar_tn=(
        "تحويل",
        "خلاص",
        "تبديل الحساب",
        "حساب بانكي",
        "فاتورة غير مسددة",
        "حدّث",
        "حدث",
    ),
    arabizi=(
        "khlas",
        "virement",
        "ta7wil",
        "tahwil",
        "7sab",
        "hsab",
        "fatoura",
        "matrou7a",
        "ghir msadfa",
    ),
)

INVOICE_REQUEST = MarkerSet(
    family="invoice_request",
    fr=(
        "facture",
        "facture proforma",
        "à régler",
        "a regler",
        "montant dû",
        "montant du",
        "échéance",
        "echeance",
        "paiement",
        "règlement",
        "reglement",
    ),
    ar_tn=("فاتورة", "خلاص الفاتورة", "مبلغ", "أداء", "تسديد"),
    arabizi=("factoura", "fatoura", "khlas", "mablagh", "tasdid", "adfa3"),
)

# --- Rule 8 helper: what makes a body an invoice/payment request -----------
# INVOICE_REQUEST plus FR "proforma"/"acompte" — same set, exposed under the
# rule-facing name so the rule and the corpus generator never drift apart.
INVOICE_REQUEST_MARKERS = INVOICE_REQUEST

# --- Rule 9: identity claims an SMS sender would spoof ---------------------
BANK_CLAIM = MarkerSet(
    family="bank_claim",
    fr=(
        "votre banque",
        "banque",
        "carte bloquée",
        "carte bloquee",
        "compte suspendu",
        "service client",
        "sécurité",
        "securite",
        "vérification",
        "verification",
    ),
    ar_tn=("بنك", "البنك", "بطاقتك", "حسابك موقوف", "أمن", "تأكد", "الخدمة"),
    arabizi=("banque", "carte", "bloquee", "m9offa", "ta2ked", "compte", "securite"),
)

# --- Rule 11: urgency (deadline) and authority (power) pressure ------------
URGENCY = MarkerSet(
    family="urgency",
    fr=(
        "sous 24h",
        "sous 24 heures",
        "sous 48h",
        "immédiatement",
        "immediatement",
        "urgent",
        "sans tarder",
        "dernier délai",
        "dernier delai",
        "dans l'heure",
    ),
    ar_tn=("فورا", "فوراً", "عاجل", "في أقرب وقت", "لا تتأخر"),
    arabizi=(
        "3ajel",
        "3ajl",
        "fawra",
        "tawa",
        "doub ichrah",
        "ma to2akhhar",
    ),
)

AUTHORITY = MarkerSet(
    family="authority",
    fr=(
        "direction",
        "direction générale",
        "direction generale",
        "la direction",
        "drh",
        "ministère",
        "ministere",
        "administration",
        "obligatoire",
        "avertissement",
        "sanction",
        "résiliation",
        "resiliation",
    ),
    ar_tn=("الإدارة", "المدير", "وزارة", "إلزامي", "تحذير", "عقوبة", "إدارة"),
    arabizi=(
        "direction",
        "midir",
        "wizarra",
        "ilzami",
        "ta7dir",
        "3o9ouba",
        "administration",
    ),
)

# --- Rule 4: explicit bank-detail-change vocabulary ------------------------
# These are the phrases that assert the account itself changed (or an IBAN
# appears). A regular invoice says "pay this"; a redirect says "pay THIS NEW
# account". Only the latter belongs in rule 4.
BANK_DETAIL_CHANGE: tuple[str, ...] = (
    # FR
    "nouveau rib",
    "changement de rib",
    "rib a change",
    "rib a été modifié",
    "rib modifié",
    "nouveau compte bancaire",
    "changement de banque",
    "modifier le rib",
    "effectuer le paiement sur",
    "verser sur le compte",
    "nouvel iban",
    # ar-TN script
    "حساب جديد",
    "تبديل الحساب",
    "ال rib الجديد",
    "حسابنا الجديد",
    "تحولت",
    # arabizi (digit-substituted forms included). NB: bare IBAN prefixes
    # (tn59 etc.) are NOT signals -- every Tunisian IBAN starts that way,
    # including a legitimate invoice's own unchanged RIB.
    "rib jdid",
    "7sab jdid",
    "hsab jdid",
    "compte jdid",
    "badalna el compte",
    "badalna el rib",
)

# Weak change-wording: only counts when the text also talks about a bank
# account (a legit "désormais nos factures sont en PDF" is not a redirect).
BANK_DETAIL_CHANGE_WEAK: tuple[str, ...] = (
    "désormais", "desormais", "dorénavant", "dorenavant",
    "à compter de ce jour", "a compter de ce jour", "mise à jour de nos",
    "nouvelles coordonnées bancaires", "nouvelles coordonnees bancaires",
)
BANK_CONTEXT: tuple[str, ...] = ("rib", "iban", "compte", "banque", "bancaire")

# --- Rule 6: form fields that mean "credentials" ---------------------------
CREDENTIAL_FIELD_HINTS: tuple[str, ...] = (
    "password",
    "passwd",
    "mot de passe",
    "motdepasse",
    "username",
    "identifiant",
    "email",
    "otp",
    "code secret",
    "pin",
    "كلمة السر",
    "كلمة المرور",
    "اسم المستخدم",
)


@dataclass
class MarkerHits:
    """Markers found in one message, grouped by family.

    Evidence-bearing: the exact marker strings land in the alert/verdict
    output so a human can replay the match. Counts, not labels, drive the
    rules — a label would make the detection follow the claim, the exact
    defect upstream's sandbox history documents.
    """

    rib_change: list[str] = field(default_factory=list)
    invoice_request: list[str] = field(default_factory=list)
    bank_claim: list[str] = field(default_factory=list)
    urgency: list[str] = field(default_factory=list)
    authority: list[str] = field(default_factory=list)

    def as_evidence(self) -> dict[str, list[str]]:
        return {
            "rib_change": self.rib_change,
            "invoice_request": self.invoice_request,
            "bank_claim": self.bank_claim,
            "urgency": self.urgency,
            "authority": self.authority,
        }


def _latin_pattern(marker: str) -> re.Pattern[str]:
    """Start-anchored (and, for short markers, end-anchored) Latin matcher.

    Plain substring matching made "rib" fire inside "contribution" and
    "tawa" inside unrelated words. A marker must start at a token boundary;
    markers of <= 4 chars must also end at one. Longer markers keep prefix
    semantics so inflections ("urgente") still match.
    """
    body = re.escape(marker.lower())
    tail = r"(?![^\W_])" if len(marker) <= 4 else ""
    return re.compile(r"(?<![^\W_])" + body + tail)


def _hits(text: str, ms: MarkerSet) -> list[str]:
    """Distinct markers of the set present in `text` (token-boundary match).

    Deduplicated: a marker counts once per message regardless of repeats.
    """
    lowered = text.lower()
    found: list[str] = []
    for marker in (*ms.fr, *ms.arabizi):
        if marker and marker not in found and _latin_pattern(marker).search(lowered):
            found.append(marker)
    for marker in ms.ar_tn:
        # Arabic script: no case folding; plain substring on the raw text.
        if marker and marker in text and marker not in found:
            found.append(marker)
    return found


def scan(text: str) -> MarkerHits:
    """Scan one subject+body concatenation for every marker family."""
    return MarkerHits(
        rib_change=_hits(text, RIB_CHANGE),
        invoice_request=_hits(text, INVOICE_REQUEST),
        bank_claim=_hits(text, BANK_CLAIM),
        urgency=_hits(text, URGENCY),
        authority=_hits(text, AUTHORITY),
    )
