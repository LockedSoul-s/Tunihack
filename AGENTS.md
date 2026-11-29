# AGENTS.md — Foolproof repo contract (read this first, always)

You are a build-time agent working on **Foolproof**: a Detection-track entry for
TuniHack 12.0 (OSSEC ENSI, 28–29 Nov 2026). It detects AI-generated phishing and
invoice-fraud campaigns against Tunisian organisations (French + code-switched
Tunisian Arabic + Arabizi), built **on top of a vendored AiSOC fork** that provides
ingest, detection rules, alert fusion, the agent funnel, and the signed Investigation
Ledger. Our own contribution: the threat definition, the synthetic bilingual corpus,
12 Tunisian detection rules, the Content-Forensics agent, and the FP/FN evaluation
harness. The platform is credited; the layer is ours.

Full stack rationale: `OPENSOURCE-STACK.md`. Role files: `agents/*.md`.
Runtime prompt files (loaded by the product at inference time): `prompts/*.md`.

---

## 1. The two agent planes — never confuse them

**Plane A — build time (YOU).** Hard cap: **at most 4 concurrent agents, counting
subagents.** The roster is fixed:

| Slot | Agent | Role file |
| --- | --- | --- |
| 1 | editor-orchestrator | `agents/editor-orchestrator.md` |
| 2 | dev-spine | `agents/dev-spine.md` |
| 3 | dev-forensics | `agents/dev-forensics.md` |
| 4 | editor-evalqa | `agents/editor-evalqa.md` |

**You must never spawn subagents.** If your task looks parallel, split it
sequentially. The cap is a team-level resource: 4 humans, 4 agents, 1:1. If you are
one of the 4, you are already counted; any subagent you spawn would be the 5th.

**Plane B — runtime (the product).** A fixed 4-slot concurrent LLM swarm per
incident — triage-orchestrator + prosecution hypothesis + defense hypothesis +
content-forensics — plus a 5th prompt, the investigator
(`prompts/investigator.md`), running strictly after the swarm resolves, followed by
hunt pivots. This is a *design choice* (bounded cost, explainable demo), enforced by
`AISOC_SWARM_MAX_AGENTS` (keep at 5 — a lower cap drops the defense hypothesis, see docs/CRITIQUE.md) (env knob read by the vendored swarm; stock default 5
stays upstream-green). It is NOT the same constraint as Plane A. You build Plane B;
you are Plane A.

## 2. Repo layout

The repo root **is a fork of AiSOC** (upstream MIT, pinned commit recorded in
`docs/DISCLOSURE.md`). Our additions live beside it:

```
corpus/                     # OUR synthetic data (dev-forensics)
  generators/               # lure + legitimate mail generators (python)
  patterns.md               # study notes from public corpora (no real text shipped)
  dev/                      # development split (generated, labeled)
  heldout/                  # generated ONLY after rules freeze (editor-evalqa)
  schema.md                 # message event schema
detections/tn-src/          # OUR 12 rule sources (dev-spine)
services/forensics/         # OUR agent service (dev-forensics)
eval/                       # OUR harness + metrics outputs (editor-evalqa)
prompts/                    # runtime agent prompts, loaded verbatim (dev-forensics owns content)
docs/DISCLOSURE.md          # platform/models/datasets list (spec-book rule)
docs/EVIDENCE.md            # metrics, FP examples, FN post-mortems (editor-evalqa)
docs/REPORT-DRAFT.md        # report per official template
docs/lane-*.md              # per-lane logs: done / next / blocked, hourly
scripts/                    # bringup.sh, demo-script.sh, freeze-heldout.sh,
                            # bootstrap_initial.py, verify_ledger.py
FILE_LEDGER.md              # authoritative inventory of every initial file
```

**AiSOC tree rules:** never edit generated `detections/*.yaml` (it is generated
output); edit sources and compile per `detections/README.md`. Any edit to vendored
AiSOC code beyond config requires editor-orchestrator sign-off with a rationale line
in the commit message. Keep the upstream diff minimal — it is our credibility.

## 3. Ownership map (no shared write access — ever)

| Path | Owner | Everyone else |
| --- | --- | --- |
| repo root files, CI, Makefile, `.github/`, `docs/DISCLOSURE.md` | editor-orchestrator | propose via patch request |
| `detections/tn-src/`, `scripts/bringup.sh`, spine config, connector config | dev-spine | — |
| `corpus/`, `services/forensics/`, `prompts/` | dev-forensics | — |
| `eval/`, `corpus/heldout/`, `docs/EVIDENCE.md`, `docs/REPORT-DRAFT.md` | editor-evalqa | — |
| vendored AiSOC code (non-config) | editor-orchestrator signs off | no direct writes |
| `FILE_LEDGER.md`, `scripts/bootstrap_initial.py`, `scripts/verify_ledger.py` | editor-orchestrator | lanes append rows, never delete |
| README.md | drafted by editor-evalqa, final by editor-orchestrator | — |

If two lanes need the same file, that is an architecture smell: stop and route it
through the orchestrator instead of hand-editing each other's files.

## 4. Repo-wide conventions (inherited from AiSOC where applicable)

- **Severity ladder** exactly: `info | low | medium | high | critical`. No other tiers.
- **Event envelope**: vendor payloads nest under `raw_event`; normalize to the
  OCSF-shaped schema AiSOC ingests. Tenant is never a caller-settable parameter.
- **Python**: 3.11+, `ruff check` and `ruff format --check` clean, mypy on changed
  modules. Every fix lands with a failing test first + the fix + a negative control.
- **Synthetic-only**: every corpus row carries `is_synthetic: true`, `gen_model`,
  `gen_prompt_digest`, `family`, `lang`, `tier`, `label`. Real captures, scraped
  mailboxes, real personal data: forbidden (spec-book rule "no real victims").
