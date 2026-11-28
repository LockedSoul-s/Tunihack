#!/usr/bin/env python3
"""bootstrap_initial.py — materialize the Foolproof initial stub tree from FILE_LEDGER.md.

Creates every `stub` / `dir` row and every repo-side `real` file listed in
FILE_LEDGER.md, with owner/gate headers pulled from the ledger itself.
Never touches upstream AiSOC files, never overwrites existing content.
Safe to re-run. Read-only helpers: --dry-run.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROW = re.compile(
    r"^\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|"
    r"\s*([^|]*?)\s*\|\s*([^|]+?)\s*\|\s*$"
)

LANE_TEMPLATE = (
    "# Lane log — {lane}\n\n"
    "Format per AGENTS.md §8 — append one line per hour:\n"
    "`HH:MM done: ... | next: ... | blocked: none`\n\n"
    "## H+0\n\n- (log starts here)\n"
)

# Repo-side `real` files that bootstrap authors itself (bundle-shipped `real`
# files are expected to be copied from the bundle; bootstrap only warns).
REAL_REPO_CONTENT = {
    "NOTICE.md": (
        "# NOTICE\n\n"
        "Foolproof — TuniHack 12.0 Detection track.\n\n"
        "Built on AiSOC (https://github.com/beenuar/AiSOC), MIT License — vendored\n"
        "unchanged except the files listed in FILE_LEDGER.md §2 (upstream-touched,\n"
        "each signed off in its commit message).\n\n"
        "Our additions (`corpus/`, `detections/tn-src/`, `services/forensics/`,\n"
        "`eval/`, `prompts/`, `agents/`, `docs/`, `scripts/`) are released under\n"
        "the same MIT License.\n\n"
        "External models, APIs and datasets: see docs/DISCLOSURE.md.\n"
    ),
    "docs/DISCLOSURE.md": (
        "# DISCLOSURE.md — external models, APIs and datasets used by Foolproof\n\n"
        "Spec-book rule: every external model/API/dataset is disclosed here, row\n"
        "added the same day it is introduced. Fill every <> before G4.\n\n"
        "| Kind | Name | License/Terms | Used for | In detection path? |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| Platform | AiSOC (beenuar/AiSOC) @ <pinned commit hash> | MIT | ingest, rules, fusion, agent funnel, ledger, console | yes |\n"
        "| Local model | <pinned ~2-3B model via Ollama, name + quant> | <model license> | all four runtime agent slots | yes |\n"
        "| Generation LLM | <filled only if used> | <terms> | corpus generation ONLY | no |\n"
        "| Optional scorers | Binoculars / TunBERT / pypdf / CAMeL Tools | MIT (verify) / TBD / BSD-3 / MIT | forensics features, off-switchable | optional |\n"
        "| Datasets | 100% synthetic — `corpus/generators/*` | ours | corpus | — |\n"
        "| Reference-only | Nazario / DODa (CC BY-NC) / Enron | see OPENSOURCE-STACK.md | pattern study, nothing shipped | no |\n"
    ),
    "docs/lane-orchestrator.md": LANE_TEMPLATE.format(lane="editor-orchestrator"),
    "docs/lane-spine.md": LANE_TEMPLATE.format(lane="dev-spine"),
    "docs/lane-forensics.md": LANE_TEMPLATE.format(lane="dev-forensics"),
    "docs/lane-evalqa.md": LANE_TEMPLATE.format(lane="editor-evalqa"),
}

BUNDLE_SHIPPED = {
    "AGENTS.md", "OPENSOURCE-STACK.md", "FILE_LEDGER.md", "README.md",
    "scripts/bootstrap_initial.py", "scripts/verify_ledger.py",
    "agents/editor-orchestrator.md", "agents/dev-spine.md",
    "agents/dev-forensics.md", "agents/editor-evalqa.md",
    "prompts/triage-orchestrator.md", "prompts/hypothesis-prosecution.md",
    "prompts/hypothesis-defense.md", "prompts/content-forensics.md",
    "prompts/investigator.md",
}


def parse_ledger(text: str) -> list[dict]:
    rows = []
    for lineno, line in enumerate(text.splitlines(), 1):
        m = ROW.match(line)
        if not m:
            continue
        path, origin, state, owner, purpose, filled = m.groups()
        rows.append({
            "path": path, "origin": origin.strip(), "state": state.strip(),
            "owner": owner.strip(), "purpose": purpose.strip(),
            "filled": filled.strip(), "lineno": lineno,
        })
    return rows


def stub_header(row: dict) -> str:
    if row["path"].endswith((".py", ".sh")):
        c = "#"
    elif row["path"].endswith(".md"):
        return (
            f"> **LEDGER STUB** — owner: {row['owner']} · filled at: {row['filled']}\n"
            f"> Purpose: {row['purpose']}\n\n"
            f"TODO({row['owner']}): implement per role file; delete this header when real content lands.\n"
        )
    else:
        c = "%"
    return (
        f"{c} LEDGER STUB — owner: {row['owner']} · filled at: {row['filled']}\n"
        f"{c} Purpose: {row['purpose']}\n"
        f"{c} TODO({row['owner']}): implement per role file; remove this header when real content lands.\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".", help="fork root (default: cwd)")
    ap.add_argument("--ledger", default="FILE_LEDGER.md")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    ledger_path = root / args.ledger
    if not ledger_path.exists():
        print(f"FATAL: ledger not found: {ledger_path}", file=sys.stderr)
        return 1
    rows = parse_ledger(ledger_path.read_text(encoding="utf-8"))
    if not rows:
        print("FATAL: no ledger rows parsed — is this the Foolproof FILE_LEDGER.md?", file=sys.stderr)
        return 1
    print(f"Parsed {len(rows)} ledger rows from {ledger_path}")

    created = skipped_upstream = warned = 0
    for row in rows:
        target = root / row["path"]
        if row["origin"] in ("upstream-kept", "upstream-touched"):
            skipped_upstream += 1
            continue
        if row["state"] == "frozen-later":
            print(f"  defer  {row['path']}  (frozen-later → {row['filled']})")
            continue
        if row["state"] == "dir":
            if args.dry_run:
                print(f"  mkdir  {row['path']}/ (+ .gitkeep)")
            else:
                target.mkdir(parents=True, exist_ok=True)
                (target / ".gitkeep").touch(exist_ok=True)
                print(f"  mkdir  {row['path']}/ (+ .gitkeep)")
            created += 1
            continue
        if target.exists() and target.stat().st_size > 0:
            print(f"  keep   {row['path']}  (exists, not empty — untouched)")
            continue
        if row["state"] == "real":
            content = REAL_REPO_CONTENT.get(row["path"])
            if content is None:
                # bundle-shipped file
                if not target.exists():
                    print(f"  WARN   {row['path']} — bundle-shipped file missing; copy it from the bundle")
                    warned += 1
                continue
            if args.dry_run:
                print(f"  write  {row['path']}  (real, repo-side)")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                print(f"  write  {row['path']}  (real, repo-side)")
            created += 1
            continue
        # stub
        if args.dry_run:
            print(f"  stub   {row['path']}  (owner {row['owner']}, filled at {row['filled']})")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(stub_header(row), encoding="utf-8")
            print(f"  stub   {row['path']}  (owner {row['owner']}, filled at {row['filled']})")
        created += 1

    print(f"\nDone: {created} created/stubbed · {skipped_upstream} upstream rows skipped · "
          f"{warned} bundle warnings · dry-run={args.dry_run}")
    if warned:
        print("Copy the missing bundle-shipped files, then re-run to confirm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
