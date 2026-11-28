"""test_offline_floor.py -- verdicts render with networking disabled.

owner: dev-forensics. Honesty charter: the offline floor must hold. We force
socket usage to raise; if the pipeline tries to phone home (or depends on a
network model) the test fails.
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent / "corpus" / "generators"))


def test_no_network_during_analysis(monkeypatch=None):
    class NetBlocked(socket.socket):
        def __init__(self, *a, **k):
            raise OSError("network disabled by test_offline_floor")

    real_socket = socket.socket
    socket.socket = NetBlocked
    try:
        import app as forensics_app  # noqa: E402

        out = forensics_app.analyze({
            "event_type": "email",
            "sender_email": "compta@biat-verification.tn",
            "reply_to": "x@gmail.com",
            "subject": "Nouveau RIB - reglez sous 24h",
            "body": "nouveau rib ci-joint, mot de passe requis",
        })
        assert out["verdict"] == "phishing"
        assert out["ai_authorship"]["heuristic"] is True
        assert out["ai_authorship"]["binoculars_score"] is None
    finally:
        socket.socket = real_socket


if __name__ == "__main__":
    test_no_network_during_analysis()
    print("test_offline_floor: 1/1 PASS")
