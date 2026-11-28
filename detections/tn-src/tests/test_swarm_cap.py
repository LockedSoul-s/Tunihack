"""test_swarm_cap.py -- the plane-B fan-out cap is real and deployment-set.

owner: dev-spine. The vendored swarm keeps stock behavior when the knob is
unset (upstream tests stay green); our deployment sets
AISOC_SWARM_MAX_AGENTS=3, realizing the fixed 4-slot concurrent swarm
(triage-orchestrator + prosecution + defense + content-forensics).
"""
from __future__ import annotations

import asyncio
import importlib
import os
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT / "vendor" / "aisoc" / "services" / "agents"))

import app.swarm.swarm as swarm_mod  # noqa: E402
from app.swarm.swarm import run_swarm  # noqa: E402


def test_stock_default_when_knob_unset():
    with mock.patch.dict(os.environ, {}, clear=True):
        mod = importlib.reload(swarm_mod)
        assert mod.DEFAULT_MAX_AGENTS == 5, "stock default must stay 5"
    importlib.reload(swarm_mod)  # restore process default


def test_env_knob_caps_default_fan_out():
    with mock.patch.dict(os.environ, {"AISOC_SWARM_MAX_AGENTS": "3"}):
        mod = importlib.reload(swarm_mod)
        assert mod.DEFAULT_MAX_AGENTS == 3
    importlib.reload(swarm_mod)


def test_run_swarm_none_uses_default():
    async def _collect():
        results = await run_swarm({"text": "benign"}, max_agents=None)
        return len(results)

    assert asyncio.run(_collect()) == swarm_mod.DEFAULT_MAX_AGENTS


def test_explicit_callers_always_win():
    async def _collect():
        results = await run_swarm({"text": "benign"}, max_agents=2)
        return len(results)

    assert asyncio.run(_collect()) == 2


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
