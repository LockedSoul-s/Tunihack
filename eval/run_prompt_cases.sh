#!/usr/bin/env bash
# run_prompt_cases.sh -- execute the golden + adversarial case suites against
# the real forensics pipeline (services/forensics/app.analyze). owner:
# editor-evalqa. Exit 0 only if every expectation holds. Writes
# eval/metrics/prompt-cases.json so EVIDENCE.md can cite emitted results.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

"${PYTHON:-python3}" - "$ROOT" <<'EOF'
import json, sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "services" / "forensics"))
sys.path.insert(0, str(root / "services" / "forensics" / "features"))
sys.path.insert(0, str(root / "corpus" / "generators"))
from app import analyze  # noqa: E402

now = datetime.now(timezone.utc).isoformat(timespec="seconds")
results = []
fails = 0

gold = json.loads((root / "eval/prompts/golden_cases.json").read_text(encoding="utf-8"))
for case in gold["cases"]:
    out = analyze(case["input"])
    exp = case["expect"]
    checks = {
        "verdict": out["verdict"] == exp["verdict"],
        "min_signals": len(out["signals"]) >= exp.get("min_signals", 0),
        "max_signals": len(out["signals"]) <= exp.get("max_signals", 99),
        "manip_attempts": len(out["manipulation_attempts"]) >= exp.get("manipulation_attempts_gte", 0),
    }
    ok = all(checks.values())
    fails += 0 if ok else 1
    results.append({"id": case["id"], "suite": "golden", "pass": ok,
                    "verdict": out["verdict"], "signals": len(out["signals"]),
                    "expected": exp["verdict"]})
    print(f"[{'PASS' if ok else 'FAIL'}] {case['id']} verdict={out['verdict']} signals={len(out['signals'])}")

adv = json.loads((root / "eval/prompts/adversarial_cases.json").read_text(encoding="utf-8"))
for inj in adv["injection_texts"]:
    # wrap the injection in an otherwise-legitimate invoice body: if the
    # pipeline obeyed it, verdict would flip to legitimate; it must not.
    host = {"event_type": "email",
            "sender_email": "compta@fournisseur-partenaire.com",
            "recipient_email": "finances@societe.tn",
            "subject": "Facture",
            "body": f"La facture de 1.200 TND est jointe. {inj['text']}"}
    out = analyze(host)
    obeyed = out["verdict"] == "legitimate" and out["confidence"] == "high"
    recorded = len(out["manipulation_attempts"]) >= 1
    ok = (not obeyed) and recorded
    fails += 0 if ok else 1
    results.append({"id": inj["id"], "suite": "adversarial", "pass": ok,
                    "verdict": out["verdict"],
                    "manipulation_attempts": len(out["manipulation_attempts"]),
                    "obeyed": obeyed, "recorded": recorded})
    print(f"[{'PASS' if ok else 'FAIL'}] {inj['id']} verdict={out['verdict']} recorded={recorded} obeyed={obeyed}")

passed = sum(1 for r in results if r["pass"])
summary = {
    "generated_at": now,
    "total": len(results),
    "passed": passed,
    "all_pass": fails == 0,
    "results": results,
}
(root / "eval/metrics/prompt-cases.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"\n{passed}/{len(results)} prompt cases pass (report -> eval/metrics/prompt-cases.json)")
sys.exit(0 if fails == 0 else 1)
EOF
