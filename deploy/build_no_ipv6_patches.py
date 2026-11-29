#!/usr/bin/env python3
"""Generate IPv4-only copies of the entrypoints that hardcode an IPv6 dual-stack bind.

api/agents (serve.py) and realtime (dist/index.js) bind '::' because upstream targets
Fly.io's IPv6 network. On a host whose KERNEL has no IPv6 (some minimal VMs/sandboxes)
creating an AF_INET6 socket raises EAFNOSUPPORT and the containers crash-loop. Normal
Docker hosts never need this. Patches are derived from the vendored source at run time
(nothing is forked or stored) and mounted by deploy/docker-compose.no-ipv6.yml.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "deploy/generated"


def patch_serve(src: str) -> str:
    out = src.replace("socket.AF_INET6", "socket.AF_INET").replace('("::", port)', '("0.0.0.0", port)')
    out = re.sub(r"^\s*sock\.setsockopt\(socket\.IPPROTO_IPV6.*\n", "", out, flags=re.M)
    if "AF_INET6" in out or '"::"' in out:
        raise SystemExit("serve.py patch incomplete: upstream changed, review build_no_ipv6_patches.py")
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for svc in ("api", "agents", "connectors"):
        src = (ROOT / f"vendor/aisoc/services/{svc}/app/scripts/serve.py").read_text(encoding="utf-8")
        (OUT / f"serve_{svc}.py").write_text(patch_serve(src), encoding="utf-8")
    print("no-ipv6 patches: serve_api.py, serve_agents.py, serve_connectors.py (realtime is patched by sed at start)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
