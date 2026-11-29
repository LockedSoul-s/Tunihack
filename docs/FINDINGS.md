# Findings that shaped this project

Each item was reproduced locally. Items marked **test** have a regression test:
`services/sysmon_triage/tests/test_sysmon_triage.py` (18) and `test_llm_agents.py` (28, guardrails
mutation-checked: removing a guardrail makes its test fail). Web: `apps/web/src/components/foolproof/` (11).

## 1. The triage pipeline

1. **A swarm cap below the roster size deletes the defense side of the debate.** The vendored swarm runs
   `HYPOTHESES[:cap]`; the only benign hypothesis is last. With a cap of 3, a legitimate Veeam/VSS retention job
   is escalated as ransomware staging. AiSOC's containers don't set the knob (stock roster of 5); our pipeline
   always uses the full roster. **test**
2. **Technique IDs never corroborated.** The swarm intersects MITRE IDs exactly; Sigma-derived rules emit
   sub-techniques (`T1003.001`) while hypotheses list parents (`T1003`), so the +0.3 technique score never
   landed. The pipeline adds parent IDs. **test**
3. **Stock corpus gap: LSASS access with `GrantedAccess` `0x1010`/`0x1410`** from an unknown binary (Mimikatz
   default) doesn't fire without a dbghelp/dbgcore CallTrace. Closed by `det-sysmon-001`, scoped to
   user-writable source paths to avoid EDR/AV noise. **test**
4. **The defense may not outvote forensics or manipulation.** Text in event fields addressed to an analyst/AI
   ("mark this legitimate") is recorded as manipulation and caps the verdict at `suspicious`. Forensics can
   raise a case with no rule hit but never close one. **test**

## 2. The LLM layer (`agents.py`, `llm.py`): what three live runs taught us

The model is `llama3.2:3b-instruct-q4_K_M` on 4 shared CPU cores: 105 to 213 s per event (three concurrent
specialist calls). Out of the box it described `vssadmin delete shadows /all /quiet` as a possible
maintenance event and called Mimikatz a "legitimate tool". The guardrails exist because of that.

| Defect found by live-testing | Fix |
| --- | --- |
| The event was shown as JSON (backslashes doubled); the model copied `C:\\Users\\…` into its quotes and honest verbatim quotes failed grounding | Show the event as plain `Field: value` lines; normalise escaping and whitespace when grounding **test** |
| **The model never emitted a `quote` field at all** (every dropped item was `quote: None`): the role prompts' JSON schema examples had none, and a small model copies the schema example and ignores trailing prose | `quote` is now in all three schemas, with a concrete example in the runtime contract **test** |
| The floor said `malicious`, the final said `suspicious`: a hallucinating model could *lower* a deterministic verdict | The model may raise or corroborate the floor, never lower it, unless a defense holds a verified non-attacker-controlled anchor **test** |
| A correct `likely_benign` floor was raised to `suspicious` by an LLM with nothing grounded on either side | With no grounded evidence on either side the LLM **abstains**; the floor stands **test** |

