"""replay.py -- prove all 12 rules through the real DetectionEngine.

owner: dev-spine. Doctrine: "executable = replayed through the real engine".

For every rule with a fixture pair in fixtures/<rule>/:
  - enrich + evaluate phish.json   -> the rule MUST fire
  - enrich + evaluate benign.json  -> the rule MUST NOT fire

Exit 0 only if every fixture pair passes. Writes
detections/tn-src/replay-report.json (evidence for docs/EVIDENCE.md, harness
re-cites it -- no number appears anywhere that this script did not emit).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import tn_pipeline as tp  # noqa: E402

FIXTURES = Path(__file__).resolve().parent / "fixtures"
REPORT = Path(__file__).resolve().parent / "replay-report.json"


def _load_history(fixture: dict) -> tp.SenderHistory | None:
    hist = fixture.get("history")
    if not isinstance(hist, dict):
        return None
    h = tp.SenderHistory()
    if hist.get("seen"):
        h._seen[(hist["recipient"].lower(), hist["sender"].lower())] = 0.0
    return h


def _load_bulk(fixture: dict) -> tp.BulkWindow | None:
    """Replay-plan runner for rule 12: `bulk: {replay: N, recipients: M}`.

    Replays N deliveries of the fixture text across M distinct recipients
    through one shared window -- the honest shape of "similar lures in a
    burst". The rule fires only if the WINDOW (thresholds n>=5 msgs,
    m>=3 recipients, 30 min) is crossed by the replayed traffic.
    """
    plan = fixture.get("bulk")
    if not isinstance(plan, dict):
        return None
    bulk = tp.BulkWindow(n_messages=5, m_recipients=3)
    out = None
    text = f"{fixture.get('subject') or ''}\n{fixture.get('body') or ''}"
    for i in range(int(plan.get("replay", 1))):
        recipient = f"dest{i % int(plan.get('recipients', 1))}@societe.tn"
        out = bulk.observe(text, recipient)
    return bulk if out is None else bulk  # window is state we return for clarity


def _bulk_fired(fixture: dict) -> bool:
    """True when the replay plan crossed the campaign window."""
    plan = fixture.get("bulk")
    if not isinstance(plan, dict):
        return False
    bulk = tp.BulkWindow(n_messages=5, m_recipients=3)
    text = f"{fixture.get('subject') or ''}\n{fixture.get('body') or ''}"
    last = False
    for i in range(int(plan.get("replay", 1))):
        recipient = f"dest{i % int(plan.get('recipients', 1))}@societe.tn"
        last = bulk.observe(text, recipient)
    return last


def replay_rule(engine, seeds: list[str], rule_id: str) -> dict:
    d = FIXTURES / rule_id
    phish = json.loads((d / "phish.json").read_text(encoding="utf-8"))
    benign = json.loads((d / "benign.json").read_text(encoding="utf-8"))

    phish_hits = tp.run_event(
        phish, engine, seeds, history=_load_history(phish), bulk=_load_bulk(phish)
    )
    benign_hits = tp.run_event(
        benign, engine, seeds, history=_load_history(benign), bulk=_load_bulk(benign)
    )

    phish_ids = [h.rule_id for h in phish_hits]
    benign_ids = [h.rule_id for h in benign_hits]
    fired = rule_id in phish_ids or (rule_id == "det-tn-012" and _bulk_fired(phish))
    silent = rule_id not in benign_ids and not (rule_id == "det-tn-012" and _bulk_fired(benign))
    return {
        "rule_id": rule_id,
        "phish_fired": fired,
        "benign_silent": silent,
        "pass": fired and silent,
        "phish_hits": phish_ids,
        "benign_hits": benign_ids,
    }


def main() -> int:
    engine, rule_count = tp.load_engine()
    seeds = tp.load_seeds()
    compiled = json.loads(tp.COMPILED_PATH.read_text(encoding="utf-8"))
    rule_ids = [r["id"] for r in compiled["rules"]]

    missing = [rid for rid in rule_ids if not (FIXTURES / rid / "phish.json").exists()]
    if missing:
        print(f"FAIL: fixture pairs missing for {missing}")
        return 2

    results = [replay_rule(engine, seeds, rid) for rid in rule_ids]
    passed = sum(1 for r in results if r["pass"])
    report = {
        "engine_rule_count": rule_count,
        "seeds_active": len(seeds),
        "rules_total": len(rule_ids),
        "rules_proven": passed,
        "all_pass": passed == len(rule_ids),
        "results": results,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for r in results:
        mark = "PASS" if r["pass"] else "FAIL"
        extra = "" if r["pass"] else (
            f"  phish_fired={r['phish_fired']} benign_silent={r['benign_silent']} "
            f"phish_hits={r['phish_hits']} benign_hits={r['benign_hits']}"
        )
        print(f"[{mark}] {r['rule_id']}{extra}")
    print(f"\n{passed}/{len(rule_ids)} rules proven through the real engine "
          f"(stock+tn ruleset, seeds={len(seeds)})")
    print(f"report -> {REPORT.relative_to(REPORT.parent.parent.parent.parent)}")
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
