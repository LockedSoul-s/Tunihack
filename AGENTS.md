# Instructions for anyone (or any agent) working in this repository

**Read `docs/HANDOFF.md` first.** It is the runbook: what the project is, the owner's hard rules, how to verify the
baseline, the remaining gaps with exact files and "done when" checks, and the traps already hit.

The rules that matter most, repeated because they are easy to get wrong:

1. **No tool or assistant attribution** in commits (messages, author, committer), docs or code. Commit as
   `med wissem benkhoud <mohamedwissem.benkhoud@enicar.ucar.tn>`.
2. **Do not push** unless the owner asks *and* it can work; never force-push, never push `main`. Deliver as a git bundle.
3. **No credentials** in chat-derived files, commits or remote URLs. Never commit `vendor/aisoc/.env`.
4. **Verify before claiming**: `bash scripts/verify.sh` (python) and, in `vendor/aisoc/apps/web`, `npx tsc --noEmit -p .`
   and `npx vitest run`. New guardrail tests must be mutation-checked.
5. **Ask before** doing anything on the owner's list of pending decisions (`docs/HANDOFF.md` section 2).
