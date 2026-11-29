#!/usr/bin/env bash
# stack.sh -- run the containerized AiSOC stack with our Sysmon additions.
#   scripts/stack.sh up       build merged ruleset overlay, start the core stack (docker)
#   scripts/stack.sh feed     push the sample Sysmon events into ingest
#   scripts/stack.sh publish  run our triage on the samples; post debate+forensics as case notes
#   scripts/stack.sh token    print an ingest token
#   scripts/stack.sh status|logs|down
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${PYTHON:-python3}"
AISOC="$ROOT/vendor/aisoc"
OVERLAY="$ROOT/deploy/docker-compose.foolproof.yml"

command -v docker >/dev/null 2>&1 || { echo "FAIL: docker not found. Install Docker (>= 24, compose v2)."; exit 1; }
docker info >/dev/null 2>&1 || { echo "FAIL: docker daemon not reachable (is Docker Desktop / the service running?)"; exit 1; }

# vendor/aisoc sits INSIDE our git repo, so its scripts' `git rev-parse --show-toplevel`
# would resolve to OUR root and look for .env/.env.example there. Point them home.
export AISOC_REPO_ROOT="$AISOC"
export FOOLPROOF_RULESET="$ROOT/deploy/generated/detection_ruleset.json"
export FOOLPROOF_GENERATED="$ROOT/deploy/generated"
# NO_IPV6=1: host kernel has no IPv6 -> api/agents/realtime would crash-loop on their '::' bind.
EXTRA=""
if [ "${NO_IPV6:-0}" = "1" ]; then
  "$PY" "$ROOT/deploy/build_no_ipv6_patches.py"
  EXTRA=" -f $ROOT/deploy/docker-compose.no-ipv6.yml"
  SKIP_PORT_CHECK=1
fi
# Same recursive-shell trick vendor/aisoc/Makefile uses so a port-conflict overlay
# generated DURING `make up` is still picked up.
COMPOSE_CMD='docker compose -f docker-compose.yml $(shell test -f docker-compose.ports.yml && printf -- "-f docker-compose.ports.yml") -f '"$OVERLAY$EXTRA"
# SKIP_PORT_CHECK=1: for hosts whose kernel has no IPv6. Upstream's port probe treats the
# EAFNOSUPPORT from creating an AF_INET6 socket as "port held", so it concludes every port
# is taken and `make up` aborts. Only the conflict *auto-remap* is skipped; compose still
# fails loudly on a real conflict.
SKIP=""; [ "${SKIP_PORT_CHECK:-0}" = "1" ] && SKIP="-o _ports"
amake() { make -C "$AISOC" $SKIP "$@" COMPOSE="$COMPOSE_CMD"; }

cmd="${1:-help}"; shift || true
case "$cmd" in
  up)     "$PY" "$ROOT/deploy/build_ruleset_overlay.py"; amake up "$@" ;;
  down)   amake down "$@" ;;
  status) amake status ;;
  logs)   (cd "$AISOC" && docker compose -f docker-compose.yml -f "$OVERLAY"$EXTRA logs -f --tail=100 "${@:-fusion}") ;;
  token)  amake --no-print-directory -s ingest-token ARGS=--quiet ;;
  feed)
    # -s/--no-print-directory: make's own "Leaving directory" line must not become the token.
    token="$(amake --no-print-directory -s ingest-token ARGS=--quiet 2>/dev/null | tail -n1)"
    [ -n "$token" ] || { echo "FAIL: could not mint an ingest token (is the stack up? scripts/stack.sh status)"; exit 1; }
    AISOC_INGEST_TOKEN="$token" "$PY" "$ROOT/services/sysmon_triage/feed.py" "$@" ;;
  publish)
    tok="$(amake --no-print-directory -s api-token ARGS=--quiet 2>/dev/null | tail -n1)"
    [ -n "$tok" ] || { echo "FAIL: could not mint an API token (has bootstrap run? scripts/stack.sh status)"; exit 1; }
    AISOC_API_TOKEN="$tok" "$PY" "$ROOT/services/sysmon_triage/publish.py" "$@" ;;
  *) sed -n 2,7p "${BASH_SOURCE[0]}" ;;
esac
