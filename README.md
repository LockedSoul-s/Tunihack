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

> **Verified vs not.** Booted and tested end to end in a Linux sandbox (Docker 29, 15 GB RAM):
> all 16 containers start, `stack-feed` is accepted by ingest (9/9), alerts appear in the console and
> API, and **`det-sysmon-001` fires inside the `fusion` container** (the mounted ruleset works).
> Observed behaviour worth knowing: ingest raises a generic alert for *every* `windows_event`
> event (a Notepad launch included); rule hits add named, higher-severity alerts on top. Separating
> benign from malicious is the triage layer's job, so the console alone will not look "quiet".
> **Not verified:** the agent funnel's LLM triage inside the containers (needs the local model
> pulled) and our offline verdict logic inside them (it runs only in the offline pipeline).
>
> **Hosts without kernel IPv6** (some minimal VMs/sandboxes; not Docker Desktop, not typical Linux):
> upstream's port probe and the `api`/`agents`/`connectors`/`realtime` services hardcode an IPv6 `::`
> bind and fail. Use `NO_IPV6=1 make stack-up` (and `NO_IPV6=1 scripts/stack.sh feed`): it mounts
> IPv4-only entrypoints generated from the vendored sources. You should not need it.
> If something fails: `scripts/stack.sh logs fusion`, `make -C vendor/aisoc doctor`.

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
