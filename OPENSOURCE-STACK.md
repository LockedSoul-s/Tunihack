# OPENSOURCE-STACK.md — Foolproof build-on stack

> Curated open-source base for the TuniHack 12.0 Detection-track entry.
> Every entry carries a license tag: ✅ = verified during research (28 Nov 2026), ⚠️ = verify on clone/import before vendoring.
> Companion files: `AGENTS.md` (repo contract), `agents/*.md` (the 4 build-time agents), `prompts/*.md` (4 swarm slots + post-swarm investigator), `FILE_LEDGER.md` (initial file inventory).

## Layer 0 — Platform spine (the foundation)

| Project | License | Role in our build |
| --- | --- | --- |
| [beenuar/AiSOC](https://github.com/beenuar/AiSOC) | MIT ✅ (LICENSE read in clone) | **The entire detection-and-investigation spine**: ingest (OCSF), 3,026-rule executable engine, alert fusion/correlation, LangGraph agent funnel, signed replayable Investigation Ledger, Next.js console, synthetic data loaders. We fork it, change **config only** (see knobs below), and add our layer beside it. |

Verified integration facts (from the clone + repo docs):
- Data flow contract: `connector → services/ingest → Kafka raw_events → services/fusion → Postgres alerts → services/agents → services/actions`.
- Event envelope: vendor payloads nest under `raw_event`, normalized to an OCSF-shaped schema.
- Severity ladder is exactly five tiers: `info | low | medium | high | critical` — our rules must use it, nothing else.
- Custom rules: follow `detections/README.md` + `tools/detection_import` (AiSOC ships SPL/KQL/EQL migration tooling; a rule only joins the compiled set after replaying a shaped event through the real pipeline and watching it fire).
- Bring-up: `make up` (core profile: 16 containers, ~8 GB RAM, local model included). Offline fallback: `pip install aisoc-sandbox && aisoc-sandbox demo --scenario phishing-payload`.
- Config knobs we set: `AISOC_SWARM_MAX_AGENTS=3` (env knob read by the vendored swarm — added session-4; stock default 5 unchanged so upstream tests stay green) — this realizes the fixed 4-slot concurrent swarm (1 orchestrator + prosecution + defense + forensics) with investigation strictly after (`prompts/investigator.md`). Earlier docs named `AISOC_TRIAGE_CONCURRENCY=1` and a default edit that was never wired; both replaced by the working knob.
- Also verified from the repo: self-hostable and **runs with no API keys** (offline-demo friendly), ships an **MCP server** for Claude/Cursor/Continue, and carries `GOVERNANCE.md` alongside `SECURITY.md`.
- AiSOC's own `AGENTS.md` conventions we inherit: never edit generated `detections/*.yaml` directly (edit sources); fix = failing test + fix + negative control; `ruff check` + `ruff format --check` + mypy pre-push; tenant is never a caller-settable parameter; never present fabricated data as real.

## Layer 1 — Detection-rule tooling

| Project | License | Role |
| --- | --- | --- |
| [SigmaHQ/sigma](https://github.com/sigmahq/sigma) rules repo | Detection Rule License (DRL) — ⚠️ check each rule's header | Source of *logic patterns* (young-domain, suspicious-attachment, header-mismatch ideas) for our 12 Tunisian rules. We write our own rules; at most we port logic, never wholesale rule dumps. |
| [SigmaHQ/pySigma](https://github.com/SigmaHQ/pySigma) | LGPL-2.1 ✅ | Only if we need programmatic rule conversion AiSOC's importer doesn't cover. Prefer AiSOC's built-in importer first — fewer dependencies at demo time. |

## Layer 2 — Language models for French / Tunisian

| Project | License | Role |
| --- | --- | --- |
| [instadeepai/tunbert](https://github.com/instadeepai/tunbert) + weights at HF `tunis-ai/TunBERT` | ⚠️ verify on the InstaDeep repo before vendoring | **The Tunisian-dialect encoder** (first BERT pretrained on Tunisian dialect). Auxiliary feature/score in the forensics agent: "does this body read like Tunisian-dialect business/scar text?". Optional if the 3B local LLM already handles it — decide at B2. |
| [camembert](https://huggingface.co/camembert-base) (PyTorch/HF) | MIT ⚠️ (check HF card at import) | French-side encoder if we need a non-LLM feature for French lure scoring. Fallback: skip, the LLM agent covers French natively. |
| [SI2M-Lab/DarijaBERT](https://huggingface.co/SI2M-Lab/DarijaBERT) (+ DarijaBERT-arabizi) | ⚠️ verify on HF card | **Moroccan** Darija, not Tunisian — use as *reference* for Arabizi normalization patterns (Latin script with digit substitutions 3/7/9). Reference only. |
| Atlas-Chat (Google, Moroccan Darija instruction LLM, on HF) | Google/Gemma custom terms — ⚠️ not OSI; treat as reference-only | Reference for Maghrebi code-switch behavior. Do not ship weights. |
| [jjlalli/Tunisian-Derja-NLP-Resources](https://github.com/jjlalli/Tunisian-Derja-NLP-Resources) | ⚠️ check | Maintained resource list — mining ground for corpus vocabulary and dialect markers during B2. |
| [CAMeL Tools](https://github.com/CAMeL-Lab/camel_tools) (CAMeL Lab) | MIT ✅ | Arabic NLP toolkit (normalization, transliteration, morphology) — Arabizi / ar-TN preprocessing helpers for the forensics features. |

## Layer 3 — AI-generated-text detection (the "attacks are intelligent" angle)

| Project | License | Role |
| --- | --- | --- |
| [ahans30/Binoculars](https://github.com/ahans30/Binoculars) (ICML 2024) | MIT ⚠️ (verify on clone) | Zero-shot AI-text detector — **no training needed**. Feeds the forensics agent a machine-written-likelihood signal and doubles as an eval baseline ("how AI-looking are our lures?"). Note: it loads two encoder models — check RAM on the demo laptop; wire it as an optional feature with graceful off-switch. |
| [baoguangsheng/fast-detect-gpt](https://github.com/baoguangsheng/fast-detect-gpt) (ICLR 2024) | ⚠️ verify on clone | Log-prob-curvature AI-text detector — alternative/baseline to Binoculars in the eval suite; needs model logprob access, so eval-side first, detection-path only if cheap. |

## Layer 4 — Corpus sources (study/reference — what we SHIP is always our synthetic corpus)

| Source | License | Rule of use |
| --- | --- | --- |
| Nazario phishing corpus (public phishing-mail collection) | Public research corpus ⚠️ | **Study-only**: mine lure structures and thread tricks to seed our generators. Do not ship raw captures as "our corpus"; optionally a small disclosed subset as an *external* sanity-check set, labeled non-synthetic, never presented as ours. |
| AhmedBou/Tunisian-Dialect-Corpus (HF) | ⚠️ verify | Tunisian-dialect text reference for natural code-switch in legitimate templates. |
| DODa — Darija Open Dataset | CC BY-NC 4.0 ✅ (**non-commercial**) | **Reference-only**: vocabulary/dialect mining. The NC license forbids shipping — its patterns live as descriptions in `corpus/patterns.md`, never as data. |
| Enron corpus (public) | Public | Study-only reference for realistic legitimate business-mail structure. We generate our own templates; we never ship Enron text. |

**Hard rule (spec book, "no real victims"):** everything under `corpus/` in the repo is generated by our scripts, labeled `is_synthetic: true`, with `gen_model` + `gen_prompt_digest` recorded per row. Real captures never enter `corpus/`.

## Layer 5 — Document forensics (invoice-fraud signals)

| Project | License | Role |
| --- | --- | --- |
| [pypdf](https://github.com/py-pdf/pypdf) | BSD-3 ✅ (stable, well-known) | Extract PDF invoice metadata: creation/modification dates, producer, author-vs-company mismatch, embedded files, URI actions. Cheap, pure-Python, zero risk. |
| Apache Tika | Apache-2.0 ⚠️ | Heavier metadata/text extraction — only if pypdf proves insufficient. JVM dependency; skip by default. |
| TruFor (CVPR 2023, image forgery localization) | ⚠️ research code — verify license, often non-commercial | Optional: manipulated-invoice *image* forensics (stamped logos, edited amounts). Skip if time-tight; it is a bonus beyond the 12 rules, not a dependency. |

Verified format fact used by `corpus/generators/common.py`: Tunisian IBAN = **24 characters**, `TN59` check digits, 2-digit bank code + 3-digit branch (ISO 13616/TN). The generators mint structurally-valid but entirely fake RIB/IBANs — synthetic accounts only.

## Layer 6 — Evaluation and serving

| Project | License | Role |
| --- | --- | --- |
| scikit-learn | BSD-3 ✅ | Metrics: precision/recall/FP-rate on the held-out set; confusion export for EVIDENCE.md. |
| [promptfoo](https://github.com/promptfoo/promptfoo) | MIT ⚠️ (verify on clone) | Prompt-regression suite for the forensics agent: golden cases + injection-adversarial cases must keep passing after any prompt edit. |
| [ollama](https://github.com/ollama/ollama) | MIT ✅ | Local model floor (the pinned ~2 GB 3B model AiSOC ships) — offline demo guarantee. |
| LangGraph + LiteLLM | MIT ⚠️ (verify) | Already inside AiSOC — we use, not vendor, them. |
| MISP / OpenCTI | AGPL-3.0 ⚠️ | **Do not vendor** (AGPL viral scope, zero hackathon benefit). Reference-only for how TI feeds are shaped, if we fake a TI feed in-demo. |

## Originality delta (upstream vs. ours — the honest split, cited in the report)

| Component | Source | Status |
| --- | --- | --- |
| Ingest, rule engine, fusion, agent funnel, ledger, console | AiSOC upstream | untouched, credited in NOTICE + DISCLOSURE |
| Threat definition (AI-generated phishing + invoice fraud vs Tunisian orgs, FR / ar-TN / Arabizi) | **ours** | the rescope itself |
| 12 Tunisian detection rules + seed list + replay fixtures | **ours** | logic patterns studied from Sigma; no wholesale ports |
| Synthetic bilingual corpus + generators | **ours** | LLM-assisted generation, disclosed; zero real captures shipped |
| 5 runtime prompts (4 swarm slots + investigator) + Content-Forensics service | **ours** | the graded Innovation layer |
| FP/FN harness, held-out freeze discipline, post-mortems | **ours** | the graded Evidence layer |
| Optional scorers (Binoculars, TunBERT, pypdf, CAMeL) in forensics features | OSS integrations | off-switchable, disclosed |

## Integration map (what lands where, owned by which build agent)

| OSS | Lands in | Owner lane | Phase |
| --- | --- | --- | --- |
| AiSOC fork | repo root (vendored upstream) | dev-spine (config) / editor-orchestrator (merge) | B1 |
| Sigma logic patterns | `detections/tn-src/*.yml` (our 12 rules) | dev-spine | B2 |
| TunBERT / CamemBERT / Binoculars | `services/forensics/features/` (optional scorers, off-switchable) | dev-forensics | B2 |
| Nazario / dialect corpora | generators' pattern sources only (`corpus/generators/patterns.md` notes) | dev-forensics | B2 |
| pypdf | `services/forensics/attachments.py` (invoice metadata signals) | dev-forensics | B2 |
| scikit-learn | `eval/harness.py` | editor-evalqa | B3 |
| promptfoo | `eval/prompts/` regression cases | editor-evalqa | B3 |
| Ollama + pinned model | bring-up script `scripts/bringup.sh` | dev-spine | B1 |

## License-compliance checklist → `docs/DISCLOSURE.md` (spec-book rule: disclose all external models/APIs/datasets)

- [ ] Platform: AiSOC — MIT, fork URL + upstream commit hash we pinned.
- [ ] Models: local 3B model via Ollama (name + quantization); any hosted LLM used for corpus **generation** (name + "generation only, never in the detection path" if true); TunBERT/CamemBERT/Binoculars if shipped.
- [ ] Datasets: "100% synthetic, generated by `corpus/generators/*`" + generator descriptions; any external reference set used for sanity checks, labeled as non-ours.
- [ ] Rule sources: Sigma DRL attribution note if any logic was ported.
- [ ] License files kept: upstream LICENSE untouched; NOTICE section added with our additions under the same MIT for the fork.