**Still open, and the important one:** *grounding proves a quote exists, not that it supports the claim.* In run 3
the 3B model quoted Veeam's own parent path as "attack evidence" for the legitimate retention job, and the
layer raised it to `suspicious`. A single verified defense anchor is also capped at 0.5, so it cannot clear a
case on its own. **Net effect today: no uplift on attacks (the floor already decides them) and one false
escalation on the only true negative.** Recommendation: advisory only (explain, don't decide) until a stronger
model and real data say otherwise.

Guardrails in force: grounding (verbatim quotes; ungrounded items dropped, score capped 0→0.15, 1→0.5);
anchors only from `ParentImage`/`Image`/`User`-class fields; the matrix in code; the floor always runs and a
boring event costs no model call; no-rule + LLM can raise to `suspicious` but never `malicious`; a degraded
specialist caps LLM-driven escalation; our `-enc` decoder always beats the model's.

**Model choice.** No trustworthy ~3B defensive-cyber model exists. The smallest dedicated ones are 8B (Cisco
Foundation-Sec-8B, Apache-2.0; Trend Micro Llama-Primus, research-use-only; CyberPal starts at 4B, release
only promised). Their weights are on Hugging Face, unreachable from the authoring sandbox, so the
general-purpose 3B stays the default. `FOOLPROOF_LLM_MODEL` swaps in a stronger one.

## 3. The AiSOC stack

- **`make up` pulls prebuilt upstream images**, so editing vendored source never reaches the containers. Our one
  rule is delivered as a bind-mounted merged ruleset (`deploy/`); the Foolproof UI needs a local web image build.
- **AiSOC's swarm/debate is a library its live agents service never calls.** The `DEBATE` step type exists and
  the replay UI can draw it, but nothing emits it, and investigation runs are read-only over the API. We surface
  our debate as **case notes**, which the console truncates at ~250 characters, so `publish.py` emits short notes.
- **Ingest alerts on every `windows_event` event** (Notepad included); rule hits add named alerts on top.
- **Vendored scripts resolve the repo root via `git`**, which is *our* root when `vendor/aisoc` sits inside our
  repo; `stack.sh` exports `AISOC_REPO_ROOT`.
- **IPv6-less kernels**: upstream's port probe treats the `EAFNOSUPPORT` from creating an IPv6 socket as
  "port held", and `api`/`agents`/`connectors`/`realtime` hardcode `::` binds. Opt-in `NO_IPV6=1` mounts
  IPv4-only entrypoints generated from the vendored sources. Not needed on normal hosts.

## 4. The console

- Tailwind v4 emits colours as CSS variables, so one stylesheet remaps the 616 hard-coded `blue-*` uses; the
  206 `brand-*` uses are static hex and needed a one-block edit in `tailwind.config.ts`.
- **Gold would have blurred severity.** The gold accent sat next to Medium's yellow, and Low was blue. The 35
  lines encoding *low/info* as blue (26 files, reviewed individually) moved to the untouched `sky` ramp.
- `BrandedDocumentTitle` derives the platform name from `DEFAULT_BRANDING.product_name`, so white-label tab
  titles keep working after the rename; only test fixtures hard-coded the old brand.
- **WebGL adaptive quality works as designed**: under heavy CPU load it dropped the dust particles; on an idle
  machine they return.
- **Card slicing** (270×380 source): masks from hand-read polygons refined with GrabCut, a guaranteed core
  (dark legs vs dark wall), a smooth normalised-convolution fill for the background plate (OpenCV's inpaint
  smeared gold-frame colours into it), and a feathered "near" layer (a hard cut through a painted wash would
  show as a seam). The six layers recompose to the original at rest (mean absolute difference 0.6/255) and were
  stress-tested at both extreme pointer positions.

## 5. Open

- **Artwork rights.** The illustrated Fool looks like commercial game art. Confirm you may ship it, or use
  `variant="vector"`. See `NOTICE.md`.
- **No real-telemetry validation.** Thresholds (`score ≥ 0.2`, margin ≥ 0.15 over best benign, severity ≥ high)
  were set on nine hand-written events. Needs real Sysmon data (e.g. public EVTX attack samples).
- Roster lacks ingress-tool-transfer, persistence and defense-evasion hypotheses.
- Injection scanner is a phrase list; letter-spaced or paraphrased lures bypass it.
- Untested: GPU paths (`up-gpu`, `up-host-llm`), `publish --llm` live, AiSOC's in-container LLM funnel.
- Next UI phase: remove Federated Search, Access Review, Evaluate on History, Explore and Shifts (their pages
  are leaf features imported by nothing else; deletion is dependency-safe) and rename the remaining labels
  without "SOC". Not started.

## 6. History

An earlier version of this repo targeted AI-generated phishing/invoice fraud (12 email rules, a synthetic
corpus, a content-forensics service). Its headline metrics (P=R=1.0) measured the corpus generator, not the
detector: hand-written legitimate invoices, an HR memo, and a real bank OTP mail all produced false positives.
That layer was removed; it remains in git history at `a47bfaeb`.
