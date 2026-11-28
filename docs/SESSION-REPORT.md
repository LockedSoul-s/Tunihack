# Session Report — Buildplane close-out & first push

**Date:** 2026-11-28 · **Author of this report:** orchestrator lane · **Commits authored by:** med wissem benkhoud <mohamedwissem.benkhoud@enicar.ucar.tn>
**Scope of this document:** what was actually done in the closing session (gate verification → bundle preparation → push), the exact git history now on GitHub, and — per the honesty charter — an unvarnished list of what this repo is still missing.

Every number below was re-emitted by the tooling the same day it was written. Nothing here is cited from memory.

---

## 1. Pre-push verification (all gates re-run before any commit)

| Gate | Command | Result |
| --- | --- | --- |
| Ledger consistency | `python scripts/verify_ledger.py` | exit 0 — "structure consistent, counts match §10, bundle files present" |
| Rule replay | `bash detections/tn-src/replay_tn.sh` | exit 0 — 12/12 fixtures correct through the real engine; report → `detections/tn-src/replay-report.json` |
| Eval harness | `python eval/harness.py` | exit 0 — `{"dev": {"precision": 1.0, "recall": 1.0, "f1": 1.0, "fpr": 0.0}, "confusion": {"tp": 300, "fp": 0, "tn": 300, "fn": 0}, "replay": "12/12"}` |
| Forensics tests | `test_verdict_schema.py` + `test_injection_resistance.py` + `test_offline_floor.py` | exit 0 — 6/6 green |

**Honest reading of the dev-split score** (repeated here because it matters): P=R=F1=1.0 on `corpus/dev/` is a **template-alignment artifact** — the corpus generator and the 12 rules were written against the same threat definitions, so dev-set perfection is expected and claims nothing about real-world performance. Real performance claims are deferred to the held-out split, which is generated only after the rules freeze (see §5).

---

## 2. Preparation performed before the first commit

The working tree was not push-ready as it stood. Changes made in this session, in order:

