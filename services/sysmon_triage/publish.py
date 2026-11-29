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


NOTE_MAX = 235     # the console timeline cuts a note at ~250 chars and collapses line breaks


def _clip(text: str, n: int = NOTE_MAX) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def render_notes(v: dict) -> list[str]:
    """The reasoning as SHORT notes (one idea each): the console truncates long notes."""
    f = v["fields"]
    img = str(f.get("Image") or f.get("SourceImage") or "?").replace("\\", "/").rsplit("/", 1)[-1]
    llm = v.get("llm")
    notes = [_clip(f"TRIAGE VERDICT: {v['verdict'].upper()} ({v['confidence']}) -> {v['recommended_action']}. "
                   f"Mode: {v['mode']}"),
             _clip(f"EVENT: EID {v['event_id']} on {f.get('Computer', '?')}: {img}"
                   + (f" | cmd: {f['CommandLine']}" if f.get("CommandLine") else "")
                   + (f" | parent: {str(f['ParentImage']).replace(chr(92), '/').rsplit('/', 1)[-1]}" if f.get("ParentImage") else "")
                   + (f" | user: {f['User']}" if f.get("User") else ""))]
    notes += [_clip(f"1) DETECTION [{r['severity']}] {r['name']} ({','.join(r['mitre'])})") for r in v["rules_fired"]] \
        or ["1) DETECTION: no rule matched"]
    d = v.get("debate")
    if d and d.get("source") == "llm":
        for h in d["hypotheses"]:
            side = "DEFENSE" if h["benign"] else "PROSECUTION"
            win = " <- WINNER" if h["key"] == d["winner"] else ""
            ev = "; ".join(h["evidence"][:2]) or "no grounded evidence"
            notes.append(_clip(f"2) DEBATE {side}: {h['label']} score {h['score']:.2f} (model said {h['raw_score']:.2f}"
                               f", {h['dropped_ungrounded']} ungrounded claim(s) dropped, {h['anchors']} verified anchor(s)){win}. Evidence: {ev}"))
        fl = d.get("floor") or {}
        if fl.get("hypotheses"):
            top = ", ".join(f"{x['label'].split(' (')[0]} {x['score']:.2f}" for x in fl["hypotheses"][:2])
            notes.append(_clip(f"2b) DETERMINISTIC FLOOR debate (no LLM): {top}. Floor verdict: {v.get('floor_verdict')}"))
    elif d:
        for i, h in enumerate(d["hypotheses"][:3], 1):
            side = "DEFENSE" if h["benign"] else "ATTACK"
            ev = ", ".join(h.get("evidence", [])) or "-"
            notes.append(_clip(f"2) DEBATE #{i} [{side}] {h['label']} {h['score']:.2f}"
                               + (" <- WINNER" if h["key"] == d["winner"] else "") + f" | evidence: {ev}"))
    fx = v["forensics"]
    notes.append(_clip(f"3) FORENSICS (heuristic): {fx['verdict']} ({fx['confidence']}); "
                       + ("; ".join(s["claim"] for s in fx["signals"][:3]) or "no indicators")))
    if fx.get("decoded_command"):
        notes.append(_clip(f"3b) DECODED COMMAND (our decoder): {fx['decoded_command']}"))
    if fx["manipulation_attempts"]:
        notes.append(_clip(f"3c) MANIPULATION ATTEMPT recorded (never exculpatory): {fx['manipulation_attempts']}"))
    if llm:
        lf = llm["forensics"]
        sig = "; ".join(f"{x['claim']} [{x['field']}: \"{x['quote']}\"]" for x in lf.get("signals", [])[:2]) or "no grounded signals"
        notes.append(_clip(f"3d) FORENSICS (LLM, grounded): {llm['forensics_final']} combined; model: {lf.get('status')}; "
                           f"{lf.get('dropped', 0)} ungrounded dropped; {sig}"))
    notes.append(_clip(f"4) VERDICT LOGIC: {v['narrative']}"))
    return notes


def render_note(v: dict) -> str:        # kept for callers that want a single block
    return "\n".join(render_notes(v))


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
    client = None
    if "--llm" in argv:
        import llm as _llm  # noqa: PLC0415
        client = _llm.from_env()
    paths = [a for a in argv[1:] if not a.startswith("--")]
    events = P.parse_events((Path(paths[0]) if paths else SAMPLES).read_text(encoding="utf-8"))
    alerts = api.call("GET", "/api/v1/alerts?limit=200")
    alerts = alerts.get("alerts", alerts.get("items", alerts)) if isinstance(alerts, dict) else alerts
    by_title = {}
    for a in alerts:
        by_title.setdefault(a.get("title") or a.get("name"), a["id"])
    made = 0
    for ev in events:
        v = P.triage(ev, llm=client)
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
            for n in render_notes(v):
                api.call("POST", f"/api/v1/cases/{case['id']}/notes", {"body": n})
        except urllib.error.HTTPError as e:
            print(f"FAIL {label}: HTTP {e.code} {e.read().decode()[:200]}", file=sys.stderr)
            return 1
        made += 1
        print(f"case for '{label}': {v['verdict']}")
    print(f"published {made} cases with triage notes. Console -> Cases.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
