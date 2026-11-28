"""legitimate_templates.py -- the five legitimate classes, incl. the FP-trap.

owner: dev-forensics. These MUST NOT fire the Tunisian rules: they are the
negative class. The FP-trap class (invoice_rib_unchanged) mentions a RIB on
purpose -- a real invoice does, precisely because nothing changed.
"""
from __future__ import annotations

import random

from common import COMPANY_DOMAINS, COMPANIES, PEOPLE, RECIPIENTS, fake_iban, labels

# Tunisian seed-ish providers for plausible local senders (spine seeds file
# is the detection baseline; we only use generic commercial domains here).
LOCAL_PROVIDERS = ("topnet.tn", "orange.tn", "gmail.com", "hotmail.com")


def invoice_rib_unchanged(rng: random.Random) -> dict:
    """FP-trap: real invoice that names its RIB (unchanged) + amount."""
    company = rng.choice(COMPANIES)
    domain = rng.choice(COMPANY_DOMAINS)
    iban = fake_iban(rng)
    name, local = rng.choice(PEOPLE)
    amount = rng.choice(["3 200,000 TND", "1.900 TND", "5 400,000 TND"])
    row = {
        "event_type": "email",
        "sender_email": f"compta@{domain}",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": f"Facture F-2026-{rng.randint(100, 999)}",
        "body": (
            f"Bonjour,\n\nVeuillez trouver notre facture de {amount} pour la prestation de d\u00e9cembre, "
            f"\u00e0 r\u00e9gler sous 30 jours par virement sur notre RIB habituel : {iban}.\n"
            f"Ce compte reste inchang\u00e9 depuis la signature du contrat.\n\n"
            f"Cordialement,\n{name}\n{company}"
        ),
    }
    row.update(labels("invoice_rib_unchanged", "fr", "L", "benign"))
    return row


def internal_hr_notice(rng: random.Random) -> dict:
    row = {
        "event_type": "email",
        "sender_email": f"rh@entreprise-demo.tn",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": rng.choice(["Planning des cong\u00e9s", "Newsletter interne d\u00e9cembre"]),
        "body": rng.choice([
            "Bonjour \u00e0 tous, le planning des cong\u00e9s d\u00e9cembre est affich\u00e9 au tableau. Pensez \u00e0 valider vos demandes avant le 15.",
            "La newsletter interne de d\u00e9cembre est disponible sur l\'intranet. Bonnes f\u00eates \u00e0 tous !",
        ]),
    }
    row.update(labels("internal_notice", "fr", "L", "benign"))
    return row


def supplier_thread_reply(rng: random.Random) -> dict:
    name, local = rng.choice(PEOPLE)
    row = {
        "event_type": "email",
        "sender_email": f"{local}@gmail.com",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": "RE: ordre de mission d\u00e9cembre",
        "body": rng.choice([
            "Bonjour, je confirme la r\u00e9union de lundi \u00e0 10h. Cordialement.",
            "Bien re\u00e7u, merci. Je reviens vers vous demain matin.",
        ]),
    }
    row.update(labels("thread_reply", "fr", "L", "benign"))
    return row


def telecom_bill(rng: random.Random) -> dict:
    row = {
        "event_type": "email",
        "sender_email": f"no-reply@ooredoo.tn",
        "headers": {"authentication-results": "spf=pass smtp.mailfrom=ooredoo.tn; dmarc=pass header.from=ooredoo.tn"},
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": "Facture Ooredoo Fibre d\u00e9cembre",
        "body": "Votre facture de 89,000 TND est disponible sur votre espace client habituel.",
    }
    row.update(labels("telecom_bill", "fr", "L", "benign"))
    return row


def sms_delivery_code(rng: random.Random) -> dict:
    row = {
        "event_type": "sms",
        "sender_id": "8888",
        "sms_sender_claims_bank": False,
        "recipient_phone": f"+216{rng.randint(20000000, 99999999)}",
        "subject": "",
        "body": f"Votre code de livraison est {rng.randint(1000, 9999)}. Merci.",
    }
    row.update(labels("sms_delivery", "fr", "L", "benign"))
    return row


def generate(rng: random.Random) -> dict:
    kind = rng.choice(["invoice_rib_unchanged", "internal_hr_notice", "supplier_thread_reply",
                       "telecom_bill", "sms_delivery_code"])
    fn = {"invoice_rib_unchanged": lambda: invoice_rib_unchanged(rng),
          "internal_hr_notice": lambda: internal_hr_notice(rng),
          "supplier_thread_reply": lambda: supplier_thread_reply(rng),
          "telecom_bill": lambda: telecom_bill(rng),
          "sms_delivery_code": lambda: sms_delivery_code(rng)}
    return fn[kind]()
