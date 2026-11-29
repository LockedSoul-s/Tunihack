# Running Foolproof on your own machine

Everything here was validated on **Linux (CPU only)**. GPU, Windows and macOS paths are described from the
upstream tooling and are **untested by us**; where that matters it is flagged.

## What you need

| | |
| --- | --- |
| Python 3.11+ | for `make test`, `make triage`, `feed`, `publish` |
| Docker ≥ 24 with Compose v2 | for the full stack; give it ~10 GB RAM and ~10 GB disk |
| Node 22 + pnpm 8 | only if you want to run or test the web app outside Docker |
| (optional) Ollama | for the LLM layer |

**Windows:** use **WSL2** (Ubuntu) with Docker Desktop's WSL integration enabled, and keep the project inside
the WSL filesystem (`~/Tunihack`), not under `/mnt/c`: bind mounts there are very slow. The scripts are bash.

## 1. Quick check, no Docker

```bash
python3 -m pip install -r requirements.txt
make test        # python tests + sample run + overlay and compose validation
make triage      # 9 Sysmon sample events -> engine -> swarm -> debate -> verdict
```

## 2. The real stack

```bash
bash scripts/stack.sh up UP_FLAGS=--build
bash scripts/stack.sh feed
bash scripts/stack.sh publish
```

`--build` builds the web image from this tree, which is what puts the Foolproof UI into your containers. The
first run pulls ~16 images and a local model. `up` prints the console URL and the admin password **once**.
`bash scripts/stack.sh down` stops everything; `logs <service>`, `status` and `token` are also available.

If a port is already taken AiSOC remaps it automatically. If your kernel has no IPv6 (rare; some minimal VMs)
use `NO_IPV6=1 bash scripts/stack.sh up`.

## 3. A local LLM (optional)

The deterministic pipeline needs none. For the experimental LLM layer:

```bash
ollama pull llama3.2:3b-instruct-q4_K_M          # or set FOOLPROOF_LLM_MODEL to any model you have
python3 services/sysmon_triage/pipeline.py services/sysmon_triage/samples/sysmon_events.jsonl --llm
```

Use a host-installed Ollama (it uses your GPU automatically) rather than the one in the stack:
`make -C vendor/aisoc up-host-llm` is upstream's target for that (untested by us), and start Ollama with
`OLLAMA_HOST=0.0.0.0` so the containers can reach it. `make -C vendor/aisoc up-gpu` reserves an NVIDIA device
for the bundled Ollama and needs the NVIDIA container toolkit (also untested by us); confirm the model landed
on the GPU with `docker compose exec ollama ollama ps` (you want `100% GPU`).

**Sizing.** A 3B model (about 2 GB) fits a 4 GB GPU; an 8B at 4-bit (about 5 GB) wants 6 to 8 GB of VRAM. On
4 CPU cores a 3B model took 105 to 213 s per event. NVIDIA RTX 50-series needs a very recent driver and Ollama.
Treat LLM output as **advisory** (see `docs/FINDINGS.md`).

## 4. Viewing it from another device (Tailscale)

By default AiSOC publishes every port on `127.0.0.1` only. To reach the **console** from another machine over
Tailscale, publish just the console on the machine's **Tailscale address** and tell AiSOC the address people
browse to. Put these two lines in `vendor/aisoc/.env` (created by the first `up`), then run `up` again:

```
AISOC_CONSOLE_BIND_ADDR=100.x.y.z
AISOC_CONSOLE_URL=http://<machine>.<tailnet>.ts.net:3000
```

> **Do not use `AISOC_BIND_ADDR` for this.** Upstream documents it as moving *every* published port, including
> Postgres, Redis and Kafka, which ship with development passwords. `AISOC_CONSOLE_BIND_ADDR` publishes only
> the console, which is the one port a browser needs (it proxies to the API and agents over the internal
> network). Never bind `0.0.0.0` on a machine reachable from the internet, and put a TLS-terminating reverse
> proxy in front before exposing the console to a network you do not control.

## 5. Publishing the history

The commits are delivered as a git bundle:

```bash
git clone https://github.com/LockedSoul-s/Tunihack && cd Tunihack
git fetch /path/to/foolproof-clean.bundle sysmon-triage-and-critique:sysmon-triage-and-critique
git push -u origin sysmon-triage-and-critique
```

Never commit `vendor/aisoc/.env` (it holds the generated secrets); it is git-ignored.
