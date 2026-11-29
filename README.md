# Foolproof: agentic triage for endpoint logs

An **agentic triage workflow for system (endpoint) logs**, Sysmon first, built on the containerized
[AiSOC](https://github.com/beenuar/AiSOC) platform (vendored in `vendor/aisoc`, MIT) and re-skinned as
**Foolproof**: *beyond the gray fog, nothing stays hidden.*

```
Sysmon events ─▶ ingest ─▶ detection engine (~3,000 rules) ─▶ alert
                                                              │
                        ┌─────────────── swarm + debate ◀─────┘
                        │  prosecution hypotheses  vs  defense (benign) hypothesis
                        ▼
                  endpoint forensics ─▶ verdict ─▶ human review / escalation
```

## Scope: what this is and is not

| In scope | Out of scope |
| --- | --- |
| Sysmon event handling (EID 1, 3, 8, 10, 11, 13, 22…) via AiSOC ingest | Phishing / email / invoice fraud (removed; see git history `a47bfaeb`) |
| The swarm → debate → forensics → verdict workflow, deterministic by default | Building a new ingest or detection engine |
| An **experimental, opt-in** LLM-backed debate and forensics layer (see below) | Letting a small model decide verdicts (it is advisory until validated) |
| The Foolproof console theme on top of AiSOC's UI | Honeytokens, purple-team and ChatOps bots (pruned; see `NOTICE.md`) |

Ingest, the console, the engine, and AiSOC's own agent funnel are **AiSOC's**. This repo adds:

1. **`deploy/`**: a compose overlay that mounts a merged ruleset (upstream + one measured-gap rule,
   `det-sysmon-001`: LSASS opened with a dump-capable mask from a user-writable path) into the `fusion`
   container. Needed because `make up` pulls prebuilt upstream images.
2. **`scripts/stack.sh`, `services/sysmon_triage/feed.py`, `publish.py`**: start the stack with the overlay,
   push Sysmon events into ingest with their original field names, and post our debate + forensics
   reasoning onto AiSOC cases as short notes.
3. **`services/sysmon_triage/`**: the triage pipeline: engine → swarm → debate → heuristic forensics →
   verdict. Offline and deterministic by default; `--llm` adds the LLM layer.
4. **`prompts/`**: the role contracts (orchestrator, prosecution, defense, endpoint-forensics,
   investigator). The LLM layer loads the first-line specialists; AiSOC's containers do **not** load them.
5. **The Foolproof console theme**: `vendor/aisoc/apps/web/src/styles/foolproof.css`,
   `components/foolproof/`, `public/foolproof/` (see "The console").

## Quick start

**No Docker (fast check, same engine).** Python 3.11+:

```bash
python3 -m pip install -r requirements.txt     # structlog, pydantic
make test                                      # 46 python tests + sample run + overlay/compose validation
make triage                                    # 9 sample Sysmon events -> verdicts + debate scores
python3 services/sysmon_triage/pipeline.py my_events.xml   # JSON, JSON Lines, or Sysmon XML
```

**The real stack (Docker ≥ 24 with Compose v2, ~10 GB RAM for Docker, ~10 GB disk):**

```bash
bash scripts/stack.sh up UP_FLAGS=--build   # --build is REQUIRED to see the Foolproof UI (see below)
bash scripts/stack.sh feed                  # 9 sample Sysmon events -> ingest (connector_type windows_event)
bash scripts/stack.sh publish               # our debate + forensics -> AiSOC case notes
bash scripts/stack.sh down
```

Open the console at `http://localhost:3000`; the admin password is printed **once** at the end of `up`.
On Windows use WSL2 with Docker Desktop's WSL integration and keep the project inside the WSL filesystem.
Full steps, GPU and Tailscale notes: **`docs/LOCAL-RUN.md`**.

> **Why `--build`.** `make up` pulls prebuilt upstream images, so the pulled `aisoc-web` image still has the
> original console. Building the web image from this tree is what puts the Foolproof UI (and the removal of
> the pruned tabs) into your containers. Our ruleset overlay does *not* need a build: it is a bind mount.

> **Verified vs not.** Booted and tested end to end in a Linux sandbox (Docker 29): all 16 containers start,
> `feed` is accepted by ingest (9/9), alerts and cases appear in the console, and **`det-sysmon-001` fires
> inside the `fusion` container**. Ingest raises a generic alert for *every* `windows_event` event (a Notepad
> launch included) and rule hits add named alerts on top, so the console alone will not look "quiet".
> **Not verified:** AiSOC's own in-container LLM triage, `publish --llm` live, any GPU path, real-telemetry
> accuracy. A Docker *web image rebuild* could not be done in the sandbox (containers don't trust its proxy CA);
> the same source was built and served on the host with `next build`.
>
> **Hosts without kernel IPv6** (some minimal VMs/sandboxes, not Docker Desktop, not typical Linux): upstream's
> port probe and the `api`/`agents`/`connectors`/`realtime` services hardcode IPv6 `::` binds and fail. Use
> `NO_IPV6=1 bash scripts/stack.sh up`. You should not need it. Troubleshooting:
> `bash scripts/stack.sh logs fusion`, `make -C vendor/aisoc doctor`.

## The LLM layer (experimental, opt-in)

```bash
ollama pull llama3.2:3b-instruct-q4_K_M      # or any model; the AiSOC stack's Ollama also works
python3 services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl --llm
bash scripts/stack.sh publish --llm
# FOOLPROOF_LLM_URL (default http://localhost:11434), FOOLPROOF_LLM_MODEL, FOOLPROOF_LLM_API=ollama|openai,
# FOOLPROOF_LLM_API_KEY. `openai` mode works with LiteLLM, vLLM or a hosted provider.
```

Prosecution, defense and endpoint-forensics run **concurrently** on the role prompts. The model is treated as
an **untrusted analyst, not the judge**; the guardrails are in `agents.py` and are mutation-tested:

- every claim must **quote** a verbatim substring of the event field it cites, otherwise it is dropped and the
  specialist's score is capped;
- only a verified quote from a field the attacker does not control like a command line (parent image,
  user…) can clear a high-severity hit;
- the decision matrix runs **in code**; the deterministic floor always runs first;
- the model may **raise or corroborate** the floor but may **not lower it** without a verified defense anchor,
  and with nothing grounded it **abstains**; a degraded specialist caps LLM-driven escalation.

**Honest result.** Three live runs against `llama3.2:3b` (4 CPU cores, 105 to 213 s per event) found and fixed
four real defects, and ended here: attacks stayed malicious/suspicious *only because the floor already
decided them*, and the legitimate Veeam job was **falsely raised** from `likely_benign` to `suspicious`.
Grounding proves a quote exists, not that it supports the claim. **Treat LLM output as advisory** and do not
let a 3B model set verdicts. Details and the model search (no trustworthy ~3B defensive-cyber model exists;
the smallest are 8B) are in `docs/FINDINGS.md`.

## The console

The Foolproof theme is **additive and dependency-free** (no new npm packages, no lockfile change). It
leans on two facts: Tailwind v4 emits colours as CSS variables, and AiSOC already centralises its tokens.

- **Palette.** Void-violet surfaces and antique-gold accent: one stylesheet remaps the `blue-*` ramp and the
  tokens. Severity colours are untouched: the 35 style lines that encode *low/info* as blue were moved to the
  `sky` ramp so **Low stays blue** and never blurs into Medium's yellow.
- **Background.** Raw WebGL gray fog plus a perspective dust field reacting to pointer and scroll. A CSS
  gradient is always underneath; reduced-motion gets one still frame; it pauses when hidden and sheds quality
  when frames are slow.
- **The Fool.** The login shows a tarot card sliced into six depth layers (a shadow box: a fixed frame in
  front, scene layers moving by depth behind it) that also tilts in CSS 3D and sways when idle. If an image
  fails to load it falls back to a drawn SVG Fool (`variant="vector"`).
- **Scroll.** A Sequence 9→0 rail climbs as you read; sections rise into view where the browser supports
  scroll-driven animation.
- **Revert.** Remove `import '@/styles/foolproof.css'` from `app/layout.tsx` to drop the theme.

Verified: type-check clean, **1,413 web tests passing**, and the login/alerts/dashboard checked in a real
browser at 1440×900, 1920×1080, 1366×768 and 390×844 with 0 JS errors. The card artwork's licence is **not**
verified: see `NOTICE.md`.

## Honest limits

- Verdict thresholds were set from **nine hand-written events**: not calibrated on real telemetry; do not
  quote them as accuracy. No real-data benchmark exists in this repo yet.
- The default pipeline is deterministic and keyword/technique-scored; every verdict states its `mode`.
- Forensics and verdict logic run in our pipeline, **not inside AiSOC's containers**. AiSOC's swarm/debate code
  is a library that its live agents service never calls, so we surface ours as case notes.
- The swarm roster has no dropper / persistence / defense-evasion hypothesis; e.g. a `certutil` download lands
  on `suspicious/low`.
- Pruned and renamed UI work is tracked in `NOTICE.md`; the next phase (removing five more tabs and renaming
  the remaining labels) is not done yet.

Layout: `services/sysmon_triage/` (code, 46 tests, samples) · `deploy/` · `scripts/` · `prompts/` ·
`tools/slice_card/` (card slicing) · `docs/` (`HANDOFF.md`: **start here to continue the work**, `FINDINGS.md`,
`LOCAL-RUN.md`) · `AGENTS.md` · `vendor/aisoc/` (upstream, modified as listed in `NOTICE.md`).
