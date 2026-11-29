#!/usr/bin/env bash
# bringup.sh -- from fresh clone to green evidence, stdlib-only. owner: dev-spine.
# G1 contract: `make up` (full AiSOC stack, docker) is NOT required to prove
# our layer. What our layer needs -- compile -> replay -> harness -> tests --
# needs Python 3.11+ plus requirements.txt (structlog, pydantic). The vendored stack bring-up is checked
# and honestly skipped when docker is unavailable; it is a demo nicety, not
# the detection-evidence path.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"   # bare `python` does not exist on Debian/Ubuntu/macOS defaults
fail() { echo "FAIL: $*"; exit 1; }
step() { echo "==> $*"; }

step "python version"
"$PY" - <<'EOF' || fail "python 3.11+ required"
import sys
v = sys.version_info
print(f"python {v.major}.{v.minor}.{v.micro}")
assert (v.major, v.minor) >= (3, 11), "need 3.11+"
EOF

step "runtime dependencies (structlog, pydantic -- the vendored engine imports them)"
"$PY" -c "import structlog, pydantic" 2>/dev/null || fail "missing deps. Run: $PY -m pip install -r requirements.txt  (or use a venv)"

step "env knobs (.env not required for the evidence path)"
if [ -f .env ]; then echo "    .env present"; else echo "    no .env (fine: detection layer needs none; stack demo generates its own)"; fi

step "compile tn rule sources -> compiled ruleset"
"$PY" detections/tn-src/compile.py

step "replay: prove all rules + slug pairs through the real engine"
bash detections/tn-src/replay_tn.sh

step "generate dev corpus if missing (deterministic seed 2026; gitignored output)"
if [ ! -f corpus/dev/messages.jsonl ] || [ ! -f corpus/dev/manifest.json ]; then
    "$PY" corpus/build_corpus.py
else
    echo "    corpus/dev present (regenerate anytime: python corpus/build_corpus.py)"
fi

step "eval harness: dev split metrics -> eval/metrics/"
"$PY" eval/harness.py

step "forensics service tests"
"$PY" services/forensics/tests/test_verdict_schema.py
"$PY" services/forensics/tests/test_injection_resistance.py
"$PY" services/forensics/tests/test_offline_floor.py

step "forensics + spine + governance tests (same set CI runs)"
"$PY" services/forensics/tests/test_pdf_meta_wiring.py
"$PY" detections/tn-src/tests/test_state_persistence.py
"$PY" detections/tn-src/tests/test_swarm_cap.py
"$PY" scripts/tests/test_untracked_ledger.py

step "out-of-distribution regression suite (hand-written, not generator output)"
"$PY" eval/run_ood.py

step "Sysmon triage: event -> engine -> swarm -> debate -> verdict (tests + sample run)"
"$PY" services/sysmon_triage/tests/test_sysmon_triage.py
"$PY" services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl

step "ledger consistency"
"$PY" scripts/verify_ledger.py

step "vendored AiSOC stack (docker demo path -- OPTIONAL)"
docker_ok=0
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    # Deeper probe: a daemon that answers but cannot extract/run images
    # (capability-restricted sandbox kernels: no CAP_SYS_ADMIN/unshare)
    # must not be reported as usable.
    if docker run --rm hello-world >/dev/null 2>&1; then
        docker_ok=1
    fi
fi
if [ "$docker_ok" -eq 1 ]; then
    echo "    docker available; full stack via: cd vendor/aisoc && make up"
    echo "    (not started by bringup -- the evidence path above is already green)"
else
    echo "    docker unavailable or unable to run containers -> stack demo honestly SKIPPED (no silent failure)."
    echo "    Every artifact this repo grades on (rules/replay/harness/tests/ledger) ran above."
fi

echo
echo "BRINGUP GREEN: compile, replay, harness, OOD suite, Sysmon triage, all tests, ledger exit 0."
