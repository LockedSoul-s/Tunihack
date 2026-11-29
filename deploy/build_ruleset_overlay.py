#!/usr/bin/env python3
"""Build the merged detection ruleset the `fusion` container will load.

The fusion image bakes /app/app/data/detection_ruleset.json. `make up` pulls
prebuilt upstream images, so editing vendored source would never reach the
container. Instead we write upstream rules + ours into deploy/generated/ and
bind-mount that file over the baked one (deploy/docker-compose.foolproof.yml).
Vendored files stay byte-identical to upstream.

Refuses to run if one of our rule ids already exists upstream (would silently
shadow it) and records provenance counts so the merge is auditable.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "vendor/aisoc/services/fusion/app/data/detection_ruleset.json"
OURS = ROOT / "services/sysmon_triage/rules/sysmon_gaps.json"
OUT = ROOT / "deploy/generated/detection_ruleset.json"


def merge(upstream: dict, ours: list[dict]) -> dict:
    rules = list(upstream.get("rules") or [])
    existing = {r.get("id") for r in rules}
    clash = sorted(r["id"] for r in ours if r["id"] in existing)
    if clash:
        raise SystemExit(f"refusing to merge: rule ids already exist upstream: {clash}")
    for r in ours:
        for key in ("id", "name", "severity", "category", "match_when"):
            if key not in r:
                raise SystemExit(f"rule {r.get('id')} missing required key {key!r}")
    out = {k: v for k, v in upstream.items() if k != "rules"}
    out["rules"] = rules + [{k: v for k, v in r.items() if not k.startswith("_")} for r in ours]
    if "count" in out:
        out["count"] = len(out["rules"])   # keep the upstream summary field truthful
    return out


def main() -> int:
    upstream = json.loads(UPSTREAM.read_text(encoding="utf-8"))
    ours = json.loads(OURS.read_text(encoding="utf-8"))["rules"]
    merged = merge(upstream, ours)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(merged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"overlay ruleset: {len(upstream.get('rules') or [])} upstream + {len(ours)} ours "
          f"= {len(merged['rules'])} -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
