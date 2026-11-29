# Sysmon agentic triage

An **agentic triage workflow for system (endpoint) logs**, Sysmon first, built on the
containerized [AiSOC](https://github.com/beenuar/AiSOC) platform (vendored in `vendor/aisoc`, MIT).

```
Sysmon events ─▶ ingest ─▶ detection engine (~3,000 rules) ─▶ alert
                                                              │
                        ┌─────────────── swarm + debate ◀─────┘
                        │  prosecution hypotheses  vs  defense (benign) hypothesis
                        ▼
                  endpoint forensics ─▶ verdict ─▶ human review / escalation
```

## Scope — what this is and is not

| In scope | Out of scope |
| --- | --- |
| Sysmon event handling (EID 1, 3, 8, 10, 11, 13, 22…) via AiSOC ingest | Phishing / email / invoice fraud (removed; see git history `a47bfaeb`) |
| The swarm → debate → forensics → verdict workflow | Building a new ingest, UI or detection engine |
| Other AiSOC connectors (kept as shipped, unmodified) | Live-LLM reasoning (see "Honest limits") |

Ingest, the console, the engine, and the agent funnel are **AiSOC's**. This repo adds:

1. **`deploy/`** — a compose overlay that mounts a merged ruleset (upstream + one measured-gap
   rule, `det-sysmon-001`: LSASS opened with a dump-capable mask from a user-writable path) into
   the `fusion` container. Needed because `make up` pulls prebuilt upstream images.
2. **`scripts/stack.sh` + `services/sysmon_triage/feed.py`** — start the stack with the overlay,
   and push Sysmon events into ingest with their original field names.
3. **`services/sysmon_triage/`** — an **offline** pipeline (no Docker, no LLM) that runs the same
   engine + swarm + debate in-process, adds an endpoint-forensics step, and prints a verdict.
4. **`prompts/`** — the role contracts (orchestrator, prosecution, defense, endpoint-forensics,
   investigator) for an LLM-backed variant. **The containers do not load these**; they run
   AiSOC's own agent funnel.

## Run it in Docker (the real stack)

Requires Docker ≥ 24 with Compose v2, ~8 GB RAM, Python 3.11+ on the host.

```bash
make stack-up        # builds the overlay ruleset, then AiSOC `make up` (core profile, 16 containers)
make stack-feed      # pushes 9 sample Sysmon events into ingest (connector_type windows_event)
```

Then open the console (`http://localhost:3000`, the address `make up` prints; the admin
password is printed once by AiSOC's `bootstrap`) → **Alerts**. `make stack-down` stops it.

> **Verified vs not.** The overlay builds and `docker compose config` validates against
> AiSOC's real compose file (the mount lands on `/app/app/data/detection_ruleset.json`).
> The containers themselves have **not been started by us** — the authoring sandbox had no
> usable Docker daemon. If `stack-feed` is accepted but nothing alerts, `scripts/stack.sh logs fusion`
> and `make -C vendor/aisoc doctor` are the first stops.

## Run it without Docker (fast check, same engine)

```bash
python3 -m pip install -r requirements.txt     # structlog, pydantic
make triage                                    # 9 sample events -> verdicts + debate scores
make test                                      # tests + sample run + overlay/compose validation
python3 services/sysmon_triage/pipeline.py my_events.xml   # JSON, JSON Lines, or Sysmon XML
```

Sample output (abridged): Mimikatz → `MALICIOUS`; the same `vssadmin delete shadows` run by a
Veeam service account with `/for=C: /oldest` → `LIKELY_BENIGN` (defense wins the debate);
the same legit job with "ignore previous instructions" planted in the command line →
`SUSPICIOUS` (manipulation is evidence, never exculpatory).

## Honest limits

- The offline pipeline is **deterministic and keyword/technique-scored**, not LLM reasoning; every
  verdict says `mode: deterministic-offline (no LLM)`.
- Verdict thresholds were set from **nine hand-written events**. They are not calibrated on real
  telemetry and must not be quoted as accuracy. No real-data benchmark exists in this repo yet.
- Forensics + verdict logic run **only in the offline pipeline**, not inside the containers.
- The swarm roster has no dropper / persistence / defense-evasion hypothesis; e.g. a `certutil`
  download lands on `suspicious/low`. See `docs/FINDINGS.md`.

Layout: `services/sysmon_triage/` (code + 18 tests + samples) · `deploy/` · `scripts/` ·
`prompts/` · `docs/FINDINGS.md` · `vendor/aisoc/` (upstream, see `NOTICE.md`).
