# Repo critique — findings, fixes, known gaps (session-5)

Every item below was reproduced locally. "Fixed" items have a regression test that
**fails on the original code** (verified by stashing the fix); "Open" items are stated
plainly. Tests: `python eval/run_ood.py`, `python services/sysmon_triage/tests/test_sysmon_triage.py`.

## 0. Scope: what the product is for

The target is **Sysmon endpoint telemetry** with the triage → debate (prosecution vs
defense) → forensics → investigation workflow. The repo's own layer (12 rules, corpus,
forensics service) targeted **phishing/invoice fraud** — a different problem. Sysmon
*ingest* is handled by the vendored AiSOC (`services/connectors/.../windows_event.py`,
`services/ingest`), and the vendored engine already ships ~3,000 rules (≈860 Sysmon-
oriented). The phishing layer is kept but **deprecated**; it is not on the Sysmon path.
New work: `services/sysmon_triage/`, `prompts/sysmon/`.

## 1. Evidence was circular (Open — structural)

`P=1.0 R=1.0 FPR=0.0` on 898 rows measured the generator, not the detector: the corpus
templates hard-code the exact phrases `markers.py` searches for, and the "held-out" split
comes from the same generator (the docs admit "same-generator caveat"). Rows also carry
the answer-key features (`attachment_meta`, `claimed_company`, `bulk.replay`). Hand-written
cases the generator never produced exposed 6 of 8 probes misbehaving.
**Mitigation shipped:** `eval/ood_cases.json` + `eval/run_ood.py` (hand-written, with
honest `known_gap` cases). **Still needed:** real public Sysmon data (e.g. community EVTX
attack samples) — blocked in this session by an unapproved repo-access request.

## 2. Verified bugs — Fixed (each has a failing-first test)

| # | Defect | Effect |
| - | - | - |
| 1 | `bringup.sh` claimed "stdlib-only" but the engine imports `structlog`/`pydantic`; bare `python` | Fresh clone died in 0.2 s with a traceback. Now: `requirements.txt`, dep check with a clear message, `python3`. |
| 2 | `.env.example` `AISOC_SWARM_MAX_AGENTS=3` | Swarm slices `HYPOTHESES[:cap]`; the only **benign** hypothesis is last ⇒ the **defense side of the debate was silently deleted**; a legit Veeam/VSS job escalates as ransomware. Default now 5; test proves the failure mode. |
| 3 | Substring marker matching | `rib` fired inside "contribution"; now token-boundary matched. |
| 4 | `rib : tn` / `iban : tn` / `nos coordonnées bancaires` in the "bank-detail-change" list | Any legit invoice printing its own RIB fired the high-severity redirect rule; the FP-trap only passed because the generator wrote "RIB habituel :". |
| 5 | Rule 11 `aujourd'hui` + `direction` | Ordinary HR memos fired. |
| 6 | `_credpost_external` never consulted the seed list (its docstring says it must) | Real bank OTP mail linking to biat.tn fired a **critical** rule. (My first fix also trusted the sender's own domain — the fixtures caught that: a phisher's sender domain is its harvest host.) |
| 7 | Typosquat edit-distance 2 against 3-letter seeds (`atb.tn`, `bna.tn`) | Matches half the namespace (`ste.tn`, `uib.tn`). Short seeds now exact/homoglyph/brand-infix only. |
| 8 | Reply-To compared as raw strings | `A B <a@corp.tn>` and subdomains reported as mismatches (both services). |
| 9 | Forensics S7 split on "action" with "form" substring | "information… transaction… link" ⇒ "credential form". Now needs a real `<form … action=URL>`. |
| 10 | Forensics S1 fired on any "password" mention | Bank "never share your password" notices flagged. Needs a link and no warning context. |
| 11 | Injection scanner exact-lowercase substrings | Whitespace, French, tag-spoof bypasses. Now NFKC + zero-width + whitespace normalised. |
| 12 | Swarm technique match is exact-ID | Sigma rules emit `T1003.001`, hypotheses list `T1003` ⇒ technique corroboration never landed. Parent IDs now added in the bridge (vendor untouched). |

## 3. Detection gaps — measured

- **Stock corpus is silent on LSASS access with `GrantedAccess` 0x1010/0x1410** from an
  unknown binary (Mimikatz default) unless a dbghelp/dbgcore CallTrace is present.
  Closed by one narrowly-scoped native rule `det-sysmon-001`.
- **Swarm roster has no ingress-tool-transfer / dropper / persistence / defense-evasion
  hypothesis**: `certutil -urlcache` from an external IP is argued as "insider exfil".
  Verdicts there land on `suspicious/low` (human review) — honest but not insightful. (Open.)
- Rule 12 (bulk lures) detects *bulk mail*, so every legitimate newsletter is a hit by
  construction; the harness credits it from a row-declared `bulk` plan. (Open, phishing layer.)
- Recall gaps on English / reformulated / Arabic-script-only phishing are recorded as
  `known_gap` cases, deliberately not tuned for.
- Injection scanner still misses letter-spaced `i g n o r e` (known_gap).

## 4. What is honest about the Sysmon triage

- Fully offline and deterministic; every verdict says `mode: deterministic-offline (no LLM)`.
  The prompts in `prompts/sysmon/` are the *contract for an LLM variant*, not something
  the offline path executes.
- Score thresholds are calibrated to the swarm's real score scale (one keyword = 0.2),
  not the 0–1 range it could emit. They were set from five hand-written events — they are
  **uncalibrated against real telemetry** and should not be quoted as accuracy.
- Forensics can raise a case ("possible detection gap") but never close one; the defense
  cannot outvote forensic indicators or injection text in the event.

## 5. Housekeeping

README had a duplicated "Boot order" section and "99 files"; vendoring ~16k files (173 MB)
makes the repo heavy (a submodule/pinned subtree would do); `replay.py` prints
"stock+tn ruleset" while the engine actually loads only the 12 TN rules (cosmetic, open).
