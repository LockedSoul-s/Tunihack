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
import re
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
    return {k: v for k, v in flat.items() if v not in (None, "") and not str(k).startswith("_")}


def _xml_events(text: str) -> list[dict[str, Any]]:
    """Sysmon events exported as XML (`wevtutil qe ... /f:xml`): one or many <Event>."""
    import xml.etree.ElementTree as ET  # noqa: PLC0415

    # No DTD/entity processing is performed by ElementTree on untrusted text
    # beyond the built-in five entities; we also refuse documents declaring a DOCTYPE.
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise ValueError("XML with DOCTYPE/ENTITY declarations is refused")
    decl = re.compile(r"<\?xml[^>]*\?>")
    root = ET.fromstring(f"<root>{decl.sub('', text)}</root>")
    out = []
    for ev in root.iter():
        if ev.tag.split("}")[-1] != "Event":
            continue
        flat: dict[str, Any] = {}
        for node in ev.iter():
            tag = node.tag.split("}")[-1]
            if tag in ("EventID", "Channel", "Computer") and node.text:
                flat[tag] = node.text.strip()
            elif tag == "Data" and node.get("Name"):
                flat[node.get("Name")] = (node.text or "").strip()
            elif tag == "TimeCreated" and node.get("SystemTime"):
                flat["UtcTime"] = node.get("SystemTime")
        out.append(flat)
    return out


def parse_events(text: str) -> list[dict[str, Any]]:
    """Accept a JSON array, one JSON object, JSON Lines, or Sysmon XML."""
    t = text.strip()
    if not t:
        return []
    if t.startswith("<"):
        return _xml_events(t)
    if t.startswith("["):
        data = json.loads(t)
    else:
        try:
            data = [json.loads(t)]          # a single (possibly pretty-printed) object
        except json.JSONDecodeError:
            data = [json.loads(line) for line in t.splitlines() if line.strip()]
    if not all(isinstance(d, dict) for d in data):
        raise ValueError("events must be JSON objects")
    return data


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


def _triage_det(event: dict[str, Any], *, max_agents: int | None = None) -> dict[str, Any]:
    """The deterministic floor: rules -> swarm -> debate -> heuristic forensics -> verdict.

    `max_agents=None` runs the FULL roster. Passing a cap below the roster
    size drops hypotheses from the END of the list, which is where the
    benign (defense) hypothesis lives -- see tests/test_swarm_defense_slot.py.
    """
    st = _load()
    flat = normalise(event)
    hits = st["engine"].evaluate(_envelope(flat))
    base = {"mode": "deterministic-offline (no LLM)", "label": event.get("_label"),
            "event_id": flat.get("EventID"), "fields": flat,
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


def _side_row(side: dict[str, Any], *, benign: bool) -> dict[str, Any]:
    return {"key": side["key"], "label": side["label"], "benign": benign, "score": side["score"],
            "raw_score": side.get("raw_score", 0.0), "source": "llm", "status": side["status"],
            "evidence": [f'{e["field"]}: "{e["quote"]}"' for e in side.get("evidence", [])],
            "contradictions": side.get("contradictions", []), "dropped_ungrounded": side.get("dropped", 0),
            "anchors": side.get("anchors", 0), "dropped_items": side.get("dropped_items", []),
            "rationale": side.get("rationale", "")}


def triage(event: dict[str, Any], *, max_agents: int | None = None, llm: Any = None) -> dict[str, Any]:
    """One Sysmon event in -> verdict JSON out.

    Without `llm`: the deterministic floor only (offline, no model).
    With `llm` (an llm.LLMClient-like object): the floor ALWAYS runs; when there is something
    to argue about (a rule fired, or forensics alone found indicators) three LLM specialists
    run concurrently and their guarded result becomes the verdict. A boring event costs no
    model call. The floor's own verdict is kept as `floor_verdict` for comparison.
    """
    det = _triage_det(event, max_agents=max_agents)
    fx, hits = det["forensics"], det["rules_fired"]
    if llm is None or (not hits and fx["verdict"] != "malicious"):
        return det
    import agents  # noqa: PLC0415  (lazy: keeps the offline path free of it)

    floor = (det.get("debate") or {}).get("hypotheses", [])
    r = agents.run(llm, det["fields"], hits, fx, floor, det["verdict"])
    pros, defn = _side_row(r["prosecution"], benign=False), _side_row(r["defense"], benign=True)
    win = pros if pros["score"] >= defn["score"] else defn
    top = max((_SEV.get(h["severity"], 0) for h in hits), default=0)
    out = {**det, "mode": f"llm+guardrails ({getattr(llm, 'model', '?')}); deterministic floor always runs",
           "floor_verdict": det["verdict"], "verdict": r["verdict"], "confidence": r["confidence"],
           "recommended_action": r["recommended_action"],
           "narrative": (f"{len(hits)} rule(s) fired (max severity {[k for k, v in _SEV.items() if v == top][0] if hits else 'none'}); "
                         f"{r['why']}. Floor said '{det['verdict']}'."),
           "debate": {"step_type": "debate", "source": "llm", "hypotheses": sorted([pros, defn], key=lambda h: -h["score"]),
                      "winner": win["key"], "winner_label": win["label"],
                      "winner_confidence": round(abs(pros["score"] - defn["score"]), 3), "floor": det.get("debate")},
           "llm": {"model": getattr(llm, "model", "?"), "forensics": r["forensics"],
                   "forensics_final": r["forensics_final"],
                   "specialists": {n: {"status": r[n]["status"], "error": r[n].get("error"),
                                       "seconds": (r[n].get("meta") or {}).get("seconds")}
                                   for n in ("prosecution", "defense")}}}
    out["llm"]["specialists"]["forensics"] = {"status": r["forensics"]["status"], "error": r["forensics"].get("error"),
                                              "seconds": (r["forensics"].get("meta") or {}).get("seconds")}
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: pipeline.py FILE   (JSON array | JSON Lines | Sysmon XML)", file=sys.stderr)
        return 2
    use_llm = "--llm" in argv
    path = next(a for a in argv[1:] if not a.startswith("--"))
    client = None
    if use_llm:
        import llm as _llm  # noqa: PLC0415
        client = _llm.from_env()
    rows = parse_events(Path(path).read_text(encoding="utf-8"))
    width = 15
    for r in rows:
        v = triage(r, llm=client)
        img = (v["image"] or "?").replace("\\", "/").rsplit("/", 1)[-1]
        label = f"  [{v['label']}]" if v.get("label") else ""
        print(f"EID {v['event_id']!s:<3} {img:<20} {v['verdict'].upper():<{width}} "
              f"{v['confidence']:<6} {v['recommended_action']:<22}{label}")
        print(f"        {v['narrative']}")
        if v.get("debate"):
            top = ", ".join(f"{h['label'].split(' (')[0]} {h['score']:.2f}" for h in v["debate"]["hypotheses"][:3])
            print(f"        debate: {top}")
        if v.get("floor_verdict") and v["floor_verdict"] != v["verdict"]:
            print(f"        (deterministic floor said: {v['floor_verdict']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
