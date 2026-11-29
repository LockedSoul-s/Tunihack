# NOTICE

This project builds on **AiSOC** (https://github.com/beenuar/AiSOC), MIT License, vendored in
`vendor/aisoc/`. The vendored tree is the upstream snapshot at commit `88764b2` with these
modifications (everything else is byte-identical to upstream):

**Modified**
- `services/agents/app/swarm/swarm.py`: an `AISOC_SWARM_MAX_AGENTS` environment knob for the default
  fan-out (stock default 5 unchanged when unset). Leave it unset or at 5: a lower value drops the
  benign (defense) hypothesis (see `docs/FINDINGS.md`).

**Pruned** (out of scope: this project is defensive triage of endpoint logs, not deception, adversary
emulation or ChatOps). Each was an optional compose-profile service (`extras` / `chatops`) that
nothing depended on:
- `services/honeytokens`, `services/purple-team`, `services/slack-bot`, `services/teams-bot`, and
  their service blocks in `docker-compose.yml` / `docker-compose.prod.yml`.
- Console pages `/honeytokens` and `/purple-team`, their sidebar entries, top-bar titles, sitemap
  line and `next.config.js` rewrites.
- **Deliberately left in place:** the api/agents ChatOps approval-delivery code (inert while
  `AISOC_SLACK_BOT_URL` / `AISOC_TEAMS_BOT_URL` are empty, as they are by default), database
  migrations, the ingest `honeytoken` event class, generated connector-type data, Helm charts,
  upstream CI workflows and docs. Touching migrations or shared code risks breaking upgrades for
  no benefit. Upstream's own parity/drift gates (compose vs Helm, nav tests) are not run here
  and would flag these removals.
- A pulled `ghcr.io/beenuar/aisoc-web` image still contains the removed tabs. The source change
  takes effect only when the web image is rebuilt from this tree (`make stack-up UP_FLAGS=--build`).

Imported Sigma rules inside AiSOC are under the Detection Rule License (DRL 1.1); their
attribution requirements are handled by AiSOC's engine. Our additions (`services/`, `deploy/`,
`scripts/`, `prompts/`, `docs/`) are released under the MIT License (see `LICENSE`).
