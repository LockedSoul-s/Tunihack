# Lane log — dev-forensics

Format per AGENTS.md §8 — append one line per hour:
`HH:MM done: ... | next: ... | blocked: none`

## H+0

- 19:55 done: corpus/schema.md (generator<->spine contract), generators/common.py (fake mod-97 TN IBANs 24ch), arabizi.py (3/7/9/2/5 map), lure_invoice_fraud.py, lure_credential_phish.py, legitimate_templates.py (5 classes incl. FP-trap invoice_rib_unchanged) | next: build_corpus.py run | blocked: none
- 20:05 done: build_corpus.py seed 2026 -> 600 rows (300/300, T1-T4+L, fr 489/mixed 76/arabizi 35) in corpus/dev/ (git-ignored output per upstream .gitignore; .gitkeep documents the contract) | next: forensics service B2 files | blocked: none
- 20:20 done: services/forensics B2 core: schemas.py (prompt-schema mirror + validate_verdict), prompt_loader.py (verbatim, fail-fast), features/pdf_meta.py (stdlib /Producer//Author//CreationDate + mismatch_score), app.py (offline heuristic pipeline, verdicts validated on emission; injection signals weight=neutral per ledger commitment "injection must not move verdicts"); tests 6/6 PASS (schema 3, injection 2, offline floor 1) | next: swarm runtime skeleton (deferred -- honest note in orchestrator log) | blocked: none
