#!/usr/bin/env bash
# freeze-heldout.sh -- generate the held-out corpus split, ONCE, after the
# rules freeze. owner: dev-forensics. eval contract (AGENTS.md §4, §7):
#   - corpus/heldout/ does not exist until this script runs;
#   - the script records the exact ruleset hash + generator hash it was
#     frozen against, so metrics are tied to the rule content they cite;
#   - re-running is refused (a held-out set is frozen once; a "fresh"
#     held-out would be tuning by re-roll).
# Usage: scripts/freeze-heldout.sh [SEED]   (default seed 12026 -- distinct
# from the dev split's 2026 on purpose: different draws, same generators.)
# Executed by editor-evalqa after the G2 rules freeze.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SEED="${1:-12026}"
HELDOUT="$ROOT/corpus/heldout"
RULESET="$ROOT/detections/tn-src/compiled/tn_ruleset.json"
SRC="$ROOT/corpus/build_corpus.py"

command -v sha256sum >/dev/null || { echo "FAIL: sha256sum not found"; exit 2; }
[ -f "$RULESET" ] || { echo "FAIL: $RULESET missing -- compile the rules first (replay_tn.sh)"; exit 2; }
[ -f "$SRC" ] || { echo "FAIL: $SRC missing"; exit 2; }
if [ -f "$HELDOUT/messages.jsonl" ]; then
    echo "REFUSED: $HELDOUT/messages.jsonl already exists."
    echo "A held-out split is frozen exactly once (no re-rolls, no tuning loop)."
    echo "To archive and re-freeze deliberately: move the directory aside first."
    exit 3
fi

mkdir -p "$HELDOUT"
FREEZE_TS="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
RULES_SHA="$(sha256sum "$RULESET" | cut -d' ' -f1)"
SRC_SHA="$(sha256sum "$SRC" | cut -d' ' -f1)"

echo "==> freezing held-out split (seed=$SEED, ts=$FREEZE_TS)"
echo "    ruleset sha256 = $RULES_SHA"
"${PYTHON:-python3}" "$SRC" --lures 150 --legit 150 --seed "$SEED" --out "$HELDOUT/messages.jsonl"

echo "==> labeling rows as held-out"
"${PYTHON:-python3}" - "$HELDOUT/messages.jsonl" "$HELDOUT/manifest.json" "$FREEZE_TS" "$SEED" "$RULES_SHA" "$SRC_SHA" <<'EOF'
import hashlib, json, sys
from pathlib import Path

rows_path, manifest_path = Path(sys.argv[1]), Path(sys.argv[2])
ts, seed, rules_sha, src_sha = sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6]

rows = [json.loads(l) for l in rows_path.read_text(encoding="utf-8").splitlines() if l.strip()]
for r in rows:
    r["split"] = "heldout"
    r["is_synthetic"] = True          # honesty charter: restated on every row
rows_path.write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

phish = sum(1 for r in rows if r.get("label") == "phish")
benign = len(rows) - phish
langs: dict[str, int] = {}
tiers: dict[str, int] = {}
for r in rows:
    langs[r.get("lang", "?")] = langs.get(r.get("lang", "?"), 0) + 1
    tiers[r.get("tier", "?")] = tiers.get(r.get("tier", "?"), 0) + 1
corpus_sha = hashlib.sha256(rows_path.read_bytes()).hexdigest()

manifest = {
    "split": "heldout",
    "frozen_at": ts,
    "seed": seed,
    "rows": len(rows),
    "phish": phish,
    "benign": benign,
    "langs": langs,
    "tiers": tiers,
    "gen_model": "foolproof-templates-1.0",
    "gen_prompt_digest": "sha256:55faf2d8fd6bd221",
    "frozen_against": {
        "tn_ruleset_sha256": rules_sha,
        "build_corpus_sha256": src_sha,
    },
    "corpus_sha256": corpus_sha,
    "note": "generated once after rules freeze; never used for tuning",
}
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, ensure_ascii=False, indent=2))
EOF

echo "==> held-out frozen: $HELDOUT (rows, manifest, hashes above)"
echo "    next: eval/harness.py scores it; numbers land in eval/metrics/ only."
