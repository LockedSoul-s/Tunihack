"""arabizi.py -- digit-substitution map and helpers.

owner: dev-forensics. Arabizi = Tunisian Arabic typed in Latin letters where
3=ain, 7=ha, 9=qaf (and 2=hamza, 5=kh sometimes). The generators emit both
plain and digit-substituted forms; the spine's marker lists carry the same
forms so text and vocabulary cannot drift.
"""
from __future__ import annotations

# Latin letter <-> Arabizi digit
DIGIT_MAP: dict[str, str] = {"3": "\u0639", "7": "\u062d", "9": "\u0642", "2": "\u0621", "5": "\u062e"}
LETTER_MAP: dict[str, str] = {v: k for k, v in DIGIT_MAP.items()}


def to_arabizi(text: str) -> str:
    """Replace the Latin digraph forms with digit forms (kh->5, gh->... none)."""
    out = text.replace("kh", "5").replace("Kh", "5")
    return out


def denormalize(text: str) -> str:
    """Convert Latin-letter arabizi to digit-substituted arabizi."""
    out = text
    for letter, digit in LETTER_MAP.items():
        out = out.replace(letter, digit)
    return out


def normalize_digits(text: str) -> str:
    """Digit-substituted arabizi back to Latin letters (for analysis)."""
    out = text
    for digit, letter in DIGIT_MAP.items():
        out = out.replace(digit, letter)
    return out
