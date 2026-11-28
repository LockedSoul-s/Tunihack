# Baselines (owner: editor-evalqa)

What we compare against, and what we honestly could NOT run this session.

## Run baselines

| Baseline | Status | Where |
| --- | --- | --- |
| Our 12-rule TN ruleset (through the real engine) | **run** | `eval/metrics/dev-metrics.json`, `heldout-metrics.json` |
| FP-trap class (legit invoice naming its own unchanged RIB) | **run** | `eval/metrics/fp-trap.json` |
| Content-Forensics verdict cases (golden + injection-resistance) | **run** | `eval/metrics/prompt-cases.json` via `eval/run_prompt_cases.sh` |

## External AI-text baselines — NOT run, and why

| Baseline | Status | Honest reason |
| --- | --- | --- |
| Binoculars (ICML 2024) | not run | weights not vendored; license row still `verify` in `docs/DISCLOSURE.md`; wrapper exists and reports `unavailable` (`services/forensics/features/binoculars_scorer.py`) |
| Fast-DetectGPT | not run | same licensing/shipping questions; no offline weights on host |
| TunBERT dialect score | not run | weights not present; license verification pending |

**No number for any of these appears anywhere in this repo.** When (if) the
license check passes and weights are vendored, the wrappers gate them on
(`config.binoculars_available()`), and the harness gains a baseline column —
not before.

## What the report must therefore claim

Only what `eval/metrics/*.json` emits: our ruleset's dev/held-out confusion
matrices, per-rule support, the FP-trap result, replay provenance, and the
prompt-case suite result. Every performance comparison to external detectors
is future work, stated as such.

## Reproduce

```bash
bash eval/run_prompt_cases.sh   # golden + adversarial -> eval/metrics/prompt-cases.json
python eval/harness.py          # dev + heldout + fp-trap + replay -> eval/metrics/
```

