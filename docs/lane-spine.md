# Lane log — dev-spine

Format per AGENTS.md §8 — append one line per hour:
`HH:MM done: ... | next: ... | blocked: none`

## H+0

- 19:35 done: seeds 43 DNS-verified (12 rejected quarantined), 12 rule YAMLs, markers.py trilingual, compile.py -> compiled/tn_ruleset.json (histogram 1c/4h/5m/2l) | next: pipeline + replay | blocked: none
- 19:50 done: tn_pipeline.py enrichment + real-engine load; FP fixed (rule-4 bank-detail-change assertion + marker dedupe); replay.py 12/12 through DetectionEngine; cross-sweep 12x12 clean; replay_tn.sh green | next: corpus ingest (forensics hands off) | blocked: none
- 20:05 done: dev corpus 600 rows through real engine TP=300 FN=0 FP=0 (dev-only claim; heldout after freeze); FP-trap root cause = bare tn59/tn32/tn07 IBAN prefixes, removed from BANK_DETAIL_CHANGE; ledger §3b appended (31 rows, 24 slug rows superseded), verify_ledger.py exit 0 | next: evalqa harness consumes replay-report | blocked: none
