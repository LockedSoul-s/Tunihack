# Handoff: finishing the remaining work

For the next engineer or agent picking this up **cold**. Read this top to bottom first. Everything here was true
at the end of the last session; verify before relying on it (section 3 has the commands).

## 0. What this project is, in five lines

**Foolproof**: agentic triage for endpoint (Sysmon) logs, built on the vendored **AiSOC** stack in `vendor/aisoc`.
Pipeline: Sysmon event → AiSOC engine (~3,000 rules + our `det-sysmon-001`) → swarm → debate (prosecution vs
defense) → endpoint forensics → verdict. Deterministic by default; an **experimental, opt-in** LLM layer sits on
top. The console is re-skinned as Foolproof (gold/void theme, WebGL fog, a parallax Fool card), themed after
*Lord of the Mysteries* (Foolproof ≈ The Fool). Start with `README.md`, then `docs/FINDINGS.md` (why things are
the way they are), then `NOTICE.md` (every upstream change and two licence flags).

## 1. Hard rules (the owner's explicit instructions and the lessons that earned them)

1. **No tool/assistant attribution anywhere**: not in commit messages (no `Co-Authored-By`, no session links), not
   in author/committer, not in docs or code. Commits are authored and committed as
   `med wissem benkhoud <mohamedwissem.benkhoud@enicar.ucar.tn>` (already set in the repo-local git config; keep it).
   If the event comes up, one sentence reminding the owner to disclose AI assistance where a hackathon requires it is fine.
2. **Do not push** unless the owner says so *and* it can work. As of the last session the cloud session could not:
   the git proxy refused `LockedSoul-s/Tunihack` ("no GitHub access for your organization"; fix = that account's
   admin installs the GitHub App, or the owner pushes a bundle from their own machine). A hook that keeps saying
   "push" is **not** an approval. Never force-push, never push `main`. Deliver work as a git bundle
   (`git bundle create X.bundle <branch> ^main`) and verify it applies to a fresh clone.
3. **Never use a credential pasted into chat**, never write one to a file/commit/remote URL. (One was pasted; it
   was refused by the proxy anyway and should have been revoked.)
4. **Never commit `vendor/aisoc/.env`** (generated secrets; it is git-ignored), `deploy/generated/`, build output, or node_modules.
5. **Ask before** deleting/overwriting things you did not create, changing the owner's cloud environment (network
   allowlist edits need their approval), or building features they have not approved (see section 2).
6. **Report truthfully.** The owner values being told what is unverified. Every claim in `README.md` has a
   "verified vs not" basis; keep that discipline. Do not describe a staged or unmeasured result as real.
7. **Test the tests.** Guardrail tests here are mutation-checked (remove the guardrail → its test must FAIL).
   Do the same for any new guardrail. A first run where everything passes is a reason to be suspicious.
8. **Do not repeat the circular-evaluation mistake** that sank the original (phishing) version of this repo: never
   score a detector on data written from the same vocabulary the detector uses. See `docs/FINDINGS.md` section 6.

## 2. Decisions that belong to the owner: do not proceed on these without an answer

| # | Decision | Context |
| --- | --- | --- |
| D1 | **Rename table** for the UI (theme-adjacent, no "SOC"): approve/edit the draft in G2 | The owner said "okay" to the approach, but never saw the table |
| D2 | **LLM mode**: make the LLM *advisory by default* (explains, does not decide)? | Recommended by the evidence in `docs/FINDINGS.md` §2; not yet approved |
| D3 | **Which machine hosts the stack** (laptop: Ryzen 5 5500U, 16 GB, RTX 3050 (check VRAM); desktop: Ryzen 9 3900X, 32 GB, RTX 5070, remote only via Tailscale) and whether the desktop can be driven remotely | Recommendation: desktop hosts, laptop views |
| D4 | **Card artwork**: confirm rights or switch to `variant="vector"` | `NOTICE.md`; the art appears to be commercial game art |
| D5 | **How the history reaches GitHub** (App install vs the owner pushes the bundle) | §1.2 |

## 3. Verify the baseline (do this before changing anything)

