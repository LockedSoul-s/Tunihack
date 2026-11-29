# Foolproof -- root Makefile (owner: editor-orchestrator)
# Needs Python 3.11+ and `pip install -r requirements.txt` (structlog, pydantic); no docker.
# `make up` (full vendored AiSOC stack) is optional and needs docker.

.PHONY: bringup demo verify-ledger bootstrap up deps triage

deps:              ## install the two runtime deps
	python3 -m pip install -r requirements.txt

triage:            ## run the Sysmon sample events through engine->swarm->debate
	python3 services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl

bringup:            ## clone -> green evidence, one command
	bash scripts/bringup.sh

demo:               ## deterministic 4-beat demo (add VIDEO=1 for the runbook)
	bash scripts/demo-script.sh $(if $(VIDEO),--video,)

verify-ledger:      ## FILE_LEDGER.md consistency + untracked-file audit
	python3 scripts/verify_ledger.py

bootstrap:          ## materialize initial bundle stubs (first-run helper)
	python3 scripts/bootstrap_initial.py

up:                 ## OPTIONAL full vendored stack (docker required)
	cd vendor/aisoc && make up
