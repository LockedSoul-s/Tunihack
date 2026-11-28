"""config.py -- forensics service configuration + capability gates.

owner: dev-forensics. Every scorer is OFF unless its model artifacts are
physically present on this host (paths below). `*_available()` is the single
place that decides whether a scorer may run; absence must surface as an
honest `unavailable` in the verdict, never as a fabricated score.
"""
from __future__ import annotations

import os
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parent
MODELS_DIR = Path(os.environ.get("FOOLPROOF_MODELS_DIR", SERVICE_ROOT / "models"))

# Feature flags (env-overridable, default OFF per the honesty charter).
ENABLE_BINOCULARS = os.environ.get("FOOLPROOF_ENABLE_BINOCULARS", "0") == "1"
ENABLE_TUNBERT = os.environ.get("FOOLPROOF_ENABLE_TUNBERT", "0") == "1"

# RAM floor for the local-LLM path: Binoculars needs two instruction-tuned
# LLMs loaded at once; refusing to load on a small host is the honest
# behavior (a swapped-out scorer silently degrades to nonsense scores).
MIN_RAM_GB = float(os.environ.get("FOOLPROOF_MIN_RAM_GB", "16"))

BINOCULARS_FILES = ("observer/", "performer/", "binoculars_config.json")
TUNBERT_FILES = ("tunbert_model.safetensors", "tunbert_tokenizer/")


def _ram_gb() -> float | None:
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    return float(line.split()[1]) / (1024 * 1024)
    except OSError:
        return None
    return None


def _files_present(base: Path, names: tuple[str, ...]) -> bool:
    return base.is_dir() and all((base / n).exists() for n in names)


def binoculars_available() -> bool:
    """True only when enabled AND weights present AND host has the RAM."""
    if not ENABLE_BINOCULARS:
        return False
    if not _files_present(MODELS_DIR / "binoculars", BINOCULARS_FILES):
        return False
    ram = _ram_gb()
    return ram is None or ram >= MIN_RAM_GB


def tunbert_available() -> bool:
    if not ENABLE_TUNBERT:
        return False
    return _files_present(MODELS_DIR / "tunbert", TUNBERT_FILES)


def capability_report() -> dict[str, object]:
    """What this host can honestly run right now (surfaced in verdicts)."""
    return {
        "heuristic": True,
        "binoculars": binoculars_available(),
        "tunbert": tunbert_available(),
        "ram_gb": _ram_gb(),
    }

