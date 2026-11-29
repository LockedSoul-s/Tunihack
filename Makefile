# Sysmon agentic-triage layer on top of the vendored AiSOC stack.
#   make stack-up      containerized stack + our ruleset overlay   (needs Docker)
#   make stack-feed    push sample Sysmon events into the stack     (needs the stack up)
#   make triage        offline: events -> engine -> swarm -> debate -> verdict (no Docker)
#   make test          offline tests + checks                        (no Docker)
PY ?= python3
.PHONY: deps test triage stack-up stack-feed stack-down stack-status

deps:               ## the two runtime deps of the offline path
	$(PY) -m pip install -r requirements.txt

test:               ## everything that can run without Docker
	bash scripts/verify.sh

triage:             ## sample Sysmon events through the offline pipeline
	$(PY) services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl

stack-up:
	bash scripts/stack.sh up

stack-feed:
	bash scripts/stack.sh feed

stack-down:
	bash scripts/stack.sh down

stack-status:
	bash scripts/stack.sh status
