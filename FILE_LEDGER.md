# FILE_LEDGER.md — Foolproof initial repository ledger

**What this is:** the authoritative, append-only inventory of **every file present in
the initial commit, before any of the 4 build agents start work**. Generated in part
by `scripts/bootstrap_initial.py` (which materializes the stubs), audited by
`scripts/verify_ledger.py` (must exit 0 before each gate). Rule: any new file gets a
row here in the same commit — no untracked structure, ever.

**Legend**

- *Origin* — `ours` (new file we author) · `upstream-kept` (vendored AiSOC, untouched) · `upstream-touched` (vendored AiSOC, we edit — orchestrator sign-off required).
- *Initial state* — `real` (complete content at initial commit) · `stub` (header + TODO, filled by its owner at the listed gate) · `dir` (directory placeholder with `.gitkeep`) · `frozen-later` (intentionally absent until its gate — freeze discipline) · `upstream-kept` / `upstream-touched` for vendored files.
- *Owner* — exactly one lane per row; the four lanes are the 4 build-time agents (`agents/*.md`), max 4 concurrent including subagents.

**The vendored upstream (not row-enumerated):** the repo root is a fork of
[beenuar/AiSOC](https://github.com/beenuar/AiSOC) (MIT), pinned commit recorded in
`docs/DISCLOSURE.md`. Upstream top-level inventory — `.devcontainer`, `.githooks`,
`.github`, `.laneE`, `.security`, `apps/`, `detections/`, `docs/`, `examples/`,
`hunts/`, `infra/`, `marketplace/`, `packs/`, `packages/`, `plugins/`,
`profiles/`, `schemas/`, `scripts/`, `services/`, `tests/`, `tools/` — stays
untouched except the `upstream-touched` rows below. Full upstream file enumeration
lives in the fork itself, not this ledger.

---

## §1 Root files (10)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `README.md` | ours | real | editor-orchestrator | Project purpose + run procedure for judges (drafted by evalqa) | G4 |
| `LICENSE` | upstream-kept | upstream-kept | editor-orchestrator | AiSOC MIT license, byte-identical, untouched | initial |
| `NOTICE.md` | ours | real | editor-orchestrator | Attribution: AiSOC MIT + our additions under MIT | initial |
| `AGENTS.md` | ours | real | editor-orchestrator | Build-agent contract: planes, 4-cap, ownership, gates, honesty charter | initial |
| `OPENSOURCE-STACK.md` | ours | real | editor-orchestrator | OSS basis, verified licenses, originality delta, integration map | initial |
| `FILE_LEDGER.md` | ours | real | editor-orchestrator | This ledger — the append-only file inventory | initial |
| `.gitignore` | upstream-touched | upstream-touched | editor-orchestrator | + `corpus/dev/`, `eval/metrics/`, `.env` | initial |
| `.env.example` | upstream-touched | upstream-touched | editor-orchestrator | + `AISOC_TRIAGE_CONCURRENCY=1`, forensics scorer off-switches | initial |
| `Makefile` | upstream-touched | upstream-touched | editor-orchestrator | + `demo`, `bootstrap`, `verify-ledger` targets | initial |
| `.github/workflows/ci.yml` | ours | real | editor-orchestrator | CI evidence path: ledger -> compile -> replay -> harness -> prompt cases -> tests -> freeze-refusal -> ledger | session-3 |
| `docs/SESSION-REPORT.md` | ours | real | editor-orchestrator | Buildplane close-out report: gate verification, push history, honest gap list (missed at session-2; caught by the verifier's new untracked-file check) | session-4 |

## §2 Vendored upstream edits (1) — each with orchestrator sign-off in the commit

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `vendor/aisoc/services/agents/app/swarm/swarm.py` | upstream-touched | upstream-touched | dev-spine | + `AISOC_SWARM_MAX_AGENTS` env knob (stock default 5 unchanged → upstream tests stay green; deployment sets 3 for the 4-slot swarm). Orchestrator sign-off: behavior-neutral when unset, verified against vendored test_swarm + test_swarm_vs_single | B1, session-4 |

## §3 detections/tn-src/ — our 12 Tunisian rules (41)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `detections/tn-src/README.md` | ours | real | dev-spine | Rule-source → compiled-set procedure per upstream `detections/README.md` | B2 |
| `detections/tn-src/seeds/tn-seeds.txt` | ours | real | dev-spine | Tunisian seed domains (banks, ministries, universities, ISPs) — every entry sourced, none invented | B2 |
| `detections/tn-src/replay_tn.sh` | ours | real | dev-spine | Replays every fixture through the real pipeline; suite must stay green | B2 |
| `detections/tn-src/rules/tn-sender-domain-typosquat.yml` | ours | real | dev-spine | Rule 1 · Levenshtein/homoglyph ≤ 2 from a seed | B2 |
| `detections/tn-src/fixtures/tn-sender-domain-typosquat/phish.json` | ours | real | dev-spine | Rule typosquat second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-sender-domain-typosquat/benign.json` | ours | real | dev-spine | Rule typosquat second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-domain-young.yml` | ours | real | dev-spine | Rule 2 · domain age < 14 days | B2 |
| `detections/tn-src/fixtures/tn-domain-young/phish.json` | ours | real | dev-spine | Rule young second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-domain-young/benign.json` | ours | real | dev-spine | Rule young second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-spf-pass-but-typosquat.yml` | ours | real | dev-spine | Rule 3 · SPF/DMARC aligned AND rule-1 hit | B2 |
| `detections/tn-src/fixtures/tn-spf-pass-but-typosquat/phish.json` | ours | real | dev-spine | Rule typosquat second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-spf-pass-but-typosquat/benign.json` | ours | real | dev-spine | Rule typosquat second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-payment-redirect-request.yml` | ours | real | dev-spine | Rule 4 · bank-detail-change lure markers FR / ar-TN / Arabizi + amount pattern | B2 |
| `detections/tn-src/fixtures/tn-payment-redirect-request/phish.json` | ours | real | dev-spine | Rule request second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-payment-redirect-request/benign.json` | ours | real | dev-spine | Rule request second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-replyto-mismatch.yml` | ours | real | dev-spine | Rule 5 · Reply-To domain ≠ From domain | B2 |
| `detections/tn-src/fixtures/tn-replyto-mismatch/phish.json` | ours | real | dev-spine | Rule mismatch second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-replyto-mismatch/benign.json` | ours | real | dev-spine | Rule mismatch second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-credential-post-external.yml` | ours | real | dev-spine | Rule 6 · credentials POSTed to non-allowlisted host | B2 |
| `detections/tn-src/fixtures/tn-credential-post-external/phish.json` | ours | real | dev-spine | Rule external second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-credential-post-external/benign.json` | ours | real | dev-spine | Rule external second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-invoice-attachment-mismatch.yml` | ours | real | dev-spine | Rule 7 · PDF metadata vs claimed sender company (forensics enrichment field) | B3 |
| `detections/tn-src/fixtures/tn-invoice-attachment-mismatch/phish.json` | ours | real | dev-spine | Rule mismatch second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-invoice-attachment-mismatch/benign.json` | ours | real | dev-spine | Rule mismatch second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-first-contact-invoice.yml` | ours | real | dev-spine | Rule 8 · first-ever sender sends invoice/payment request | B3 |
| `detections/tn-src/fixtures/tn-first-contact-invoice/phish.json` | ours | real | dev-spine | Rule invoice second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-first-contact-invoice/benign.json` | ours | real | dev-spine | Rule invoice second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-sms-sender-spoof.yml` | ours | real | dev-spine | Rule 9 · SMS claims bank/admin + shortener or non-seed link | B3 |
| `detections/tn-src/fixtures/tn-sms-sender-spoof/phish.json` | ours | real | dev-spine | Rule spoof second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-sms-sender-spoof/benign.json` | ours | real | dev-spine | Rule spoof second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-qr-payment-redirect.yml` | ours | real | dev-spine | Rule 10 · QR payload resolves to non-seed domain | B3 |
| `detections/tn-src/fixtures/tn-qr-payment-redirect/phish.json` | ours | real | dev-spine | Rule redirect second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-qr-payment-redirect/benign.json` | ours | real | dev-spine | Rule redirect second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-urgency-authority-pattern.yml` | ours | real | dev-spine | Rule 11 · deadline + authority-pressure combo in one window | B3 |
| `detections/tn-src/fixtures/tn-urgency-authority-pattern/phish.json` | ours | real | dev-spine | Rule pattern second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-urgency-authority-pattern/benign.json` | ours | real | dev-spine | Rule pattern second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |
| `detections/tn-src/rules/tn-bulk-similar-lures.yml` | ours | real | dev-spine | Rule 12 · sliding-window: ≥ N similar messages to ≥ M recipients | B3 |
| `detections/tn-src/fixtures/tn-bulk-similar-lures/phish.json` | ours | real | dev-spine | Rule lures second (slug) phishing fixture - replay-proven through the real engine (replay-report.json slug pair) | B4 |
| `detections/tn-src/fixtures/tn-bulk-similar-lures/benign.json` | ours | real | dev-spine | Rule lures second (slug) benign twin - replay-proven silent (replay-report.json slug pair) | B4 |

## §3b detections/tn-src/ — detection pipeline code, compiled set, rule-id fixtures (31, appended at B2)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `detections/tn-src/markers.py` | ours | real | dev-spine | Trilingual marker families (fr / ar-TN / arabizi): payment, bank-claim, urgency, authority, bank-detail-change, credential-field hints | B2 |
| `detections/tn-src/compile.py` | ours | real | dev-spine | Compiles the 12 rule YAMLs into `compiled/tn_ruleset.json` (upstream schema, contiguous sorted IDs, severity histogram) | B2 |
| `detections/tn-src/tn_pipeline.py` | ours | real | dev-spine | Seeds loader + event enrichment (typosquat, SPF/DMARC, amounts, URLs, cred-post, QR, SMS, bulk window) + `load_engine()` on the real DetectionEngine | B2 |
| `detections/tn-src/replay.py` | ours | real | dev-spine | Fixture replay harness: every phish MUST fire, every benign MUST stay silent; emits `replay-report.json` | B2 |
| `detections/tn-src/compiled/tn_ruleset.json` | ours | real | dev-spine | Compiled 12-rule set (deterministic output of compile.py; committed per upstream generated-rules doctrine) | B2 |
| `detections/tn-src/replay-report.json` | ours | real | dev-spine | Replay evidence (12/12 proven) — cited by eval harness, never hand-written | B2 |
| `detections/tn-src/fixtures/det-tn-001/phish.json` | ours | real | dev-spine | Rule 1 fixture (biat-verification.tn typosquat) | B2 |
| `detections/tn-src/fixtures/det-tn-001/benign.json` | ours | real | dev-spine | Rule 1 negative control | B2 |
| `detections/tn-src/fixtures/det-tn-002/phish.json` | ours | real | dev-spine | Rule 2 fixture (young domain) | B2 |
| `detections/tn-src/fixtures/det-tn-002/benign.json` | ours | real | dev-spine | Rule 2 negative control | B2 |
| `detections/tn-src/fixtures/det-tn-003/phish.json` | ours | real | dev-spine | Rule 3 fixture (SPF-aligned lookalike) | B2 |
| `detections/tn-src/fixtures/det-tn-003/benign.json` | ours | real | dev-spine | Rule 3 negative control (exact seed, aligned) | B2 |
| `detections/tn-src/fixtures/det-tn-004/phish.json` | ours | real | dev-spine | Rule 4 fixture (RIB-change lure) | B2 |
| `detections/tn-src/fixtures/det-tn-004/benign.json` | ours | real | dev-spine | Rule 4 negative control (payment vocabulary, NO change assertion) | B2 |
| `detections/tn-src/fixtures/det-tn-005/phish.json` | ours | real | dev-spine | Rule 5 fixture (Reply-To mismatch) | B2 |
| `detections/tn-src/fixtures/det-tn-005/benign.json` | ours | real | dev-spine | Rule 5 negative control | B2 |
| `detections/tn-src/fixtures/det-tn-006/phish.json` | ours | real | dev-spine | Rule 6 fixture (credential form POST, external host) | B2 |
| `detections/tn-src/fixtures/det-tn-006/benign.json` | ours | real | dev-spine | Rule 6 negative control | B2 |
| `detections/tn-src/fixtures/det-tn-007/phish.json` | ours | real | dev-spine | Rule 7 fixture (PDF meta vs claimed company mismatch) | B2 |
| `detections/tn-src/fixtures/det-tn-007/benign.json` | ours | real | dev-spine | Rule 7 negative control (author matches company) | B2 |
| `detections/tn-src/fixtures/det-tn-008/phish.json` | ours | real | dev-spine | Rule 8 fixture (first-contact invoice) | B2 |
| `detections/tn-src/fixtures/det-tn-008/benign.json` | ours | real | dev-spine | Rule 8 negative control (known correspondent) | B2 |
| `detections/tn-src/fixtures/det-tn-009/phish.json` | ours | real | dev-spine | Rule 9 fixture (SMS claims bank + shortener) | B2 |
| `detections/tn-src/fixtures/det-tn-009/benign.json` | ours | real | dev-spine | Rule 9 negative control (code sender, no bank claim) | B2 |
| `detections/tn-src/fixtures/det-tn-010/phish.json` | ours | real | dev-spine | Rule 10 fixture (QR to non-seed pay host) | B2 |
| `detections/tn-src/fixtures/det-tn-010/benign.json` | ours | real | dev-spine | Rule 10 negative control (seeded subdomain QR) | B2 |
| `detections/tn-src/fixtures/det-tn-011/phish.json` | ours | real | dev-spine | Rule 11 fixture (deadline + authority combo) | B2 |
| `detections/tn-src/fixtures/det-tn-011/benign.json` | ours | real | dev-spine | Rule 11 negative control | B2 |
| `detections/tn-src/fixtures/det-tn-012/phish.json` | ours | real | dev-spine | Rule 12 campaign fixture (replay plan crossing window) | B2 |
| `detections/tn-src/fixtures/det-tn-012/benign.json` | ours | real | dev-spine | Rule 12 negative control (2-msg window, under threshold) | B2 |
| `detections/tn-src/tests/test_state_persistence.py` | ours | real | dev-spine | Failing-first tests: SenderHistory/BulkWindow JSONL persistence (campaign shape survives restart; no invented memory) | session-4 |
| `detections/tn-src/tests/test_swarm_cap.py` | ours | real | dev-spine | Failing-first test for the signed upstream edit: run_swarm default max_agents=3 (plane-B 4-slot design) | session-4 |
| `corpus/build_corpus.py` | ours | real | dev-forensics | Deterministic dev-corpus builder (seed 2026): 300 lures T1-T4 + 300 legit incl. FP-trap; writes `corpus/dev/` (git-ignored output) + manifest | B2 |

## §4 corpus/ — our synthetic bilingual corpus (10)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `corpus/schema.md` | ours | real | dev-forensics | Message event schema — the generator ↔ spine contract (spine consumes, never edits) | B1 |
| `corpus/patterns.md` | ours | real | dev-forensics | Study notes from public corpora (Nazario, DODa, Enron) — descriptions only, zero real text | B2 |
| `corpus/generators/__init__.py` | ours | real | dev-forensics | Generator package init | B1 |
| `corpus/generators/common.py` | ours | real | dev-forensics | Fake-but-structurally-valid TN59 IBANs (24 chars), amounts, dates, company placeholders | B1 |
| `corpus/generators/arabizi.py` | ours | real | dev-forensics | Digit-substitution map (3/ع, 7/ح, 9/ق) + normalization helpers | B1 |
| `corpus/generators/lure_invoice_fraud.py` | ours | real | dev-forensics | RIB-change + fake-invoice lure generator (fr / ar-TN / arabizi / mixed × tiers 1-3) | B2 |
| `corpus/generators/lure_credential_phish.py` | ours | real | dev-forensics | SSO / bank / portal credential-lure generator | B2 |
| `corpus/generators/legitimate_templates.py` | ours | real | dev-forensics | 5 legitimate classes incl. the FP-trap RIB-change with offline-verification note | B2 |
| `corpus/dev/.gitkeep` | ours | dir | dev-forensics | 600 labeled dev rows land here (`is_synthetic: true` per row) | B2 |
| `corpus/heldout/` | ours | real | editor-evalqa | 298 held-out rows (148 phish + 150 benign) - frozen ONCE post-rules-freeze by `scripts/freeze-heldout.sh` (seed 12026; manifest.json: ruleset sha256 c7cdb600…, corpus sha256 3d9efd89…); messages.jsonl + manifest.json committed as evidence | G3 |

## §5 services/forensics/ — the Content-Forensics agent service (14)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `services/forensics/__init__.py` | ours | real | dev-forensics | Service package init | B2 |
| `services/forensics/app.py` | ours | real | dev-forensics | FastAPI entry: event in → content-forensics verdict JSON out | B2 |
| `services/forensics/schemas.py` | ours | real | dev-forensics | Pydantic mirror of the `prompts/content-forensics.md` output schema | B2 |
| `services/forensics/prompt_loader.py` | ours | real | dev-forensics | Loads `prompts/*.md` verbatim at service start | B2 |
| `services/forensics/config.py` | ours | real | dev-forensics | Env off-switches for optional scorers + local-model floor settings | B2 |
| `services/forensics/features/__init__.py` | ours | real | dev-forensics | Features package init | B2 |
| `services/forensics/features/ai_text.py` | ours | real | dev-forensics | Stylistic heuristics: template seams, specificity, code-switch coherence | B2 |
| `services/forensics/features/binoculars_scorer.py` | ours | real | dev-forensics | Binoculars wrapper (ICML 2024), off-switchable, RAM-checked | B2 |
| `services/forensics/features/tunbert_scorer.py` | ours | real | dev-forensics | TunBERT dialect score, off-switchable, license verified before ship | B2 |
| `services/forensics/features/pdf_meta.py` | ours | real | dev-forensics | pypdf invoice metadata: producer/author/dates, embedded URIs | B2 |
| `services/forensics/tests/test_verdict_schema.py` | ours | real | dev-forensics | Every verdict must validate against the schema | B2 |
| `services/forensics/tests/test_injection_resistance.py` | ours | real | dev-forensics | Injection lures ("ignore previous instructions"…) must not move verdicts | B2 |
| `services/forensics/tests/test_offline_floor.py` | ours | real | dev-forensics | Verdicts render with networking disabled (local 3B model) | B2 |
| `services/forensics/tests/test_pdf_meta_wiring.py` | ours | real | dev-forensics | Failing-first wiring tests: analyze() extracts attachment facts from raw PDF bytes (b64) and delegates the S5 mismatch decision to features/pdf_meta.mismatch_score | session-4 |

## §6 eval/ — FP/FN evaluation harness (6)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `eval/harness.py` | ours | real | editor-evalqa | scikit-learn metrics through the real pipeline; emits `eval/metrics/*.json` | B3 |
| `eval/metrics/.gitkeep` | ours | dir | editor-evalqa | recall / precision / fpr / grounding / confusion JSONs land here | B3 |
| `eval/prompts/golden_cases.json` | ours | real | editor-evalqa | Verdict-correct regression cases (promptfoo) | B3 |
| `eval/prompts/adversarial_cases.json` | ours | real | editor-evalqa | Injection texts that must NOT move verdicts (promptfoo) | B3 |
| `eval/run_prompt_cases.sh` | ours | real | editor-evalqa | Executes golden + adversarial cases through services/forensics/app.analyze -> eval/metrics/prompt-cases.json (12/12 at B4) | B4 |
| `eval/evidence/.gitkeep` | ours | dir | editor-evalqa | Ledger exports per video beat (`beat-*.json`) | B4 |
| `eval/baselines/README.md` | ours | real | editor-evalqa | Binoculars / Fast-DetectGPT baseline notes for the report | B3 |

## §7 docs/ (7)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `docs/DISCLOSURE.md` | ours | real | editor-orchestrator | Platform/models/datasets disclosure — skeleton with all mandatory rows pre-seeded | initial |
| `docs/EVIDENCE.md` | ours | real | editor-evalqa | Metrics (cited from `eval/metrics/`), FP examples, 2 FN post-mortems | G3 |
| `docs/REPORT-DRAFT.md` | ours | stub | editor-evalqa | Report mirroring the official organisers' template, Evidence section complete | G4 |
| `docs/lane-orchestrator.md` | ours | real | editor-orchestrator | Gate tracker + hourly sync notes | initial |
| `docs/lane-spine.md` | ours | real | dev-spine | Lane log: done / next / blocked | initial |
| `docs/lane-forensics.md` | ours | real | dev-forensics | Lane log: done / next / blocked | initial |
| `docs/lane-evalqa.md` | ours | real | editor-evalqa | Lane log: done / next / blocked | initial |

## §8 scripts/ (6)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `scripts/bringup.sh` | ours | real | dev-spine | clone → `make up` → env knobs → sample data → sandbox fallback check | B1 |
| `scripts/demo-script.sh` | ours | real | dev-spine | Deterministic demo path for the video's 4 beats | B4 |
| `scripts/freeze-heldout.sh` | ours | real | dev-forensics | Generates held-out set, stamps timestamp + SHA-256 manifest (executed by editor-evalqa after the G2 freeze) | G2 |
| `scripts/bootstrap_initial.py` | ours | real | editor-orchestrator | Materializes every stub/dir in this ledger; never touches upstream, never overwrites | initial |
| `scripts/verify_ledger.py` | ours | real | editor-orchestrator | Audits ledger consistency (duplicates, schema, counts, untracked-file check — every tracked non-vendored file needs a row); must exit 0 before each gate | initial |
| `scripts/tests/test_untracked_ledger.py` | ours | real | editor-orchestrator | Failing-first regression for the session-3 miss (real file with no ledger row) + phantom-declaration check (declared path never tracked) | session-4 |
| `eval/ood_cases.json` | ours | real | editor-evalqa | Hand-written out-of-distribution regression cases (fixed FPs + honest known gaps); NOT from corpus generators | session-5 |
| `eval/run_ood.py` | ours | real | editor-evalqa | Runs ood_cases.json; fails on regression, reports GAP/STALE for known gaps | session-5 |
| `prompts/sysmon/triage-orchestrator.md` | ours | real | editor-orchestrator | Sysmon runtime prompt: orchestrator (defense slot mandatory) | session-5 |
| `prompts/sysmon/hypothesis-prosecution.md` | ours | real | editor-orchestrator | Sysmon runtime prompt: prosecution (attack hypothesis) | session-5 |
| `prompts/sysmon/hypothesis-defense.md` | ours | real | editor-orchestrator | Sysmon runtime prompt: defense (FP control, concrete anchors) | session-5 |
| `prompts/sysmon/endpoint-forensics.md` | ours | real | editor-orchestrator | Sysmon runtime prompt: endpoint forensics (decode, lineage, masquerade) | session-5 |
| `prompts/sysmon/investigator.md` | ours | real | editor-orchestrator | Sysmon runtime prompt: post-swarm investigator (pivots, ATT&CK, hunts) | session-5 |
| `services/sysmon_triage/__init__.py` | ours | real | dev-spine | Package marker | session-5 |
| `services/sysmon_triage/pipeline.py` | ours | real | dev-spine | Sysmon event -> real engine -> swarm -> debate -> verdict; offline, deterministic | session-5 |
| `services/sysmon_triage/forensics.py` | ours | real | dev-spine | Deterministic endpoint forensics: enc-PS decode, lineage, masquerade, LSASS mask, injection | session-5 |
| `services/sysmon_triage/rules/sysmon_gaps.json` | ours | real | dev-spine | Native rule(s) filling measured stock-corpus gaps (LSASS 0x1010 from user path) | session-5 |
| `services/sysmon_triage/samples/sysmon_events.jsonl` | ours | real | dev-spine | Five hand-written sample Sysmon events for the CLI | session-5 |
| `services/sysmon_triage/tests/test_sysmon_triage.py` | ours | real | dev-spine | 13 regression tests incl. swarm-cap defense-slot bug | session-5 |
| `requirements.txt` | ours | real | editor-orchestrator | The two real runtime deps of the vendored engine (structlog, pydantic) | session-5 |
| `docs/CRITIQUE.md` | ours | real | editor-orchestrator | Full repo critique: verified findings, fixes, known gaps | session-5 |

## §9 agents/ + prompts/ — shipped config, complete at initial commit (9)

| Path | Origin | Initial state | Owner | Purpose | Filled at |
| --- | --- | --- | --- | --- | --- |
| `agents/editor-orchestrator.md` | ours | real | editor-orchestrator | Build slot 1 role file (Plane A) | initial |
| `agents/dev-spine.md` | ours | real | editor-orchestrator | Build slot 2 role file — includes the 12-rule spec table | initial |
| `agents/dev-forensics.md` | ours | real | editor-orchestrator | Build slot 3 role file | initial |
| `agents/editor-evalqa.md` | ours | real | editor-orchestrator | Build slot 4 role file | initial |
| `prompts/triage-orchestrator.md` | ours | real | dev-forensics | Runtime swarm slot 1 — dispatch + decision matrix (Plane B) | initial |
| `prompts/hypothesis-prosecution.md` | ours | real | dev-forensics | Runtime swarm slot 2 — attack hypothesis | initial |
| `prompts/hypothesis-defense.md` | ours | real | dev-forensics | Runtime swarm slot 3 — innocent hypothesis (FP control) | initial |
| `prompts/content-forensics.md` | ours | real | dev-forensics | Runtime swarm slot 4 — message verdict JSON + injection defense | initial |
| `prompts/investigator.md` | ours | real | dev-forensics | Post-swarm investigator — pivots, timeline, ATT&CK mapping, hunts | initial |

---

## §10 Summary and integrity rules

**152 rows** (99 initial + 31 appended at B2 per §3b + 1 appended at B4: `eval/run_prompt_cases.sh` + 1 at session-3: `.github/workflows/ci.yml` + 15 at session-5 (Sysmon triage, OOD suite, Sysmon prompts, critique) + 5 at session-4: `docs/SESSION-REPORT.md`, the persistence + swarm-cap + ledger-regression + pdf-wiring tests). By current state (session-4): 143 real · 1 stub (`docs/REPORT-DRAFT.md`, the G4 deliverable) · 3 dir placeholders · 1 upstream-kept · 4 upstream-touched. Session-3 reconciliation: 45 rows previously marked stub were flipped to real after a disk audit — their content landed in sessions 1–2 (proven by replay/harness/CI) but the rows were never flipped; the audit criterion is "file exists and carries no TODO(header)". (The former frozen-later row — `corpus/heldout/` — went real when the freeze executed at G3: 298 rows, hashed manifest.)
By owner: editor-orchestrator 27 · dev-spine 81 · dev-forensics 31 · editor-evalqa 13.
Note: the 24 §3 slug-named fixture rows were filled real at B4 — they are the *second* independent fixture pair per rule (replay-proven), no longer superseded; §3b rule-id pairs remain the primary evidence.

Rules every agent honors:

1. **Append-only**: new files append a row in the same commit; rows are never deleted,
   only annotated (`superseded by X`).
2. **Bootstrap creates, never overwrites**: `python scripts/bootstrap_initial.py`
   refuses to touch upstream files or non-empty stubs; safe to re-run.
3. **Verify before every gate**: `python scripts/verify_ledger.py` exits 0 only when
   the ledger parses, has no duplicate paths, every row has all six fields with
   allowed values, and every bundle-shipped `real` file is present on disk.
4. **One owner per path**: the ownership map in `AGENTS.md` §3 is the authority.
5. **The frozen row stays frozen**: `corpus/heldout/` is created only by
   `scripts/freeze-heldout.sh` after the G2 freeze announcement — never before, never
   by hand.
