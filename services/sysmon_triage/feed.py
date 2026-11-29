#!/usr/bin/env python3
"""feed.py -- push Sysmon events into a RUNNING AiSOC stack's ingest API.

    AISOC_INGEST_TOKEN=... python3 services/sysmon_triage/feed.py [FILE]

Behaviour observed on a live stack: ingest raises a generic alert for EVERY windows_event
event (a Notepad launch included), whether or not a rule matched; rule hits then add their
own named, higher-severity alerts. `title` is set from the sample label only so the console
is readable. Telling Mimikatz from Notepad is the triage layer's job, not ingest's.
Events keep their ORIGINAL Sysmon field names (Image, CommandLine, EventID...):
ingest stores the payload as `raw_data` and classifies connector_type
`windows_event` as Process Activity, which is the shape the Sigma rules read.
FILE may be JSON, JSON Lines or Sysmon XML (default: the bundled samples).
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import parse_events  # noqa: E402

SAMPLES = Path(__file__).resolve().parent / "samples" / "sysmon_events.jsonl"


def build_batch(events: list[dict], connector_id: str = "foolproof-sysmon") -> dict:
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out = []
    for ev in events:
        e = {k: v for k, v in ev.items() if not k.startswith("_")}
        e.setdefault("timestamp", now)
        e.setdefault("title", ev.get("_label") or f"Sysmon EID {e.get('EventID')}: {Path(str(e.get('Image') or e.get('SourceImage') or '?').replace(chr(92), '/')).name}")
        e.setdefault("host", e.get("Computer", "unknown-host"))
        out.append(e)
    return {"connector_id": connector_id, "connector_type": "windows_event",
            "source_format": "json", "events": out}


def main(argv: list[str]) -> int:
    token = os.environ.get("AISOC_INGEST_TOKEN", "")
    url = os.environ.get("AISOC_INGEST_URL", "http://localhost:8081").rstrip("/") + "/v1/ingest/batch"
    path = Path(argv[1]) if len(argv) > 1 else SAMPLES
    events = parse_events(path.read_text(encoding="utf-8"))
    if not token:
        print("AISOC_INGEST_TOKEN is not set. Mint one with: scripts/stack.sh token", file=sys.stderr)
        return 2
    req = urllib.request.Request(url, data=json.dumps(build_batch(events)).encode(), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode()[:300]
            print(f"HTTP {resp.status} from {url}\n{body}")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode()[:300]}", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"cannot reach {url}: {e.reason}  (is the stack up? scripts/stack.sh status)", file=sys.stderr)
        return 1
    print(f"sent {len(events)} Sysmon events. Open the console -> Alerts.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
