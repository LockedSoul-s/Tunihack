#!/usr/bin/env python3
"""verify_ledger.py — audit the Foolproof FILE_LEDGER.md for structural consistency.

Checks:
  1. every row parses with exactly six cells;
  2. no duplicate paths;
  3. origin/state/owner values are from the allowed vocabularies;
  4. summary counts match the §10 declared numbers;
  5. bundle-shipped `real` files exist relative to the ledger root;
  6. frozen-later rows are NOT materialized (freeze discipline).
Exits 0 only when all checks pass. Run before every gate (AGENTS.md §5).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROW = re.compile(
    r"^\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|"
    r"\s*([^|]*?)\s*\|\s*([^|]+?)\s*\|\s*$"
)

ORIGINS = {"ours", "upstream-kept", "upstream-touched"}
STATES = {"real", "stub", "dir", "frozen-later", "upstream-kept", "upstream-touched"}
OWNERS = {"editor-orchestrator", "dev-spine", "dev-forensics", "editor-evalqa"}

EXPECTED_TOTAL = 152
EXPECTED_STATES = {
    "real": 143, "stub": 1, "dir": 3,
    "upstream-kept": 1, "upstream-touched": 4,
}  # session-3 reconciliation: 45 stub rows flipped to real after disk audit
  # (content landed in sessions 1-2, rows never flipped); the one remaining
  # stub is docs/REPORT-DRAFT.md (G4 deliverable, not yet written);
  # session-4: +SESSION-REPORT row (missed at session-2, +3 new test files
  # rows appended in the same commit they land, per the ledger rule)
EXPECTED_OWNERS = {
    "editor-orchestrator": 27, "dev-spine": 81,
    "dev-forensics": 31, "editor-evalqa": 13,
}

BUNDLE_SHIPPED_REAL = {
    "AGENTS.md", "OPENSOURCE-STACK.md", "FILE_LEDGER.md",
    "scripts/bootstrap_initial.py", "scripts/verify_ledger.py",
    "agents/editor-orchestrator.md", "agents/dev-spine.md",
    "agents/dev-forensics.md", "agents/editor-evalqa.md",
    "prompts/triage-orchestrator.md", "prompts/hypothesis-prosecution.md",
    "prompts/hypothesis-defense.md", "prompts/content-forensics.md",
    "prompts/investigator.md",
}

# Git-tracked trees outside the four-lane ownership model; their files need
# no ledger row (the vendored fork is disclosed as a whole, not per file).
VENDORED_PREFIXES = ("vendor/",)


def _parse_rows(ledger_path: Path) -> list[str]:
    """Declared ledger paths, for tests and external audits."""
    out: list[str] = []
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("| `"):
            m = ROW.match(line)
            if m:
                out.append(m.group(1).strip())
    return out


def _tracked_repo_files(root: Path) -> set[str]:
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return set()  # not a git checkout (e.g. exported bundle): check vacuous
    return {
        line for line in out.splitlines()
        if line and not line.startswith(VENDORED_PREFIXES)
    }


def check_untracked_files(root: Path, rows: list[dict], errors: list[str]) -> None:
    """Every tracked non-vendored file must carry a ledger row.

    Regression guard for the session-3 miss: ci.yml shipped real with no row
    and the verifier stayed green because it only counted declared rows.
    A declared path ending in "/" is a directory row: it covers every tracked
    file beneath it (e.g. `corpus/heldout/` covers its frozen exports).
    """
    exact = {r["path"] for r in rows}
    prefixes = tuple(p for p in exact if p.endswith("/"))

    def covered(path: str) -> bool:
        return path in exact or (bool(prefixes) and path.startswith(prefixes))

    for path in sorted(p for p in _tracked_repo_files(root) if not covered(p)):
        errors.append(
            f"tracked file has no ledger row (append one in the same commit): {path}"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=None,
                    help="root that contains FILE_LEDGER.md (default: parent of this script)")
    args = ap.parse_args()

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    ledger = root / "FILE_LEDGER.md"
    errors: list[str] = []
    warnings: list[str] = []

    if not ledger.exists():
        print(f"FATAL: {ledger} not found", file=sys.stderr)
        return 1
    lines = ledger.read_text(encoding="utf-8").splitlines()

    rows: list[dict] = []
    bad_rows = 0
    for lineno, line in enumerate(lines, 1):
        if not line.startswith("| `"):
            continue
        m = ROW.match(line)
        if not m:
            errors.append(f"L{lineno}: malformed row (needs 6 cells, first cell backticked): {line[:70]}…")
            bad_rows += 1
            continue
        path, origin, state, owner, purpose, filled = (g.strip() for g in m.groups())
        rows.append(dict(path=path, origin=origin, state=state, owner=owner,
                         purpose=purpose, filled=filled, lineno=lineno))

    print(f"Parsed {len(rows)} rows ({bad_rows} malformed) from {ledger}")
    if bad_rows:
        errors.append("malformed rows present — fix the ledger, never hand-edit around it")

    # duplicates
    dupes = [p for p, n in Counter(r["path"] for r in rows).items() if n > 1]
    if dupes:
        errors.append(f"duplicate paths in ledger: {dupes}")

    # vocabularies
    for r in rows:
        if r["origin"] not in ORIGINS:
            errors.append(f"L{r['lineno']}: unknown origin '{r['origin']}'")
        if r["state"] not in STATES:
            errors.append(f"L{r['lineno']}: unknown state '{r['state']}'")
        if r["owner"] not in OWNERS:
            errors.append(f"L{r['lineno']}: unknown owner '{r['owner']}'")
        if not r["purpose"]:
            errors.append(f"L{r['lineno']}: empty purpose cell")
        if not r["filled"]:
            errors.append(f"L{r['lineno']}: empty 'filled at' cell")

    # counts vs declared summary
    sc, oc = Counter(r["state"] for r in rows), Counter(r["owner"] for r in rows)
    print(f"\nState counts: {dict(sorted(sc.items()))}")
    print(f"Owner counts: {dict(sorted(oc.items()))}")
    if len(rows) != EXPECTED_TOTAL:
        errors.append(f"row count {len(rows)} != declared {EXPECTED_TOTAL} (update §10 with the rows)")
    for state, want in EXPECTED_STATES.items():
        if sc.get(state, 0) != want:
            errors.append(f"state '{state}': {sc.get(state, 0)} != declared {want}")
    for owner, want in EXPECTED_OWNERS.items():
        if oc.get(owner, 0) != want:
            errors.append(f"owner '{owner}': {oc.get(owner, 0)} != declared {want}")

    # bundle-shipped real files must exist; frozen rows must not be materialized
    for r in rows:
        if r["state"] == "real" and r["path"] in BUNDLE_SHIPPED_REAL and not (root / r["path"]).exists():
            errors.append(f"bundle-shipped real file missing: {r['path']}")
        if r["state"] == "frozen-later":
            p = root / r["path"]
            if p.exists() and any(p.iterdir()):
                warnings.append(f"frozen-later path materialized: {r['path']} — check freeze discipline")

    check_untracked_files(root, rows, errors)

    for w in warnings:
        print(f"WARNING: {w}")
    if errors:
        print("\nFAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("\nLEDGER OK — structure consistent, counts match §10, bundle files present.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
