#!/usr/bin/env bash
# verify.sh -- everything that can be proven without Docker. Exit 0 = green.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; cd "$ROOT"
PY="${PYTHON:-python3}"
step() { echo "==> $*"; }
fail() { echo "FAIL: $*"; exit 1; }

step "python >= 3.11 and runtime deps"
"$PY" -c "import sys; assert sys.version_info >= (3, 11), sys.version" || fail "python 3.11+ required"
"$PY" -c "import structlog, pydantic" 2>/dev/null || fail "missing deps. Run: $PY -m pip install -r requirements.txt  (or use a venv)"

step "vendored engine + swarm present"
[ -f vendor/aisoc/services/fusion/app/data/detection_ruleset.json ] || fail "vendor/aisoc missing"

step "Sysmon triage tests"
"$PY" services/sysmon_triage/tests/test_sysmon_triage.py

step "LLM debate + forensics: guardrail tests (scripted fake model, no network)"
"$PY" services/sysmon_triage/tests/test_llm_agents.py

step "sample events: engine -> swarm -> debate -> verdict"
"$PY" services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl

step "container overlay: merged ruleset + compose config"
"$PY" deploy/build_ruleset_overlay.py
if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  FOOLPROOF_RULESET="$ROOT/deploy/generated/detection_ruleset.json" \
    docker compose -f vendor/aisoc/docker-compose.yml -f deploy/docker-compose.foolproof.yml config -q \
    && echo "    compose config valid"
else
  echo "    docker compose not installed: overlay config validation SKIPPED"
fi

echo; echo "VERIFY GREEN"
