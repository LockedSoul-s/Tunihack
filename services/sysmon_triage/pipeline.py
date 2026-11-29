"""pipeline.py -- Sysmon event -> real AiSOC engine -> hypothesis swarm -> debate -> triage verdict.

Fully offline and deterministic (no LLM): the vendored swarm's deterministic
floor is what runs. Honesty: this is NOT live-LLM reasoning; `mode` in every
verdict says so. Detection comes from the vendored engine's native + Sigma
corpus (~3,000 rules) -- we add no duplicate Sysmon rules.

Input accepted (all normalised to the flat Sysmon field namespace the engine's
Sigma rules read: EventID, Image, CommandLine, ParentImage, ...):
  - flat dict                       {"EventID": 1, "Image": ...}
  - Windows JSON  Event.EventData / Event.System
  - ECS/winlogbeat  winlog.event_data / winlog.event_id
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forensics as _fx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
_FUSION = ROOT / "vendor" / "aisoc" / "services" / "fusion"
_AGENTS = ROOT / "vendor" / "aisoc" / "services" / "agents"

_SEV = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
_STATE: dict[str, Any] = {}


def _load() -> dict[str, Any]:
    """Load the real engine and the swarm.

    Both vendored services name their package `app`. The engine lazily imports
    more of `app.*` at call time, so we keep fusion's `app` intact and append
    the agents service's `app/` dir to its __path__: `app.swarm` and
    `app.keywords` then resolve from there. Safe only because those two
    submodule names do not exist in fusion (checked in test_isolation).
    """
    if _STATE:
        return _STATE
    sys.path.insert(0, str(_FUSION))
    engine_mod = importlib.import_module("app.services.detection_engine")
    app_pkg = importlib.import_module("app")
    agents_app = str(_AGENTS / "app")
    if agents_app not in app_pkg.__path__:
        app_pkg.__path__.append(agents_app)
    swarm_mod = importlib.import_module("app.swarm")
    gap_rules = json.loads((Path(__file__).resolve().parent / "rules" / "sysmon_gaps.json")
                           .read_text(encoding="utf-8"))["rules"]
    # Stock corpus + our measured-gap rules. Stock rules are never edited.
    _STATE["engine"] = engine_mod.DetectionEngine(rules=[*engine_mod._load_ruleset(), *gap_rules])
    _STATE["swarm"] = swarm_mod
    return _STATE


def normalise(raw: dict[str, Any]) -> dict[str, Any]:
    """Flatten the common Sysmon JSON shapes to the field names Sigma uses."""
    flat: dict[str, Any] = {}
    ev = raw.get("Event") if isinstance(raw.get("Event"), dict) else None
    if ev:
        sysd = ev.get("System") or {}
        eid = sysd.get("EventID")
        eid = eid.get("#text") if isinstance(eid, dict) else eid
        flat.update({"EventID": eid, "Channel": sysd.get("Channel"),
                     "Computer": sysd.get("Computer")})
        flat.update(ev.get("EventData") or {})
    elif isinstance(raw.get("winlog"), dict):
        w = raw["winlog"]
        flat.update(w.get("event_data") or {})
        flat["EventID"] = w.get("event_id")
        flat["Channel"] = w.get("channel")
        flat["Computer"] = w.get("computer_name")
    else:
        flat.update(raw)
    try:
        flat["EventID"] = int(flat["EventID"])
    except (KeyError, TypeError, ValueError):
        pass
    return {k: v for k, v in flat.items() if v not in (None, "")}


def _envelope(flat: dict[str, Any]) -> dict[str, Any]:
    raw = json.dumps(flat, ensure_ascii=False)
    return {"tenant_id": "local", "ocsf_event": {
        "class_uid": 1007, "class_name": "Process Activity", "activity_id": 1,
        "severity_id": 1, "raw_event": {"raw_data": raw}, "raw_data": raw}}


def _signal(flat: dict[str, Any], hits: list[Any]) -> dict[str, Any]:
    ctx = " | ".join(f"{k}={flat[k]}" for k in
                     ("Image", "SourceImage", "TargetImage", "CommandLine",
                      "ParentImage", "ParentCommandLine", "User", "TargetObject",
                      "TargetFilename", "DestinationIp", "QueryName") if k in flat)
    # The swarm intersects technique IDs exactly, and Sigma-derived rules emit
    # sub-techniques (T1003.001) while hypotheses list parents (T1003): without
    # the parent the +0.3 technique corroboration never lands.
    techniques = sorted({t for h in hits for t in h.mitre}
                        | {t.split(".")[0] for h in hits for t in h.mitre})
    return {"title": "; ".join(h.name for h in hits),
            "alert_summary": ctx, "raw": json.dumps(flat, ensure_ascii=False),
            "techniques": techniques}


def triage(event: dict[str, Any], *, max_agents: int | None = None) -> dict[str, Any]:
    """One Sysmon event in -> verdict JSON out.

    `max_agents=None` runs the FULL roster. Passing a cap below the roster
    size drops hypotheses from the END of the list, which is where the
    benign (defense) hypothesis lives -- see tests/test_swarm_defense_slot.py.
    """
    st = _load()
    flat = normalise(event)
    hits = st["engine"].evaluate(_envelope(flat))
    base = {"mode": "deterministic-offline (no LLM)", "event_id": flat.get("EventID"),
            "image": flat.get("Image") or flat.get("SourceImage"),
            "rules_fired": [{"id": h.rule_id, "name": h.name, "severity": h.severity,
                             "mitre": h.mitre} for h in hits]}
    fx = _fx.analyze(flat)
    base["forensics"] = fx
    if not hits:
        if fx["verdict"] == "malicious":
            # Detection gap safety net: forensics alone can raise, never close, a case.
            return {**base, "verdict": "suspicious", "confidence": "low",
                    "recommended_action": "flag_for_human_review",
                    "narrative": "No rule matched, but endpoint forensics found "
                                 f"{sum(s['weight'] == 'supporting' for s in fx['signals'])} "
                                 "supporting indicators: possible detection gap."}
        return {**base, "verdict": "no_detection", "confidence": "n/a",
                "recommended_action": "none",
                "narrative": "No rule in the ~3,000-rule corpus matched this event."}

    swarm = st["swarm"]
    signal = _signal(flat, hits)
    n = max_agents if max_agents is not None else len(swarm.HYPOTHESES)
    results = swarm.run_swarm_sync(signal, max_agents=n)
    outcome = swarm.hold_debate(results)
    win = outcome.winner
    top_sev = max((_SEV.get(h.severity, 0) for h in hits), default=0)
    corroborated = any(r.support_score > 0 for r in results)

    best_benign = max((r.score for r in outcome.ranked if r.benign), default=0.0)
    margin = (win.score - best_benign) if win else 0.0
    if win is None or not corroborated:
        verdict, conf, action = "suspicious", "low", "flag_for_human_review"
        why = "a rule fired but no hypothesis was corroborated by the evidence"
    elif win.benign and (fx["verdict"] == "malicious" or fx["manipulation_attempts"]):
        # The defense may not outvote hard forensic indicators or an attempt to
        # talk the analyst into closing the case.
        verdict, conf, action = "suspicious", "medium", "flag_for_human_review"
        why = "defense won the debate but forensics found contradicting indicators/manipulation"
    elif win.benign:
        verdict, conf = "likely_benign", "medium"
        action = "flag_for_human_review" if top_sev >= _SEV["high"] else "none"
        why = f"defense hypothesis '{win.label}' won the debate"
    elif win.score >= 0.2 and margin >= 0.15 and top_sev >= _SEV["high"]:
        # Calibrated to the swarm's real score scale (one keyword = 0.2, plus
        # 0.24 per corroborating technique); NOT the 0..1 range it could emit.
        verdict, conf, action = "malicious", "high", "escalate_analyst"
        why = (f"prosecution hypothesis '{win.label}' won the debate "
               f"(score {win.score}, margin {margin:.2f} over best benign)")
    else:
        verdict, conf, action = "suspicious", "low", "flag_for_human_review"
        why = f"'{win.label}' led but below the escalation threshold"

    return {**base, "verdict": verdict, "confidence": conf, "recommended_action": action,
            "narrative": f"{len(hits)} rule(s) fired (max severity "
                         f"{[k for k, v in _SEV.items() if v == top_sev][0]}); {why}.",
            "debate": outcome.ledger_payload, "swarm_size": len(results)}


def main(argv: list[str]) -> int:
    src = Path(argv[1]) if len(argv) > 1 else None
    if src is None:
        print("usage: pipeline.py events.jsonl|events.json", file=sys.stderr)
        return 2
    text = src.read_text(encoding="utf-8")
    rows = (json.loads(text) if text.lstrip().startswith("[")
            else [json.loads(l) for l in text.splitlines() if l.strip()])
    for r in rows:
        v = triage(r)
        print(json.dumps({k: v[k] for k in ("event_id", "image", "verdict", "confidence",
                                            "recommended_action", "narrative")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