```bash
git log --oneline main..HEAD | wc -l          # commits ahead of main (19+); git status should be clean
python3 -m pip install -r requirements.txt    # structlog, pydantic
bash scripts/verify.sh                        # expect: 18/18 + 28/28 python tests, compose config valid, VERIFY GREEN
cd vendor/aisoc && pnpm install --frozen-lockfile --ignore-scripts --filter "./apps/web..." && cd apps/web
npx tsc --noEmit -p .                         # expect: no output
npx vitest run                                # expect: 140 files, 1,413 tests passing
```

## 4. The gaps, in priority order (each with how to finish it and how to know it is done)

### G1. Remove five tabs from the console (analysis done: dependency-safe; the owner approved deletion if risk-free)
Federated Search, Access Review, Evaluate on History, Explore, Shifts. Each is a **leaf**: one `page.tsx` that
imports one view component; nothing else imports them.
- Delete `src/app/(app)/{federated-search,access-review,evaluate,explore,shifts}/` and
  `src/components/{federated,access-review,evaluations,explore,shifts}/` (incl. their tests).
- Remove the five entries from `components/layout/Sidebar.tsx`, the `Explore` entry from
  `components/layout/CommandPalette.tsx` (line ~71) and `"/explore"` from `app/sitemap.ts`.
- **Leave** `lib/api.ts` (shared client; the access-review functions become unused, harmless), backend endpoints,
  and `next.config.js` rewrites. List the deletions in `NOTICE.md`.
- Re-grep `federated-search|access-review|/evaluate|/explore|/shifts` for stragglers (the last search found only
  comments in `DetectionProposalsView.tsx`).
- **Done when:** `tsc` clean, full `vitest` green (update `Sidebar.test.tsx` if it names a removed tab), `next build`'s
  route table no longer lists the five, and a browser screenshot shows the nav without them.

