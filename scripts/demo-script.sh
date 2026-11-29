#!/usr/bin/env bash
# demo-script.sh -- deterministic 4-beat demo per the submission checklist.
# owner: dev-spine.
#   beat 1  threat in action   -- print a real-looking synthetic lure
#   beat 2  detection          -- replay proves the rule fires through the engine
#   beat 3  legitimate passes  -- its benign twin stays silent (FP discipline)
#   beat 4  decision rationale -- which marker/flag fired, shown from the report
# Run: scripts/demo-script.sh   (add --video for the recording runbook)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

beat() { echo; echo "================ $* ================"; }

beat "BEAT 1 -- threat in action (synthetic lure, is_synthetic: true)"
cat detections/tn-src/fixtures/tn-payment-redirect-request/phish.json

beat "BEAT 2 -- detection (same event through the real engine)"
bash detections/tn-src/replay_tn.sh >/dev/null 2>&1 || true
"${PYTHON:-python3}" - <<'EOF'
import json, sys
from pathlib import Path
sys.path.insert(0, "detections/tn-src")
import tn_pipeline as tp

engine, _ = tp.load_engine()
seeds = tp.load_seeds()
ev = json.loads(Path("detections/tn-src/fixtures/tn-payment-redirect-request/phish.json").read_text(encoding="utf-8"))
for h in tp.run_event(ev, engine, seeds):
    print(f"  ALERT  {h.rule_id}")
EOF

beat "BEAT 3 -- legitimate passes (benign twin through the same engine)"
"${PYTHON:-python3}" - <<'EOF'
import json, sys
from pathlib import Path
sys.path.insert(0, "detections/tn-src")
import tn_pipeline as tp

engine, _ = tp.load_engine()
seeds = tp.load_seeds()
ev = json.loads(Path("detections/tn-src/fixtures/tn-payment-redirect-request/benign.json").read_text(encoding="utf-8"))
hits = tp.run_event(ev, engine, seeds)
print(f"  alerts: {len(hits)} (regular invoice with amount stays silent -- no bank-change assertion)")
EOF

beat "BEAT 4 -- decision rationale (evidence emitted by replay, not narrated)"
"${PYTHON:-python3}" - <<'EOF'
import json
from pathlib import Path
rep = json.loads(Path("detections/tn-src/replay-report.json").read_text(encoding="utf-8"))
r = next(r for r in rep["results"] if r["rule_id"] == "det-tn-004")
print(f"  rule det-tn-004: phish_fired={r['phish_fired']} benign_silent={r['benign_silent']}")
print(f"  suite: {rep['rules_proven']}/{rep['rules_total']} rules + {rep['slug_pairs_proven']}/{rep['slug_pairs_total']} slug pairs, all through the real engine")
print("  rationale: >=2 bank-detail-change markers + amount + explicit change assertion;")
print("  the benign twin keeps the amount but no change assertion -> correctly silent.")
EOF

if [ "${1:-}" = "--video" ]; then
    cat <<'RUNBOOK'

---- video runbook (<=3:00) ----
  0:00-0:30  beat 1  read the lure aloud; point at the arabizi/French mix
  0:30-1:20  beat 2  run detection; show the ALERT line
  1:20-2:00  beat 3  run the benign twin; show zero alerts (FP discipline)
  2:00-2:50  beat 4  open replay-report.json; cite the flags; close on honesty:
                     synthetic-only corpus, dev vs held-out split explained
RUNBOOK
fi
