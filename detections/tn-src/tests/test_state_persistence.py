"""test_state_persistence.py -- pipeline state survives restart without lying.

owner: dev-spine. Failing-tests-first companion to the JSONL persistence fix:
SenderHistory/BulkWindow now accept a `path` and reload durable entries from
disk. The honesty property under test: persisted state must produce the SAME
first-contact / bulk verdicts as in-memory state that observed the same
traffic -- no more, no less (restart must never inflate memory).
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "detections" / "tn-src"))

import tn_pipeline as tp  # noqa: E402


def test_sender_history_persists_first_contact():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "history.jsonl"
        a = tp.SenderHistory(path=path)
        assert a.first_contact("cfo@ste.tn", "x@biat.tn") is True
        assert a.first_contact("cfo@ste.tn", "x@biat.tn") is False  # seen in-session
        # fresh object, same file: must remember, not re-fire
        b = tp.SenderHistory(path=path)
        assert b.first_contact("cfo@ste.tn", "x@biat.tn") is False


def test_sender_history_persisted_rows_are_jsonl_labeled():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "history.jsonl"
        tp.SenderHistory(path=path).first_contact("c@t.tn", "s@d.tn")
        row = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
        assert row["kind"] == "sender_history"
        assert row["recipient"] == "c@t.tn" and row["sender"] == "s@d.tn"


def test_bulk_window_persists_campaign_shape():
    text = "urgent virement nouveau rib 123456 TN59"
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "bulk.jsonl"
        w1 = tp.BulkWindow(path=path)
        fired = False
        for i in range(4):  # 4 of the needed 5 deliveries before restart
            fired = w1.observe(text, f"r{i}@ste.tn", now=1000.0 + i)
        assert fired is False
        w2 = tp.BulkWindow(path=path)  # restart happens here
        fired2 = w2.observe(text, "r4@ste.tn", now=1004.0)  # 5th across restart
        assert fired2 is True, "campaign shape must survive restart"


def test_persisted_state_does_not_invent_memory():
    # Negative control: a NEW deployment (empty file) must still report
    # first-contact=True for a pair it has truly never seen.
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "history.jsonl"
        b = tp.SenderHistory(path=path)
        assert b.first_contact("new@ste.tn", "fresh@biat.tn") is True


def test_default_path_none_keeps_in_memory_behavior():
    a = tp.SenderHistory()
    assert a.first_contact("r@x.tn", "s@y.tn") is True
    b = tp.SenderHistory()
    assert b.first_contact("r@x.tn", "s@y.tn") is True  # no path -> no memory shared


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
