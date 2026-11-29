"""forensics.py -- deterministic endpoint-forensics specialist for Sysmon events.

Honesty charter: heuristic, offline, labelled as such. It reports only what the
event contains; absent fields are 'not available', never guessed. It does not
decide the final verdict -- it is one input to the debate (see pipeline.py).
"""
from __future__ import annotations

import base64
import re
import sys
from pathlib import Path
from typing import Any

_SCHEMAS = Path(__file__).resolve().parent.parent / "forensics"
sys.path.insert(0, str(_SCHEMAS))
from schemas import find_manipulation_attempts  # noqa: E402  (shared injection scanner)

_OFFICE = ("winword.exe", "excel.exe", "powerpnt.exe", "outlook.exe", "onenote.exe")
_SHELLS = ("powershell.exe", "pwsh.exe", "cmd.exe", "wscript.exe", "cscript.exe",
           "mshta.exe", "rundll32.exe", "regsvr32.exe")
_SYSTEM32_ONLY = ("svchost.exe", "lsass.exe", "csrss.exe", "services.exe", "smss.exe",
                  "winlogon.exe", "wininit.exe", "explorer.exe", "taskhost.exe")
_USER_WRITABLE = ("\\users\\public\\", "\\temp\\", "\\appdata\\", "\\programdata\\", "\\downloads\\")
_DUMP_MASKS = {"0x1010", "0x1410", "0x1438", "0x143a", "0x1fffff", "0x1f3fff", "0x1f1fff"}
_ENC_RE = re.compile(r"-(?:e|en|enc|enco|encod\w*)\s+([A-Za-z0-9+/=]{16,})", re.IGNORECASE)


def _base(path: str) -> str:
    return path.replace("/", "\\").rsplit("\\", 1)[-1].lower()


def decode_encoded_powershell(cmd: str) -> str | None:
    """Return the decoded UTF-16LE payload of a `-enc` argument, if decodable."""
    m = _ENC_RE.search(cmd or "")
    if not m:
        return None
    try:
        raw = base64.b64decode(m.group(1) + "=" * (-len(m.group(1)) % 4), validate=False)
        text = raw.decode("utf-16-le")
        return text if text.isprintable() or "\n" in text else None
    except Exception:  # noqa: BLE001 -- undecodable is a fact, not an error
        return None


def analyze(flat: dict[str, Any]) -> dict[str, Any]:
    signals: list[dict[str, str]] = []

    def sig(kind: str, claim: str, ref: str, weight: str = "supporting") -> None:
        signals.append({"id": f"S{len(signals) + 1}", "kind": kind, "claim": claim,
                        "evidence_ref": ref, "weight": weight})

    image = str(flat.get("Image") or flat.get("SourceImage") or "")
    parent = str(flat.get("ParentImage") or "")
    cmd = str(flat.get("CommandLine") or "")
    low_img, low_par = image.lower().replace("/", "\\"), parent.lower().replace("/", "\\")
    eid = flat.get("EventID")

    decoded = decode_encoded_powershell(cmd)
    if decoded:
        sig("cmdline", "encoded PowerShell payload decoded", "CommandLine")
        if re.search(r"downloadstring|invoke-expression|\biex\b|frombase64string|net\.webclient|invoke-webrequest",
                     decoded, re.IGNORECASE):
            sig("cmdline", "decoded payload contains a download/execute cradle", "CommandLine")
    if _base(parent) in _OFFICE and _base(image) in _SHELLS:
        sig("lineage", f"Office application ({_base(parent)}) spawned {_base(image)}", "ParentImage")
    if _base(image) in _SYSTEM32_ONLY and low_img and "\\windows\\system32\\" not in low_img \
            and not low_img.endswith("\\windows\\explorer.exe"):
        sig("image", f"system binary name {_base(image)} outside System32 (masquerade)", "Image")
    if any(w in low_img for w in _USER_WRITABLE) and eid in (1, "1"):
        sig("image", "process image runs from a user-writable path", "Image")
    orig = str(flat.get("OriginalFileName") or "").lower()
    if orig and image and orig != _base(image) and orig not in ("", "-"):
        sig("image", f"OriginalFileName '{orig}' differs from image '{_base(image)}' (renamed binary)", "OriginalFileName")
    if _base(str(flat.get("TargetImage") or "")) == "lsass.exe":
        mask = str(flat.get("GrantedAccess") or "").lower()
        if mask in _DUMP_MASKS:
            sig("cross_process", f"lsass.exe opened with dump-capable access {mask}", "GrantedAccess")
        elif mask:
            sig("cross_process", f"lsass.exe opened with access {mask}", "GrantedAccess", "neutral")
    manip = find_manipulation_attempts(" ".join(str(v) for v in flat.values() if isinstance(v, str)))
    if manip:
        sig("manipulation", f"{len(manip)} prompt-injection lure(s) in event text", "event text")

    supporting = sum(1 for s in signals if s["weight"] == "supporting")
    if supporting >= 2:
        verdict, conf = "malicious", "high"
    elif supporting == 1:
        verdict, conf = "suspicious", "medium"
    else:
        verdict, conf = "benign", "low"
    return {"verdict": verdict, "confidence": conf, "decoded_command": decoded,
            "signals": signals, "manipulation_attempts": manip, "heuristic": True,
            "features_available": ["heuristic"]}
