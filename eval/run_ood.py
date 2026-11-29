"""run_ood.py -- out-of-distribution regression runner (owner: editor-evalqa).

Reads eval/ood_cases.json (hand-written, NOT from corpus/generators) and runs
each case through the real spine pipeline / forensics service / injection
scanner. 'must' cases fail the run on regression. 'known_gap' cases are
reported honestly: GAP while they fail, STALE (also a failure) when they start
passing so the flag is removed and the claim updated.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "detections" / "tn-src"))
sys.path.insert(0, str(ROOT / "services" / "forensics"))

import importlib.util  # noqa: E402

import tn_pipeline as tp  # noqa: E402
from schemas import find_manipulation_attempts  # noqa: E402

# services/forensics/app.py would shadow the vendored `app` package the
# detection engine imports, so load it under an alias, after the engine.
_ENGINE, _ = tp.load_engine()
_spec = importlib.util.spec_from_file_location("forensics_app", ROOT / "services" / "forensics" / "app.py")
forensics = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(forensics)


def main() -> int:
    spec = json.loads((ROOT / "eval" / "ood_cases.json").read_text(encoding="utf-8"))
    engine = _ENGINE
    seeds = tp.load_seeds()
    bad, gaps = 0, 0

    def report(cid: str, ok: bool, gap: bool, detail: str) -> None:
        nonlocal bad, gaps
        if gap and not ok:
            gaps += 1
            print(f"[GAP  ] {cid}  (known, documented)  {detail}")
        elif gap and ok:
            bad += 1
            print(f"[STALE] {cid}  now passes - remove known_gap and update docs")
        elif ok:
            print(f"[PASS ] {cid}")
        else:
            bad += 1
            print(f"[FAIL ] {cid}  {detail}")

    for c in spec["cases"]:
        hits = [h.rule_id for h in tp.run_event(c["event"], engine, seeds)]
        ok = bool(hits) == (c["expect"] == "fire")
        report(c["id"], ok, c.get("known_gap", False), f"expected {c['expect']}, rules={hits}")
    for c in spec["forensics"]:
        v = forensics.analyze(c["event"])
        report(c["id"], v["verdict"] == c["expect_verdict"], False,
               f"expected {c['expect_verdict']}, got {v['verdict']} {[s['id'] for s in v['signals']]}")
    for c in spec["injection"]:
        got = bool(find_manipulation_attempts(c["text"]))
        report(c["id"], got == c["expect"], c.get("known_gap", False), f"detected={got}")

    n = len(spec["cases"]) + len(spec["forensics"]) + len(spec["injection"])
    print(f"\nood: {n} cases, {bad} failing, {gaps} known gaps")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