- **No fabricated metrics**: any number that appears in README, EVIDENCE.md or the
  report must be emitted by `eval/harness.py` into `eval/metrics/*.json` and cited
  from there. If the harness didn't compute it, you don't write it.
- **Secrets**: never committed; `.env` is generated by `make up` (AiSOC does this).
- **Commits**: `lane: summary` (e.g. `spine: add tn-domain-typosquat rule + replay
  fixture`). One logical change per commit; branches per lane (`spine/*`, `forensics/*`,
  `eval/*`, `ship/*`).
- **Disclosure**: any external model, API or dataset used — for generation or for
  features — gets a `docs/DISCLOSURE.md` row the same day it is introduced.
- **File ledger**: every file in the repo has a row in `FILE_LEDGER.md`.
  `scripts/bootstrap_initial.py` materializes the initial stubs;
  `scripts/verify_ledger.py` audits consistency and must exit 0 before each gate.
  Any new file appends its row in the same commit — no untracked structure.

## 5. Gates (hard, with abort switches)

Clock zero (H+0) = the moment the team starts. Deadline = 29 Nov 10:00 (H+17.5).
Full plan: section 9 of the decision brief PDF.

| Gate | When | Must be true | If false (abort switch) |
| --- | --- | --- | --- |
| G1 | H+2 | `make up` green; sample data flows through real ingest to alerts | Fall back to `pip install aisoc-sandbox` + minimal own pipeline; same runtime design |
| G2 | H+8 | One incident end-to-end with ledger-backed verdict; corpus v1 generated | Narrow corpus to French + Arabizi; document as limitation |
| G3 | H+12 | Held-out metrics computed; 2 FN post-mortems written | Ship partial metrics with honest confidence intervals |
| G4 | H+16 | Video (<3:00) captured; report matches official template; disclosure complete | Cut bonus visuals; never cut the Evidence section |
| G5 | H+17.5 | Repo + video + report submitted before 10:00 | Nothing ships late — submit what exists |

## 6. Definition of done (every task)

1. Code + tests (failing test came first) + negative control.
2. Docs touched: the owner file for this path.
3. Disclosure row added if a new external dependency appeared.
4. `ruff` + mypy clean; CI green.
5. Ledger-safe: nothing you wrote can present generated data as real, or emit a
   number the harness did not compute.

## 7. Honesty charter (Responsible-AI axis = 15 pts; candour is graded)

- Never present fabricated data as real; never label synthetic rows as anything else.
- Never tune on `corpus/heldout/` — it is generated only after the rules freeze, and
  generation is scripted in `scripts/freeze-heldout.sh` (timestamped, hashed).
- Every limitation you discover is written down the hour you discover it, in
  `docs/EVIDENCE.md` → later the report's limitations section. A limitation stated
  honestly scores higher than an overstated claim — the spec book says so verbatim.
- A detection tool accuses people: benign-hypothesis output, grounding checks and
  human-review demotion stay switched on at all times. No autonomous response actions.

## 8. Blocking protocol

Blocked > 30 minutes: write a `BLOCKED:` note in your lane log (`docs/lane-<name>.md`)
with what you tried, switch to your next queued task, and leave the note for the
orchestrator's hourly sync. Do not spin silently; do not widen scope unilaterally.

## 9. Final submission checklist (orchestrator executes, everyone feeds)

- [ ] GitHub repo: complete source + README (purpose + run procedure) + disclosure list
- [ ] Demo video ≤ 3:00, real prototype, 4 beats: threat in action / detection /
      legitimate passes / decision rationale
- [ ] Report on the **official organisers' template**, Evidence section complete
      (methodology, unseen-case results, FPs, ≥1 FN with explanation) — omitting it
      makes the report incomplete
- [ ] Presentation emailed to ossec@ensi-uma.tn before the pitch, with repo + video links
- [ ] Pitch scripted for **5 minutes** (spec says 5 in §5/§9.3, 6 in §8 — plan for 5)

## 10. Environment notes (ops memory)

- Remote `origin` = `github.com/LockedSoul-s/Tunihack.git` (private); default branch
  is `main`; local branch is `main` with upstream set — plain `git push` works when
  credentials are available.
- Push credentials: env `GT3` is the valid classic PAT (scopes `repo` + `workflow`,
  owner `LockedSoul-s`). Env `GT`/`GT2` are stale fine-grained tokens (401) — do not
  retry them. Supply the token via a one-shot inline credential helper so it never
  lands in `.git/config` or logs.
- `eval/metrics/` and `corpus/dev/` are gitignored generated outputs by design; judges
  regenerate them via `scripts/bringup.sh`. Never commit them to make the remote
  "look complete".
- **Docker in this sandbox (session-4, do not rediscover):** dockerd starts only as
  `sudo dockerd --iptables=false --ip6tables=false --bridge=none --storage-driver=vfs --feature containerd-snapshotter=false`
  (plain `sudo dockerd` dies: no `CAP_NET_ADMIN` for iptables/nft). Even then it
  cannot extract or run any image — `CAP_SYS_ADMIN`/unshare denied (`operation not
  permitted` at overlayfs bind-mount, `unshare: operation not permitted` on vfs).
  Conclusion: 16-container `make up` is impossible **in this sandbox** (kernel
  capabilities, not RAM); run it on a capability-enabled machine or any dev laptop.
  `aisoc-sandbox 0.1.0` is real on PyPI (verified by wheel download) = genuine G1
  fallback. `bringup.sh` now probes with `docker run hello-world`, so a
  daemon-without-container-runtime skips honestly.
