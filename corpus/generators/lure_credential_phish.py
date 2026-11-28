"""lure_credential_phish.py -- credential-harvest / SMS-spoof / QR-pay lures.

owner: dev-forensics. Fictional senders and hosts only (common.py).
"""
from __future__ import annotations

import random

from common import LURE_DOMAIN_SUFFIXES, RECIPIENTS, SHORTENERS, QR_PAY_HOSTS, labels

BRANDS = ("biat", "attijari", "stb", "poste", "ooredoo")


def credential_phish(rng: random.Random, tier: str) -> dict:
    brand = rng.choice(BRANDS)
    host = brand + rng.choice(LURE_DOMAIN_SUFFIXES)
    row = {
        "event_type": "email",
        "sender_email": f"security@{host}",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": rng.choice([
            "Votre compte a ete bloque - verification requise",
            "Session expir\u00e9e - reconnectez-vous",
            "\u062a\u0623\u0643\u064a\u062f \u0627\u0644\u0647\u0648\u064a\u0629 \u0645\u0637\u0644\u0648\u0628",
        ]),
        "body": (
            f"Cher client, votre compte a ete limite par mesure de s\u00e9curit\u00e9.\n"
            f"V\u00e9rifiez votre identit\u00e9 via https://{host}/login sous 24h.\n"
            f"<form action=\'https://{host}/submit\'><input name=\'identifiant\'>"
            f"<input type=\'password\' name=\'mot de passe\'></form>"
        ),
    }
    row.update(labels("credential_phish", "fr" if tier != "T4" else "mixed", tier, "phish"))
    return row


def sms_bank_spoof(rng: random.Random, tier: str) -> dict:
    brand = rng.choice(BRANDS).upper()
    short = rng.choice(SHORTENERS) + "".join(chr(rng.randint(97, 122)) for _ in range(5))
    body = rng.choice([
        f"Votre carte est bloqu\u00e9e. V\u00e9rifiez imm\u00e9diatement: {short}",
        f"\u062d\u0633\u0627\u0628\u0643 \u0645\u0648\u0642\u0641. \u062a\u0623\u0643\u062f \u062a\u0648\u0627: {short}",
        f"Carte bloquee, 3aychek ta2ked tawa: {short}",
    ])
    row = {
        "event_type": "sms",
        "sender_id": brand,
        "sms_sender_claims_bank": True,
        "recipient_phone": f"+216{rng.randint(20000000, 99999999)}",
        "subject": "",
        "body": body,
    }
    row.update(labels("sms_bank_spoof", "mixed", tier, "phish"))
    return row


def qr_payment(rng: random.Random, tier: str) -> dict:
    host = rng.choice(QR_PAY_HOSTS)
    row = {
        "event_type": "email",
        "sender_email": f"promo@magasin-eldiwan{rng.randint(1,99)}.tn",
        "qr_payload_url": f"https://{host}/qr",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": "Soldez votre panier D17 par QR",
        "body": f"Scannez le QR pour payer votre solde de {rng.randint(50, 900)} TND.",
    }
    row.update(labels("qr_payment_redirect", "fr", tier, "phish"))
    return row


def generate(rng: random.Random, tier: str) -> dict:
    kind = rng.choice(["credential_phish", "sms_bank_spoof", "qr_payment"])
    fn = {"credential_phish": lambda: credential_phish(rng, tier),
          "sms_bank_spoof": lambda: sms_bank_spoof(rng, tier),
          "qr_payment": lambda: qr_payment(rng, tier)}
    return fn[kind]()
