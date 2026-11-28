# Foolproof -- root Makefile (owner: editor-orchestrator)
# The evidence path needs only Python 3.11+ stdlib plus the vendored
# platform's two declared deps (structlog, pydantic); no docker required.
# `make up` (full vendored AiSOC stack) is optional and needs docker.

.PHONY: bringup demo verify-ledger bootstrap up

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
