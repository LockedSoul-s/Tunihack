#!/usr/bin/env python3
"""publish.py -- show OUR triage in the AiSOC console, as cases + notes.

The vendored AiSOC defines a `debate` step type but nothing in its live agents
service emits one, and investigation runs/events are read-only over the API. The
supported write path is cases: for each event we run the real offline pipeline
(engine -> swarm -> debate -> forensics -> verdict), create a case linked to the
matching alert, and post the full reasoning as a case note.

    AISOC_API_TOKEN=... python3 services/sysmon_triage/publish.py [FILE]

Honest labelling: every note says the verdict is deterministic-offline (no LLM)
and was produced by this repo's pipeline, not by AiSOC's agent funnel.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline as P  # noqa: E402

SAMPLES = Path(__file__).resolve().parent / "samples" / "sysmon_events.jsonl"
_SEV = {"malicious": "critical", "suspicious": "medium", "likely_benign": "low", "no_detection": "info"}


def _bar(score: float, width: int = 20) -> str:
    n = max(0, min(width, round(score * width / 0.5)))     # 0.5 = a very strong score on this scale
    return "█" * n + "░" * (width - n)


def render_note(v: dict) -> str:
    f = v["fields"]
    img = f.get("Image") or f.get("SourceImage") or "?"
    lines = [
        f"FOOLPROOF SYSMON TRIAGE  |  VERDICT: {v['verdict'].upper()} ({v['confidence']})  ->  {v['recommended_action']}",
        f"Mode: {v['mode']}. Produced by this repo's pipeline, not by AiSOC's LLM agent funnel.",
        "",
        f"EVENT  EID {v['event_id']}  host={f.get('Computer', '?')}  image={img}",
    ]
    for k in ("CommandLine", "ParentImage", "User", "TargetImage", "GrantedAccess"):
        if f.get(k):
            lines.append(f"       {k}: {f[k]}")
    lines += ["", "1) DETECTION  (AiSOC engine, ~3,000 rules + det-sysmon-001)"]
    lines += [f"   - [{r['severity']}] {r['name']}  {','.join(r['mitre'])}  ({r['id'][:24]})" for r in v["rules_fired"]] \
        or ["   - no rule matched"]
    d = v.get("debate")
    lines += ["", "2) DEBATE  (swarm of 5 hypotheses: 4 attack vs 1 benign/defense)"]
    if d:
        for i, h in enumerate(d["hypotheses"], 1):
            side = "DEFENSE" if h["benign"] else "ATTACK "
            crown = "  <== WINNER" if h["key"] == d["winner"] else ""
            lines.append(f"   #{i} [{side}] {h['label'][:38]:<38} {h['score']:.2f} {_bar(h['score'])}{crown}")
            if h["evidence"]:
                lines.append(f"        evidence:      {', '.join(h['evidence'])}")
            if h["contradictions"]:
                lines.append(f"        contradicted:  {', '.join(h['contradictions'])}")
        lines.append(f"   winner confidence (margin over runner-up): {d['winner_confidence']}")
    else:
        lines.append("   not run: no rule fired, so there was no alert to argue about")
    fx = v["forensics"]
    lines += ["", f"3) ENDPOINT FORENSICS  (heuristic)  verdict: {fx['verdict']} ({fx['confidence']})"]
    lines += [f"   - {s['id']} [{s['kind']}/{s['weight']}] {s['claim']}  <{s['evidence_ref']}>" for s in fx["signals"]] \
        or ["   - no forensic indicators"]
    if fx.get("decoded_command"):
        lines.append(f"   decoded command: {fx['decoded_command']}")
    if fx["manipulation_attempts"]:
        lines.append(f"   MANIPULATION ATTEMPT recorded (never exculpatory): {fx['manipulation_attempts']}")
    lines += ["", f"4) VERDICT  {v['narrative']}"]
    return "\n".join(lines)


class Api:
    def __init__(self, base: str, token: str) -> None:
        self.base, self.token = base.rstrip("/"), token

    def call(self, method: str, path: str, body: dict | None = None):
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"null")


def main(argv: list[str]) -> int:
    token = os.environ.get("AISOC_API_TOKEN", "")
    if not token:
        print("AISOC_API_TOKEN is not set (scripts/stack.sh publish mints one).", file=sys.stderr)
        return 2
    api = Api(os.environ.get("AISOC_API_URL", "http://localhost:8000"), token)
    events = P.parse_events((Path(argv[1]) if len(argv) > 1 else SAMPLES).read_text(encoding="utf-8"))
    alerts = api.call("GET", "/api/v1/alerts?limit=200")
    alerts = alerts.get("alerts", alerts.get("items", alerts)) if isinstance(alerts, dict) else alerts
    by_title = {}
    for a in alerts:
        by_title.setdefault(a.get("title") or a.get("name"), a["id"])
    made = 0
    for ev in events:
        v = P.triage(ev)
        if v["verdict"] == "no_detection":
            continue                                    # nothing to argue about: no case
        label = v.get("label") or f"Sysmon EID {v['event_id']}"
        techs = sorted({t for r in v["rules_fired"] for t in r["mitre"]})
        body = {"title": f"[Sysmon triage] {label} - {v['verdict'].upper()}"[:200],
                "description": v["narrative"], "severity": _SEV[v["verdict"]],
                "alert_ids": [by_title[label]] if label in by_title else [],
                "mitre_techniques": techs,
                "tags": {"verdict": v["verdict"], "source": "foolproof-sysmon-triage",
                         "host": str(v["fields"].get("Computer", ""))}}
        try:
            case = api.call("POST", "/api/v1/cases", body)
            api.call("POST", f"/api/v1/cases/{case['id']}/notes", {"body": render_note(v)})
        except urllib.error.HTTPError as e:
            print(f"FAIL {label}: HTTP {e.code} {e.read().decode()[:200]}", file=sys.stderr)
            return 1
        made += 1
        print(f"case for '{label}': {v['verdict']}")
    print(f"published {made} cases with triage notes. Console -> Cases.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
