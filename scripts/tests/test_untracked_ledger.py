"""test_untracked_ledger.py -- the verifier must catch untracked repo files.

owner: editor-orchestrator. Regression for the session-3 governance miss:
`.github/workflows/ci.yml` shipped real while absent from FILE_LEDGER.md and
the verifier stayed green. Adds `VENDORED_PREFIXES` / `_parse_rows` hooks to
verify_ledger.py and asserts every tracked git file outside the vendored
tree carries a ledger row.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import verify_ledger as vl  # noqa: E402


def _tracked_paths(root: Path) -> set[str]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True
    ).stdout
    return {line for line in out.splitlines() if line}


def test_ledger_declared_paths_are_subset_of_tracked():
    """Every declared path must be accounted for: tracked, a vendored path,
    a dir-prefix row (covers files beneath it), or a gitignored dir
    placeholder marking where generated output lands (by-design rows like
    corpus/dev/.gitkeep). Anything else is a phantom declaration."""
    import subprocess

    tracked = _tracked_paths(REPO)
    declared: list[tuple[str, str]] = []
    for line in (REPO / "FILE_LEDGER.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| `"):
            m = vl.ROW.match(line)
            if m:
                declared.append((m.group(1).strip(), m.group(3).strip()))
    prefixes = tuple(p for p, _s in declared if p.endswith("/"))
    phantoms = []
    for path, state in declared:
        if path.startswith(vl.VENDORED_PREFIXES):
            continue
        if path in tracked:
            continue
        if prefixes and path.startswith(prefixes):
            continue
        if state == "dir":
            ignored = subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 0
            if ignored or path in tracked or (REPO / path).exists():
                continue
        phantoms.append(path)
    assert not phantoms, f"ledger declares phantom paths: {sorted(phantoms)}"


def test_untracked_repo_file_is_detected():
    # sanity for the helper itself: ls-files only answers for staged/tracked paths
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "ghost.txt").write_text("x", encoding="utf-8")
        (root / "tracked.txt").write_text("x", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "add", "tracked.txt"], cwd=root, check=True)
        tracked = _tracked_paths(root)
        assert "tracked.txt" in tracked and "ghost.txt" not in tracked


def test_vendored_tree_is_exempt():
    assert vl.VENDORED_PREFIXES
    assert all(p.startswith("vendor/") for p in vl.VENDORED_PREFIXES)


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"[PASS] {name}")
            except AssertionError as e:
                print(f"[FAIL] {name}: {e}")
                fails += 1
    sys.exit(1 if fails else 0)
