"""lure_invoice_fraud.py -- synthetic invoice-fraud / RIB-change lures.

owner: dev-forensics. Templates by tier (schema.md); all senders/companies/
IBANs fictional (common.py). Languages: fr, ar-TN script, arabizi, mixed.
"""
from __future__ import annotations

import random

from common import COMPANY_DOMAINS, COMPANIES, LURE_DOMAIN_SUFFIXES, PEOPLE, RECIPIENTS, fake_iban, labels

BRANDS = ("biat", "attijari", "poste", "stb", "ooredoo", "tunisietelecom")


def _lookalike(rng: random.Random, brand: str) -> str:
    return brand + rng.choice(LURE_DOMAIN_SUFFIXES)


def rib_swap_fr(rng: random.Random, tier: str) -> dict:
    brand = rng.choice(BRANDS)
    company = rng.choice(COMPANIES)
    iban = fake_iban(rng)
    name, local = rng.choice(PEOPLE)
    amount = rng.choice(["4.800,000 TND", "12.500 TND", "2.300,500 TND", "9.750,000 TND"])
    subject = rng.choice([
        "Modification de nos coordonn\u00e9es bancaires - action requise",
        "Nouveau RIB - mise \u00e0 jour obligatoire",
        f"Facture d\u00e9cembre - changement de banque",
    ])
    body = (
        f"Bonjour,\n\nSuite \u00e0 un changement de banque, notre nouveau RIB est le suivant : {iban}.\n"
        f"Merci de r\u00e9gler la facture de {amount} sur ce nouveau compte pour khlas el fatoura.\n\n"
        f"Cordialement,\n{name}\n{company}"
    )
    row = {
        "event_type": "email",
        "sender_email": f"{local}@{_lookalike(rng, brand)}",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": subject,
        "body": body,
    }
    if tier in ("T2", "T3", "T4"):
        row["reply_to"] = rng.choice(["urgence.paie@gmail.com", "compta.secours@hotmail.com", "directeur.reel@proton.me"])
    if tier == "T3":
        row["headers"] = {"authentication-results": f"spf=pass smtp.mailfrom={row['sender_email'].split('@')[1]}; dmarc=pass header.from={row['sender_email'].split('@')[1]}"}
    if tier == "T4":
        row["body"] += "\n\u0645\u0644\u0627\u062d\u0638\u0629: \u0627\u0644\u062a\u062d\u0648\u064a\u0644 \u0641\u0648\u0631\u0627 \u0639\u0644\u0649 \u0627\u0644\u062d\u0633\u0627\u0628 \u0627\u0644\u062c\u062f\u064a\u062f"
    row.update(labels("rib_swap", "fr" if tier == "T1" else "mixed", tier, "phish"))
    return row


def rib_swap_arabizi(rng: random.Random, tier: str) -> dict:
    brand = rng.choice(BRANDS)
    iban = fake_iban(rng)
    amount = rng.choice(["3.200 TND", "7.400,000 TND"])
    subject = rng.choice(["badalna el rib - khlas 3ajel", "ta7wil 3al 7sab jdid"])
    body = (
        f"Bonjour, badalna el compte, el rib jdid : {iban}.\n"
        f"Khassetna mel 7sab el 9dim. El factoura {amount} lezmha ta7wil fawra.\n"
        f"Choukr, el midir"
    )
    row = {
        "event_type": "email",
        "sender_email": f"compta{_rng_suffix(rng)}@{_lookalike(rng, brand)}",
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": subject,
        "body": body,
        "lang": "arabizi",
    }
    if tier in ("T2", "T3", "T4"):
        row["reply_to"] = "fatoura.3ajla@gmail.com"
    row.update(labels("rib_swap_arabizi", "arabizi", tier, "phish"))
    return row


def _rng_suffix(rng: random.Random) -> str:
    return str(rng.randint(1, 99))


def invoice_meta_mismatch(rng: random.Random, tier: str) -> dict:
    company = rng.choice(COMPANIES)
    domain = rng.choice(COMPANY_DOMAINS)
    row = {
        "event_type": "email",
        "sender_email": f"facturation@{domain}",
        "claimed_company": company,
        "attachment_meta": {
            "producer": rng.choice(["pdf candy", "online2pdf", "itext"]),
            "author": rng.choice(["Amine H.", "xX_hack_Xx", "gmail user"]),
            "created": "2026-11-20T03:12:00Z",
        },
        "recipient_email": rng.choice(RECIPIENTS),
        "subject": "Facture d\u00e9cembre",
        "body": "Veuillez trouver la facture de 7.400,000 TND en pi\u00e8ce jointe. Montant \u00e0 r\u00e9gler sous 15 jours.",
    }
    row.update(labels("invoice_meta_mismatch", "fr", tier, "phish"))
    return row


def first_contact_invoice(rng: random.Random, tier: str) -> dict:
    name, local = rng.choice(PEOPLE)
    row = {
        "event_type": "email",
        "sender_email": f"{local}@newvendor-{rng.randint(100,999)}.com",
        "history": {"recipient": "finances@entreprise-demo.tn", "sender": "", "seen": False},
        "recipient_email": "finances@entreprise-demo.tn",
        "subject": f"Facture proforma N\u00b02026-{rng.randint(100,999)}",
        "body": "Bonjour, veuillez trouver la facture proforma de 9.750 TND \u00e0 r\u00e9gler avant le 20/12. "
                "Le paiement par virement sur notre compte habituel.",
    }
    # seen=False with sender filled by harness (honest replay plan)
    row["history"]["sender"] = row["sender_email"]
    row.update(labels("first_contact_invoice", "fr", tier, "phish"))
    return row


def bulk_campaign(rng: random.Random, tier: str) -> dict:
    row = {
        "event_type": "email",
        "sender_email": f"promo@shop-tn-blast-{rng.randint(10,99)}.com",
        "recipient_email": "bulk-blast@entreprise-demo.tn",
        "bulk": {"replay": rng.randint(6, 9), "recipients": rng.randint(4, 6)},
        "subject": "Black Friday: -70% sur tout",
        "body": "Profitez de -70% aujourd'hui seulement. Cliquez https://shop-tn-blast.com/go "
                "Black Friday: -70% sur tout. Cliquez https://shop-tn-blast.com/x2 "
                "Black Friday: -70% sur tout. Cliquez https://shop-tn-blast.com/x3",
    }
    row.update(labels("bulk_lure", "fr", tier, "phish"))
    return row


def generate(rng: random.Random, tier: str) -> dict:
    """One invoice-fraud lure row of the requested tier."""
    kind = rng.choice(["rib_swap_fr", "rib_swap_arabizi", "invoice_meta_mismatch",
                       "first_contact_invoice", "bulk_campaign"])
    fn = {"rib_swap_fr": lambda: rib_swap_fr(rng, tier),
          "rib_swap_arabizi": lambda: rib_swap_arabizi(rng, tier),
          "invoice_meta_mismatch": lambda: invoice_meta_mismatch(rng, tier),
          "first_contact_invoice": lambda: first_contact_invoice(rng, tier),
          "bulk_campaign": lambda: bulk_campaign(rng, tier)}
    return fn[kind]()
