#!/usr/bin/env bash
# replay_tn.sh -- compile the 12 Tunisian rules and prove them through the
# real AiSOC DetectionEngine. Suite must stay green (upstream doctrine:
# executable = replayed through the real engine; a rule without a proven
# fixture pair does not ship).
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "==> compile tn rules"
"${PYTHON:-python3}" "$REPO_ROOT/detections/tn-src/compile.py"

echo "==> replay fixtures through the real engine"
"${PYTHON:-python3}" "$REPO_ROOT/detections/tn-src/replay.py"
