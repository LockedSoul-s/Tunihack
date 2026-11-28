# Lane log — dev-spine

Format per AGENTS.md §8 — append one line per hour:
`HH:MM done: ... | next: ... | blocked: none`

## H+0

- 19:35 done: seeds 43 DNS-verified (12 rejected quarantined), 12 rule YAMLs, markers.py trilingual, compile.py -> compiled/tn_ruleset.json (histogram 1c/4h/5m/2l) | next: pipeline + replay | blocked: none
- 19:50 done: tn_pipeline.py enrichment + real-engine load; FP fixed (rule-4 bank-detail-change assertion + marker dedupe); replay.py 12/12 through DetectionEngine; cross-sweep 12x12 clean; replay_tn.sh green | next: corpus ingest (forensics hands off) | blocked: none
- 20:05 done: dev corpus 600 rows through real engine TP=300 FN=0 FP=0 (dev-only claim; heldout after freeze); FP-trap root cause = bare tn59/tn32/tn07 IBAN prefixes, removed from BANK_DETAIL_CHANGE; ledger §3b appended (31 rows, 24 slug rows superseded), verify_ledger.py exit 0 | next: evalqa harness consumes replay-report | blocked: none

## H+1 (session 2)

- 20:31 done: 24 slug fixture pairs filled real (arabizi-heavier independent second examples) — validated 12/12 through the real engine in one sweep before touching replay.py; replay.py extended with replay_slug() + slug sweep in main, report carries slug_pairs_proven=12, exit gate extended to slug_all_pass | next: bringup/demo scripts | blocked: none
- 20:33 done: bringup.sh (clone->green evidence path: version check, compile, replay, harness, 3 forensics tests, ledger; docker checked and honestly skipped when absent — stack demo is not the evidence path); demo-script.sh (4 beats driven by real pipeline + replay-report rationale; --video runbook <=3:00); both exit 0 | next: hand CI wiring to orchestrator | blocked: none
