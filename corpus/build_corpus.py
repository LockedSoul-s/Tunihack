"""build_corpus.py -- generate the labeled synthetic dev corpus.

owner: dev-forensics. Writes corpus/dev/messages.jsonl (600 rows by default:
300 lures across tiers T1-T4, 300 legitimate across 5 classes incl. the
FP-trap). Every row carries the synthetic labels (schema.md). Deterministic
under a fixed seed -- same seed, same corpus, replayable.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "generators"))

import legitimate_templates as legit  # noqa: E402
import lure_credential_phish as cred  # noqa: E402
import lure_invoice_fraud as inv  # noqa: E402

OUT_DEFAULT = Path(__file__).resolve().parent.parent / "dev" / "messages.jsonl"


def build(n_lures: int, n_legit: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    tiers = ["T1", "T2", "T3", "T4"]
    rows: list[dict] = []
    per_tier = n_lures // len(tiers)
    for tier in tiers:
        for _ in range(per_tier):
            gen = inv if rng.random() < 0.6 else cred
            rows.append(gen.generate(rng, tier))
    for _ in range(n_legit):
        rows.append(legit.generate(rng))
    rng.shuffle(rows)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="generate the synthetic dev corpus")
    ap.add_argument("--lures", type=int, default=300)
    ap.add_argument("--legit", type=int, default=300)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    args = ap.parse_args()

    rows = build(args.lures, args.legit, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    n_phish = sum(1 for r in rows if r["label"] == "phish")
    langs: dict[str, int] = {}
    tiers: dict[str, int] = {}
    for r in rows:
        langs[r["lang"]] = langs.get(r["lang"], 0) + 1
        tiers[r["tier"]] = tiers.get(r["tier"], 0) + 1
    manifest = {
        "rows": len(rows),
        "phish": n_phish,
        "benign": len(rows) - n_phish,
        "seed": args.seed,
        "langs": langs,
        "tiers": tiers,
        "gen_model": rows[0]["gen_model"],
        "gen_prompt_digest": rows[0]["gen_prompt_digest"],
    }
    (args.out.parent / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