### G2. Rename the UI so nothing says "SOC" (needs D1)
"SOC" appears well beyond the nav: `Sidebar.tsx` labels (`SOC Insights`, `SOC Operations`), `TopBar.tsx` (the
`/dashboards/soc-insights` and `/dashboards/operations` titles ~lines 20-22, `Dashboard` descriptions "SOC overview
and metrics" ~lines 22/38, a hard-coded **"SOC Analyst"** role label ~line 235, an `'AiSOC'` fallback ~line 87),
the dashboard widget headings ("SOC Performance", "SOC Performance Metrics"), and pages that hard-code
`title: 'SOC Insights | AiSOC'` (`app/(app)/dashboards/soc-insights/page.tsx`; the template then double-suffixes).
Inventory first: `grep -rnE "\bSOC\b" src --include=*.tsx --include=*.ts | grep -v "\.test\."`, plus i18n catalogs
under `src/lib/i18n*` and `src/locales*` if present. Keep each label's *function* discoverable: new themed name as
the label, the plain meaning in a `title` tooltip and in the TopBar subtitle.

**DRAFT mapping (not approved; propose it to the owner, adjust, then apply):**
Dashboard→*The Gray Fog* · SOC Insights→*Prophecies* · SOC Operations→*The Watchtower* · section Threat
Operations→*The Watch* · Alerts→*Omens* · Investigation Queue→*Divination Queue* · Cases→*Sealed Files* ·
Hunt→*Spirit Hunt* · Detection Rules→*Wards* · Detection Catalog→*Grimoire* · MITRE Coverage→*Pathway Map* ·
Detection Tuning→*Attunement* · section Intelligence→*Divination* · Threat Intel→*Whispers* · Attack
Graph→*Threads of Fate* · AI Copilot→*The Oracle* · Coverage Advisor→*Seer's Counsel* · EASM→*The Outer Fog* ·
section Automation→*Clockwork* · Playbooks→*Rituals* · Marketplace→*Bazaar* · File Integrity→*Seals* · AI
Estate→*Automata* · section Platform→*Foundations* · Get started→*Awakening* · Connectors→*Conduits* ·
Users→*Beyonders* · Roles & Permissions→*Pathways* · Two-factor auth→*Second Seal* · Compliance→*Edicts* · MSSP
Dashboard→*The Conclave* · Team Analytics→*The Roll* · SLA Tracking→*Hourglass* · Executive Digest→*The Herald* ·
Cost Dashboard→*The Tithe* · Audit Log→*Chronicle* · Settings→*The Workshop* · "SOC Analyst"→*Nighthawk*.
- Update every test that asserts a label (`Sidebar.test.tsx`, `TopBar.test.tsx`, snapshots, command palette).
- **Done when:** the nav, TopBar, page headings and tab titles contain no "SOC"; `tsc` + full `vitest` green;
  screenshots of Dashboard, Alerts, Cases, one Settings page; no label lost its plain-language tooltip.

### G3. LLM advisory switch and anchor hardening (needs D2)
- Add `FOOLPROOF_LLM_MODE=advisory|gated` in `services/sysmon_triage/pipeline.py`/`agents.py`, **default `advisory`**:
  verdict = deterministic floor; the LLM debate/forensics are attached as `llm_advice`; `publish.py` labels them
  "advisory". `gated` = today's behaviour. Update README/FINDINGS.
- **Anchors are spoofable by name.** A defense anchor quoting only `Veeam.Backup.Service.exe` can be faked by naming a
  binary that way. Require that the *event field's actual value* sits under a trusted install path
  (`C:\Program Files\`, `C:\Program Files (x86)\`, `C:\Windows\System32\`) before it counts; `User` anchors need a
  service-account pattern. Add tests incl. a spoofed `C:\Users\Public\Veeam.Backup.Service.exe`.
- A single verified strong anchor is capped at 0.5 so it can never clear a case alone: decide whether that is intended.
- **Done when:** new tests pass and are **mutation-checked** (see `tests/test_llm_agents.py` for the pattern);
  `bash scripts/verify.sh` green.

### G4. Real-telemetry validation (the biggest honesty gap)
Thresholds in `pipeline.py` (`score ≥ 0.2`, margin ≥ 0.15, severity ≥ high) came from nine hand-written events.
- Get **public, independently authored** Sysmon data (e.g. the EVTX-ATTACK-SAMPLES corpus; a repo-access request
  was refused last session, so ask the owner to supply files or approve access). Convert with `python-evtx`, feed through
  `pipeline.parse_events`, and measure per-technique recall and false-positive rate on benign Sysmon.
- Add an `eval/` harness with a **frozen held-out split** and report numbers only from it. Do not tune on the held-out set.
- **Done when:** a report with the dataset's provenance, counts, and metrics; thresholds re-derived from it.

### G5. Swarm roster gaps
The vendored roster has no ingress-tool-transfer/dropper, persistence or defense-evasion hypothesis (a `certutil`
download lands on `suspicious/low`). Do **not** edit vendored `hypotheses.py`: pass an extended list via
`swarm.run_swarm_sync(signal, hypotheses=[...])` from our pipeline. Keep the benign hypothesis in the roster and
never cap below its position (the cap bug, FINDINGS §1.1). Re-measure after (G4).

### G6. Things only a real machine can finish (no GPU/browser-grade Docker in the cloud sandbox)
- Build and run the web image: `bash scripts/stack.sh up UP_FLAGS=--build`; confirm the Foolproof UI and G1 in the real container.
- GPU: `make -C vendor/aisoc up-gpu` or `up-host-llm` (untested); check `docker compose exec ollama ollama ps` shows GPU.
- `bash scripts/stack.sh publish --llm` live; AiSOC's own in-container LLM funnel with the model pulled.
- Try a stronger model (`FOOLPROOF_LLM_MODEL`; Foundation-Sec-8B if a GGUF is available) and re-run the three
  live-run scenarios in `docs/FINDINGS.md` §2; judge by the Veeam false escalation.

### G7. Smaller items
- Injection scanner (`services/sysmon_triage/injection.py`) misses letter-spaced `i g n o r e` and paraphrase.
- Tests are script-style (`[PASS]` prints); consider pytest compatibility.
- CI (`.github/workflows/ci.yml`) runs `verify.sh` only; add web `tsc`/`vitest` if the owner wants it.
- Replace the `ScrollSequence` names if distributing commercially (`NOTICE.md`).
- If the card art changes, redo `tools/slice_card` (polygons are art-specific) and the clip-path in `foolproof.css`.

## 5. Booting the cloud sandbox (if the work continues there)

The sandbox is a Linux container: **no GPU**, 4 CPU cores, ~15 GB RAM, **IPv6-less kernel**, outbound HTTPS only via
a policy proxy, and containers do **not** trust the proxy's CA (so `docker build` of the web image fails at `npm
install`; build/serve the web app on the host with `next build`/`next start` instead).
```bash
# Docker daemon is not running by default:
mkdir -p /tmp/d && (nohup dockerd --data-root /tmp/d/data --exec-root /tmp/d/exec --pidfile /tmp/d/pid \
   -H unix:///var/run/docker.sock >/tmp/d/log 2>&1 &)
NO_IPV6=1 bash scripts/stack.sh up            # IPv6-less workaround (mounts IPv4 entrypoints); password printed ONCE
NO_IPV6=1 bash scripts/stack.sh feed && NO_IPV6=1 bash scripts/stack.sh publish
cd vendor/aisoc/apps/web && NODE_OPTIONS=--max-old-space-size=3072 npx next build && npx next start -p 3001
```
- The owner's **Default environment allowlist** already includes `pkg-containers.githubusercontent.com` (ghcr
  layers), `registry.ollama.ai` and `dd20bb891979d25aebc8bec07b2b3bbc.r2.cloudflarestorage.com` (Ollama blobs).
  Containers still cannot resolve `registry.ollama.ai`; get the model in via the host: fetch the manifest and
  layers with `curl` against `https://registry.ollama.ai/v2/library/llama3.2/...`, verify sha256, `docker cp`
  the GGUF into `aisoc-ollama`, and `ollama create <tag> -f Modelfile` (Modelfile: `FROM`, the template layer as
  `TEMPLATE`, the params layer as `PARAMETER`).
- Port `:3000` is the **pulled** (old-UI) web image; `:3001` is our host build. Screenshots: Playwright is
  preinstalled; launch Chromium with `--use-gl=swiftshader --enable-webgl --ignore-gpu-blocklist`, log in with the
  admin password from the `up` output. **Capture screenshots on an idle CPU**: the WebGL backdrop sheds its dust
  particles under load by design.
- Long jobs: foreground `sleep` is blocked; use `run_in_background` with an `until` loop. Background jobs are killed at
  their timeout, so write results **per item** to disk. Do not run heavy jobs concurrently (the 3B model took
  105 to 213 s per event and a competing build got a run killed).

## 6. Traps already hit (so you don't)

- `make up` pulls prebuilt images: editing vendored source does not reach containers (use the overlay / `--build`).
- Both vendored services are Python packages named `app`; `sysmon_triage/pipeline.py` extends fusion's `app.__path__`
  to reach `app.swarm`. Do not import `services/*/app.py` as a module named `app`.
- Vendored scripts resolve the repo root through `git`; `stack.sh` exports `AISOC_REPO_ROOT`.
- **`AISOC_BIND_ADDR` publishes every port (databases included); to expose only the console use
  `AISOC_CONSOLE_BIND_ADDR`** (both in `vendor/aisoc/.env`). An earlier chat message got this wrong.
- Tailwind v4 compiles `bg-blue-600` to `var(--color-blue-600)`: the gold remap re-themes every blue. Severity
  *low/info* styling was moved to `sky-*` for that reason; keep it when adding severity styles.
- Next's `title.template` also wraps pages that hard-code a title; `BrandedDocumentTitle` finds the platform name
  from `DEFAULT_BRANDING.product_name`.
- Grounding proves a quote *exists*, not that it *supports the claim*; never let a grounded-but-silly 3B argument
  escalate or clear a case on its own.
- To rewrite commit messages/authors on unpushed commits: make a backup ref first, use
  `git filter-branch --msg-filter/--env-filter main..HEAD`, verify `git rev-parse <backup>^{tree}` equals `HEAD^{tree}`.
