# DISCLOSURE.md — external models, APIs and datasets used by Foolproof

Spec-book rule: every external model/API/dataset is disclosed here, row
added the same day it is introduced. Fill every <> before G4.

| Kind | Name | License/Terms | Used for | In detection path? |
| --- | --- | --- | --- | --- |
| Platform | AiSOC (beenuar/AiSOC) @ 88764b290978829d1d7eaf56c59520fe2f29a2fa (vendored snapshot at `vendor/aisoc/`, upstream MIT; its runtime deps `structlog` + `pydantic` are installed explicitly in CI) | MIT | ingest, rules, fusion, agent funnel, ledger, console | yes |
| Local model | none integrated yet — runtime verdicts are offline heuristics (`features_available: ["local_llm"]`, `binoculars_score: null`); Binoculars/TunBERT rows below are planned, license check before ship | n/a | content-forensics scorer floor (planned) | no |
| Generation LLM | <filled only if used> | <terms> | corpus generation ONLY | no |
| Optional scorers | Binoculars / TunBERT / pypdf / CAMeL Tools | MIT (verify) / TBD / BSD-3 / MIT | forensics features, off-switchable | optional |
| Datasets | 100% synthetic — `corpus/generators/*` | ours | corpus | — |
| Reference-only | Nazario / DODa (CC BY-NC) / Enron | see OPENSOURCE-STACK.md | pattern study, nothing shipped | no |
