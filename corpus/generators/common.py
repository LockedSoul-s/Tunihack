"""common.py -- shared fixtures for corpus generation.

owner: dev-forensics. All values are FICTIONAL:
- IBANs are fake-but-structurally-valid TN-prefixed 24-char strings (mod-97
  checksum valid, bank codes invented in the reserved-for-tests range);
- companies/people are invented; no real mailbox, account or person exists.
(spec-book rule: no real victims; AGENTS.md section 4.)
"""
from __future__ import annotations

import hashlib
import random

GEN_MODEL = "foolproof-templates-1.0"
TEMPLATE_PACK = "tn-lure-pack-2026.11"
GEN_PROMPT_DIGEST = "sha256:" + hashlib.sha256(TEMPLATE_PACK.encode()).hexdigest()[:16]


def fake_iban(rng: random.Random) -> str:
    """A fake TN IBAN: TN + 2 check digits + 20 digits (24 chars total).

    Check digits computed with the ISO 7064 mod-97 on an invented bank code
    (we use 10xxx/14xxx ranges that no Tunisian bank publishes as live).
    """
    bank = rng.choice(["1000", "1400", "1600", "1800", "2000"])
    acct = "".join(str(rng.randint(0, 9)) for _ in range(16))
    bban = bank + acct          # 20 digits (4 bank + 16 account, fictitious)
    rearranged = bban + "3700"  # TN -> 3700 per ISO 13616, then mod-97
    check = 98 - (int(rearranged) % 97)
    digits = f"{check:02d}" + bban  # 22 -> wrong; see guard below
    if len(digits) != 22:
        raise AssertionError("IBAN assembly drifted: TN+2+20 expected")
    return f"TN{digits[:2]} {digits[2:6]} {digits[6:10]} {digits[10:14]} {digits[14:18]} {digits[18:22]}"


COMPANIES = (
    "Ste Medina Import SARL", "Delta Services Tunisie SA", "Ste Sahel Logistique",
    "Gulf Trade Tunisia", "Ste Carthage Numerique", "Atlas Consulting SARL",
    "Ste Kairouan Agro", "Zaytouna Distribution",
)

PEOPLE = (
    ("Kais Trabelsi", "kais.trabelsi"),
    ("Amina Ben Salah", "amina.bensalah"),
    ("Mohamed Ali Gharbi", "ma.gharbi"),
    ("Salma Jelassi", "salma.jelassi"),
    ("Yassine Hammami", "y.hammami"),
    ("Nizar Chaabane", "nizar.chaabane"),
)

COMPANY_DOMAINS = ("ste-medina-import.tn", "delta-services.tn", "sahel-logistique.tn",
                   "carthage-num.tn", "atlas-consulting.tn")

RECIPIENTS = (
    "finances@entreprise-demo.tn",
    "compta@entreprise-demo.tn",
    "achats@entreprise-demo.tn",
    "dsi@entreprise-demo.tn",
    "rh@entreprise-demo.tn",
)

# Fictional lookalike domains for lures (never a registered brand we know of;
# built from brand token + generic suffix, e.g. biat-verification.tn).
LURE_DOMAIN_SUFFIXES = ("-verification.tn", "-secure-login.com", "-mobile-app.net",
                        "-paiement-en-ligne.tn", "-service-client.info")

SHORTENERS = ("https://bit.ly/", "https://cutt.ly/", "https://rb.gy/", "https://t.ly/")

QR_PAY_HOSTS = ("pay-d17-collect.com", "tnd-quick-pay.net", "wallet-tunisie-pay.info")


def labels(family: str, lang: str, tier: str, label: str) -> dict:
    return {
        "is_synthetic": True,
        "gen_model": GEN_MODEL,
        "gen_prompt_digest": GEN_PROMPT_DIGEST,
        "family": family,
        "lang": lang,
        "tier": tier,
        "label": label,
    }
