"""compile.py -- compile detections/tn-src/rules/*.yml into the upstream ruleset JSON.

owner: dev-spine. Generated output: detections/tn-src/compiled/tn_ruleset.json
(upstream doctrine: the JSON the engine loads is generated, never hand-edited).

The parser is a deliberately small YAML subset reader (flat keys + one
mapping + one inline list) -- no PyYAML dependency at demo time.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TN_SRC = Path(__file__).resolve().parent
RULES_DIR = TN_SRC / "rules"
SEEDS_PATH = TN_SRC / "seeds" / "tn-seeds.txt"
OUT_PATH = TN_SRC / "compiled" / "tn_ruleset.json"

_SEVERITIES = ("info", "low", "medium", "high", "critical")


def _parse_inline_list(value: str) -> list[str]:
    inner = value.strip().strip("[]")
    return [t.strip().strip("\"'") for t in inner.split(",") if t.strip()]


def parse_rule(path: Path) -> dict:
    """Parse one rule file into the upstream rule record.

    Enforces: severity ladder exact (info|low|medium|high|critical), id
    pattern det-tn-NNN, mitre technique ids well-formed. Refuses unknown
    top-level keys (a typo in a rule source must fail the compile, not
    silently drop a clause).
    """
    text = path.read_text(encoding="utf-8")
    rule: dict = {}
    in_match = False
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if line.startswith("match_when:"):
            in_match = True
            rule["match_when"] = {}
            continue
        if in_match and (line.startswith(" ") or line.startswith("\t")):
            key, _, val = line.strip().partition(":")
            rule["match_when"][key.strip()] = json.loads(val.strip()) if val.strip() else None
            continue
        in_match = False
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if key == "mitre":
            rule["mitre"] = _parse_inline_list(val)
        elif key == "id":
            rule["id"] = val
        elif key == "name":
            rule["name"] = val.strip("\"'")
        elif key == "slug":
            rule["slug"] = val
        elif key == "severity":
            rule["severity"] = val
        elif key == "category":
            rule["category"] = val
        elif key == "product":
            rule["product"] = val
        elif key == "service":
            rule["service"] = val
        else:
            raise SystemExit(f"{path.name}: unknown top-level key '{key}' -- fix the source or extend the parser")

    # --- validations (fail loud, upstream style) ---------------------------
    rid = rule.get("id", "")
    if not re.fullmatch(r"det-tn-\d{3}", rid):
        raise SystemExit(f"{path.name}: bad rule id '{rid}' (expected det-tn-NNN)")
    if rule.get("severity") not in _SEVERITIES:
        raise SystemExit(f"{path.name}: severity '{rule.get('severity')}' not on the ladder {list(_SEVERITIES)}")
    for tech in rule.get("mitre", []):
        if not re.fullmatch(r"T\d{4}(?:\.\d{3})?", tech):
            raise SystemExit(f"{path.name}: malformed MITRE id '{tech}'")
    mw = rule.get("match_when")
    if not isinstance(mw, dict) or not mw:
        raise SystemExit(f"{path.name}: empty or missing match_when")
    for cond in mw:
        base = cond.split("_lt")[0].split("_gt")[0].split("_gte")[0].split("_lte")[0]
        if not re.fullmatch(r"tn_[a-z0-9_]+", base):
            raise SystemExit(f"{path.name}: match key '{cond}' must reference a tn_* feature field")
    return rule


def compile_ruleset() -> dict:
    rules = [parse_rule(p) for p in sorted(RULES_DIR.glob("*.yml"))]
    if not rules:
        raise SystemExit("no rule sources found in " + str(RULES_DIR))
    rules.sort(key=lambda r: r["id"])  # filename order is alphabetical, ids are not
    ids = [r["id"] for r in rules]
    slugs = [r["slug"] for r in rules]
    if len(set(ids)) != len(ids):
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        raise SystemExit(f"duplicate rule ids: {dupes}")
    if len(set(slugs)) != len(slugs):
        raise SystemExit("duplicate slugs in rule sources")
    expected = [f"det-tn-{n:03d}" for n in range(1, len(rules) + 1)]
    if ids != expected:
        raise SystemExit(f"rule ids must be contiguous det-tn-001..{expected[-1]}; got {ids}")
    return {
        "count": len(rules),
        "version": "tn-1.0.0",
        "rules": rules,
    }


def main() -> int:
    ruleset = compile_ruleset()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(ruleset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    severities = {}
    for r in ruleset["rules"]:
        severities[r["severity"]] = severities.get(r["severity"], 0) + 1
    print(f"compiled {ruleset['count']} rules -> {OUT_PATH.relative_to(TN_SRC.parent.parent)}")
    print("severity histogram:", json.dumps(severities, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
