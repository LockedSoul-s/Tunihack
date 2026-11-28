# Lane log — dev-forensics

Format per AGENTS.md §8 — append one line per hour:
`HH:MM done: ... | next: ... | blocked: none`

## H+0

- 19:55 done: corpus/schema.md (generator<->spine contract), generators/common.py (fake mod-97 TN IBANs 24ch), arabizi.py (3/7/9/2/5 map), lure_invoice_fraud.py, lure_credential_phish.py, legitimate_templates.py (5 classes incl. FP-trap invoice_rib_unchanged) | next: build_corpus.py run | blocked: none
- 20:05 done: build_corpus.py seed 2026 -> 600 rows (300/300, T1-T4+L, fr 489/mixed 76/arabizi 35) in corpus/dev/ (git-ignored output per upstream .gitignore; .gitkeep documents the contract) | next: forensics service B2 files | blocked: none
- 20:20 done: services/forensics B2 core: schemas.py (prompt-schema mirror + validate_verdict), prompt_loader.py (verbatim, fail-fast), features/pdf_meta.py (stdlib /Producer//Author//CreationDate + mismatch_score), app.py (offline heuristic pipeline, verdicts validated on emission; injection signals weight=neutral per ledger commitment "injection must not move verdicts"); tests 6/6 PASS (schema 3, injection 2, offline floor 1) | next: swarm runtime skeleton (deferred -- honest note in orchestrator log) | blocked: none

## H+1 (session 2)

- 20:34 done: freeze-heldout.sh real (refuses re-freeze exit 3, records ruleset sha256 c7cdb600… + build_corpus sha256 + freeze ts + seed 12026); EXECUTED with evalqa: 298 rows (148 phish / 150 benign) frozen ONCE, manifest.json written, is_synthetic restated per row | next: scorer floor | blocked: none
- 20:35 done: scorer floor: config.py (env-gated OFF-by-default, RAM floor 16GB via /proc/meminfo, capability_report), features/ai_text.py (measurable surface stats: TTR damped <20 tokens, url ratio, generic-phrase hits, specificity), binoculars/tunbert wrappers (available()-gated, ImportError->None, never fabricate scores); wired into app.analyze ai_authorship (binoculars_score/tunbert null while OFF) + features_available records *_unavailable honestly; tests 6/6 PASS | next: patterns.md + corpus init | blocked: none
- 20:35 done: corpus/patterns.md provenance (Nazario/DODa-adjacent/Enron/public-advisory sources table: what each informed, what was NOT taken), 6 pattern families mapped to generators/rules, honest limits section (frequencies are design choices; template reuse is why heldout != field perf); generators/__init__ package docstring; app.py sys.path fix for features dir (tests found the import gap — failing test first per §6)
