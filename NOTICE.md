# NOTICE

This project builds on **AiSOC** (https://github.com/beenuar/AiSOC), MIT License, vendored in
`vendor/aisoc/`. The vendored tree is the upstream snapshot at commit `88764b2` with exactly
one modification:

- `vendor/aisoc/services/agents/app/swarm/swarm.py` — an `AISOC_SWARM_MAX_AGENTS` environment
  knob for the default fan-out (stock default 5 unchanged when unset). Leave it unset or at 5:
  a lower value drops the benign (defense) hypothesis (see `docs/FINDINGS.md`).

Imported Sigma rules inside AiSOC are under the Detection Rule License (DRL 1.1); their
attribution requirements are handled by AiSOC's engine. Our additions (`services/`, `deploy/`,
`scripts/`, `prompts/`, `docs/`) are released under the MIT License (see `LICENSE`).
