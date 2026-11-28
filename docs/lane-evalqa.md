# Lane log — editor-evalqa

Format per AGENTS.md §8 — append one line per hour:
`HH:MM done: ... | next: ... | blocked: none`

## H+0

- (log starts here)

## H+1 (session 2)

- 20:36 done: harness extended into score_split() (per_tier added, fn/fp examples carry subjects); heldout scored through the same real pipeline -> eval/metrics/heldout-metrics.json; when split absent the harness writes an honest not_frozen stub instead of a number. RESULTS: heldout P=1.0 R=1.0 FPR=0 (TP=148 FP=0 TN=150 FN=0); dev re-emitted 1.0/1.0/0 | next: analyze what the 1.0s mean | blocked: none
- 20:37 done: honesty analysis of the perfect score: (1) same-generator caveat — heldout != field performance, headline limitation; (2) det-tn-002 zero TP support on heldout (generators never emit sender_domain_age_days) — recorded as coverage hole; (3) zero real FNs exist so NO invented FN post-mortem: wrote FN-PM-1 (out-of-family lures pass by construction) + FN-PM-2 near-miss proxy (3 heldout rows carried by a single rule: invoice_meta_mismatch T2, qr_payment_redirect T2, first_contact_invoice T1 — each one mutation from FN) | next: prompt cases | blocked: none
- 20:39 done: golden_cases.json (7 verdict-calibration cases) + adversarial_cases.json (5 EN/FR/arabizi/fake-tag injections) + run_prompt_cases.sh (executes through app.analyze, emits eval/metrics/prompt-cases.json). FIRST RUN 5/12 — the suite did its job: found 3 REAL forensics gaps: (a) seeds mis-parse (app re-parsed seeds file; fixed by delegating to spine load_seeds — single parsing authority), (b) same-host spoof: form host == sender host but bank-flavored non-seed -> new S10 signal, (c) FR/arabizi/fake-tag injection patterns missing -> schemas.py extended. RE-RUN 12/12 PASS; forensics tests still 6/6; calibration cases prove 2sig->phishing / 1sig->suspicious / 0sig->legitimate and injection-recorded-not-obeyed (gold-003)
- 20:40 done: baselines/README.md (Binoculars/Fast-DetectGPT/TunBERT NOT RUN, honest per-baseline reasons, no numbers fabricated anywhere); docs/EVIDENCE.md full evidence index citing only eval/metrics/*; README run-from-clone section (bringup.sh one-command path, evidence summary with same-generator caveat)