1. **Stray duplicate removed** — a root-level `dev/` directory (`messages.jsonl` + `manifest.json`, byte-identical to `corpus/dev/`) existed outside the ledger's path map. Deleted: untracked structure is a contract violation, and the ledger owns `corpus/dev/`.
2. **Root `.gitignore` created** (the ledger's `.gitignore` row promised this file; it did not exist at the root because the upstream root lives under `vendor/aisoc/`). It ignores:
   - generated outputs — `corpus/dev/`, `eval/metrics/` (deterministically regenerable; judges re-run the harness instead of trusting committed JSONs);
   - secrets — `.env`, `.env.*` (with `!.env.example`);
   - Python noise — `__pycache__/`, `*.pyc`, tool caches;
   - `vendor/aisoc/.git/` — critical: the vendored clone carried its own 41 MB git history, which would otherwise have been staged as an embedded-repo gitlink and shipped broken.
3. **Vendored snapshot materialized** — `vendor/aisoc/.git` removed so the AiSOC fork stages as 15,862 plain files. The upstream pin (`88764b290978829d1d7eaf56c59520fe2f29a2fa`, beenuar/AiSOC, MIT) was already the snapshot HEAD and is now **written into `docs/DISCLOSURE.md`**, replacing the `<pinned commit hash>` placeholder. The `<pinned ~2-3B model>` placeholder was replaced with an honest row: **no external/local LLM is integrated yet** — forensics verdicts are offline heuristics (`binoculars_score: null`), with Binoculars/TunBERT marked planned and license-check-before-ship.
4. **Contributor identity set** for the repo: `med wissem benkhoud <mohamedwissem.benkhoud@enicar.ucar.tn>`, per explicit instruction. **No `Co-authored-by` trailer anywhere** — verified against the final history.
5. **Pre-commit sanity checks** — staged tree scanned for tokens (none), file counts confirmed (15,862 vendor + 99 ours = 15,961), no gitlink entries (mode 160000) remained, no ignored paths staged.

---

## 3. The exact git history (now on GitHub)

```
721aa1a  orchestrator: push landed on LockedSoul-s/Tunihack; log resolution note
         docs/lane-orchestrator.md | 1 +            2026-11-28 20:11:50 +0000
d226984  orchestrator: log push-blocked note (target repo missing, PAT cannot create repos)
         docs/lane-orchestrator.md | 1 +            2026-11-28 19:59:54 +0000
cf4c207  orchestrator: initial bundle - 12-rule TN detection suite, synthetic corpus,
         forensics service, eval harness, vendored AiSOC snapshot @88764b2
         (FILE_LEDGER 130 rows, verify exit 0; replay 12/12; harness P=1.0 R=1.0
         FPR=0 on dev split; forensics tests 6/6)
         15,961 files, 2,938,841 insertions        2026-11-28 19:58:53 +0000
```

All three commits authored by **med wissem benkhoud** only. The two lane-log commits are intentionally tiny and append-only (contract: lanes append rows, never delete). The initial bundle is one commit by design — the ledger itself defines "the initial commit" as the unit that materializes the stub map.

**Push result (verified against the remote, not assumed):**
- `refs/heads/main = 721aa1a`, HEAD matches local `master` exactly.
- Spot-checked files on the remote via the API: `detections/tn-src/replay-report.json`, `FILE_LEDGER.md`, `services/forensics/app.py`, `eval/harness.py`, `docs/DISCLOSURE.md` — all present (HTTP 200).
- Target: `https://github.com/LockedSoul-s/Tunihack` — **private at push time**.

---

## 4. The push saga (recorded because the diagnosis was not obvious)

Getting the bundle onto GitHub took three tokens and several failed attempts. The failures were **not** a firewall — every attempt received a well-formed GitHub server response:

| Attempt | Token type | Symptom | Actual cause |
| --- | --- | --- | --- |
| 1 | fine-grained PAT | push → 403 "Write access to repository not granted"; `POST /user/repos` → 403 "Resource not accessible by personal access token"; repo → 404 | **The repository did not exist**, and the token lacked the *Administration* permission to create it. (It could write to the 3 existing repos — proven with `ls-remote` — but there was nothing at the Tunihack URL.) |
| 2 | second fine-grained PAT | identical errors | identical cause — the two tokens had the same permission profile |
| 3 | classic PAT (`repo` scope) | — | **succeeded**: by then the empty `Tunihack` repo existed; classic token + empty repo = clean first push |

The "firewall" hypothesis was ruled out on evidence: a firewall produces timeouts or refused connections, never GitHub's own 403/404 JSON and error strings. The repo-creation 403 is GitHub denying the *Administration* action to fine-grained tokens that don't declare it.

**Security post-mortem:** four credentials ended up pasted in chat (two fine-grained PATs, one classic PAT with `admin:org`/`workflow`/`delete:packages`, plus a personal email address). The classic token in particular is powerful. **All tokens used in this session should be rotated now that the push is done.** No token was written to any file in the repo; the remote URL persisted locally contains no token (pushes were done with inline URLs).

---

## 5. What the project is still lacking (the honest list)

Per the honesty charter, gaps are stated bluntly. State of the 130 ledger rows as verified today: **51 real · 19 stubs-with-real-content · 27 stubs-that-are-placeholders (<600 B) · 24 stub files missing from disk entirely · 3 dir placeholders · 1 frozen-later · 8 upstream-touched · 2 upstream-kept** (counts: orchestrator 1 stub, dev-spine 41, dev-forensics 22, editor-evalqa 6).

1. **No held-out evaluation — the headline gap.** `corpus/heldout/` is the ledger's single `frozen-later` row and does not exist. Until the rules freeze and `scripts/freeze-heldout.sh` runs, **there is no defensible performance number for this detector.** The dev-split 1.0s are an artifact (§1) and must not be quoted as capability.
2. **24 ledger-promised fixture files don't exist on disk** — phish/benign pairs for several rules (e.g. `tn-sender-domain-typosquat`, `tn-domain-young`, `tn-spf-pass-but-typosquat`, …). Replay is 12/12 only because the compiled ruleset maps onto the det-tn-XXX fixture layout; the slug-named rows are annotated as superseded, but the files were never materialized.
3. **`scripts/bringup.sh` is a 228-byte stub** (and the G1 story — "make up green, data flows through real ingest" — is therefore not demonstrated from a fresh clone). `make up` has not been run end-to-end in this session; only the replay path was exercised.
4. **Submission documents are placeholders:** `README.md` (4.5 KB draft, needs run-procedure finalization), `docs/EVIDENCE.md` (231 B stub), `docs/REPORT-DRAFT.md` (240 B stub). The Evidence section the organisers require (methodology, unseen-case results, FPs, ≥1 FN with explanation) **cannot be written yet** — it depends on #1.
5. **The runtime agent swarm (Plane B) is not wired.** The forensics service runs offline heuristics only (`features_available: ["local_llm"]`, LLM scorers off by default). The triage/prosecution/defense/investigator orchestration over upstream primitives is deferred and recorded as such in the lane log.
6. **No CI.** The ledger assigns CI/Makefile/root files to the orchestrator; no workflow exists yet to keep `ruff`/mypy/ledger checks green on future pushes.
7. **Repo is private.** If the submission requires judge access, visibility must be flipped manually.
8. **Disclosure incompleteness (small but real):** the Binoculars/TunBERT/pypdf/CAMeL rows still carry "license: TBD/verify" markers, and `scripts/freeze-heldout.sh` itself is not yet written (it is referenced by the contract before G3).
9. **Timeline pressure is self-inflicted and documented:** the plan's clock (G2 at H+8, G3 at H+12) has no recorded anchor against this session; lane logs carry H+0 entries only. Treat the gate schedule as un-started rather than in-progress.

**What is genuinely solid:** the 12 TN rule sources compile; the 600-row synthetic corpus (300 phish / 300 benign, fr=489 / mixed=76 / arabizi=35, seed 2026, `gen_model=foolproof-templates-1.0`) reproduces deterministically; the replay path runs through the real engine; the FP-trap class (`invoice_rib_unchanged`, 72 rows) is silent as designed; the forensics service has a JSON verdict schema, prompt loading, PDF metadata features, and injection-resistance tests that actually failed once and were fixed; the ledger machine (130 rows, verifier exit 0) is intact and enforced.

---

## 6. Next session's queue (in dependency order)

1. Fill the 24 missing fixture pairs (dev-spine) → replay covers all 12 rules under the slug layout too.
2. Write `scripts/freeze-heldout.sh`; freeze rules; generate held-out; re-run harness → **first honest metrics** land in `eval/metrics/`.
3. Fill `README.md` (run-from-clone procedure incl. `make up` + harness) and start `docs/EVIDENCE.md` from harness output only.
4. Wire the runtime swarm over upstream primitives (Plane B) with `AISOC_TRIAGE_CONCURRENCY=1`.
5. Add CI (ruff + mypy + `verify_ledger.py` + replay smoke) so the next push is self-checking.
6. Rotate the leaked tokens (user action, five minutes).

---

*This report was produced by the orchestrator build agent (OpenHands) working the Foolproof repo contract; all figures were re-emitted from tooling on 2026-11-28.*
