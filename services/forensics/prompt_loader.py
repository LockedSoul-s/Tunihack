"""prompt_loader.py -- loads prompts/*.md VERBATIM at service start.

owner: dev-forensics. Contract (AGENTS.md repo layout): runtime prompt files
are loaded verbatim, never paraphrased, never summarized. If a prompt file is
missing or empty the service refuses to start -- a forensic agent without its
prompt must not invent its own instructions.
"""
from __future__ import annotations

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"

REQUIRED = ("content-forensics.md",)


def load_prompt(name: str) -> str:
    p = PROMPTS_DIR / name
    if not p.exists():
        raise RuntimeError(f"FATAL: prompt file missing: {p}")
    text = p.read_text(encoding="utf-8")
    if not text.strip():
        raise RuntimeError(f"FATAL: prompt file empty: {p}")
    return text


def load_required() -> dict[str, str]:
    out = {n: load_prompt(n) for n in REQUIRED}
    return out
