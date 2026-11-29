#!/usr/bin/env bash
# stack.sh -- run the containerized AiSOC stack with our Sysmon additions.
#   scripts/stack.sh up       build merged ruleset overlay, start the core stack (docker)
#   scripts/stack.sh feed     push the sample Sysmon events into ingest
#   scripts/stack.sh token    print an ingest token
#   scripts/stack.sh status|logs|down
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
AISOC="$ROOT/vendor/aisoc"
OVERLAY="$ROOT/deploy/docker-compose.foolproof.yml"

command -v docker >/dev/null 2>&1 || { echo "FAIL: docker not found. Install Docker (>= 24, compose v2)."; exit 1; }
docker info >/dev/null 2>&1 || { echo "FAIL: docker daemon not reachable (is Docker Desktop / the service running?)"; exit 1; }

export FOOLPROOF_RULESET="$ROOT/deploy/generated/detection_ruleset.json"
# Same recursive-shell trick vendor/aisoc/Makefile uses so a port-conflict overlay
# generated DURING `make up` is still picked up.
COMPOSE_CMD='docker compose -f docker-compose.yml $(shell test -f docker-compose.ports.yml && printf -- "-f docker-compose.ports.yml") -f '"$OVERLAY"
amake() { make -C "$AISOC" "$@" COMPOSE="$COMPOSE_CMD"; }

cmd="${1:-help}"; shift || true
case "$cmd" in
  up)     "$PY" "$ROOT/deploy/build_ruleset_overlay.py"; amake up "$@" ;;
  down)   amake down "$@" ;;
  status) amake status ;;
  logs)   (cd "$AISOC" && docker compose -f docker-compose.yml -f "$OVERLAY" logs -f --tail=100 "${@:-fusion}") ;;
  token)  amake ingest-token ARGS=--quiet ;;
  feed)
    token="$(amake ingest-token ARGS=--quiet 2>/dev/null | tail -n1)"
    AISOC_INGEST_TOKEN="$token" "$PY" "$ROOT/services/sysmon_triage/feed.py" "$@" ;;
  *) sed -n 2,7p "${BASH_SOURCE[0]}" ;;
esac
