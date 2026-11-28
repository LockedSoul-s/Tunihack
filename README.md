# foolproof-agent-bundle — drop-in files for **Foolproof**

Companion to `AiSOC_Detection_Track_Decision_Brief.pdf`. This bundle contains the
open-source stack decision, every markdown the agents need — the 4 build-time agents
that construct the repo and the 5 runtime prompts the product runs — plus the
authoritative initial file ledger and the scripts that materialize and audit it.

**Foolproof** — named for the bar we hold the detector to: judged by how rarely it
is fooled, and how rarely it false-accuses.

## Where each file goes

| Bundle file | Destination in your repo | Purpose |
| --- | --- | --- |
| `OPENSOURCE-STACK.md` | repo root (or `docs/`) | Curated OSS base: licenses (✅ verified / ⚠️ verify-on-clone), originality delta, integration map, disclosure checklist |
| `AGENTS.md` | **repo root** (auto-loaded by coding agents that follow the AGENTS.md convention) | Repo-wide contract: the two agent planes, 4-agent build-time cap (subagents counted), ownership map, conventions, gates, honesty charter, submission checklist |
| `FILE_LEDGER.md` | **repo root** | Authoritative inventory of all 99 initial files: origin, initial state, owner, purpose, fill gate |
| `agents/editor-orchestrator.md` | `agents/` | Slot 1 — integration, gates, merge, ship |
| `agents/dev-spine.md` | `agents/` | Slot 2 — AiSOC bring-up + the 12 Tunisian rules (spec table included) |
| `agents/dev-forensics.md` | `agents/` | Slot 3 — synthetic bilingual corpus + Content-Forensics service + injection tests |
| `agents/editor-evalqa.md` | `agents/` | Slot 4 — harness, held-out freeze, metrics, FP/FN post-mortems, report/video evidence |
| `prompts/triage-orchestrator.md` | `prompts/` — loaded verbatim by the product | Swarm slot 1: dispatch + decision matrix + ledger narrative |
| `prompts/hypothesis-prosecution.md` | `prompts/` | Swarm slot 2: argues the attack, calibration rules |
| `prompts/hypothesis-defense.md` | `prompts/` | Swarm slot 3: argues innocent — the FP-control slot |
| `prompts/content-forensics.md` | `prompts/` | Swarm slot 4: message-level verdict JSON, prompt-injection defense |
| `prompts/investigator.md` | `prompts/` | Post-swarm investigator: pivots, campaign timeline, ATT&CK mapping, hunt proposals |
| `scripts/bootstrap_initial.py` | `scripts/` | Creates the initial stub tree in your AiSOC fork, exactly per FILE_LEDGER.md (never touches upstream files) |
| `scripts/verify_ledger.py` | `scripts/` | Audits the ledger: row consistency, duplicates, bundle-file presence; run after every structural change |

## The two planes, in one paragraph each

**Build-time (Plane A):** exactly 4 concurrent coding/editor agents — orchestrator,
spine, forensics, evalqa — matching your 4-agent cap **including subagents**. The
contract forbids any of them from spawning subagents, which makes the cap structural
rather than hoped-for. Each role file states its slot, its owned paths (no shared
writes), its gate duties, and its abort-switch behavior.

**Runtime (Plane B):** the product runs a fixed 4-slot concurrent LLM swarm per
incident — triage orchestrator + prosecution + defense + content-forensics — and a
5th prompt, the investigator, runs **strictly after** the swarm resolves. This is a
design choice (bounded cost, explainable demo), enforced via
`AISOC_TRIAGE_CONCURRENCY=1` and swarm `max_agents=3`. If you ever want to widen the
runtime fan-out (AiSOC's default is 5), the design documents still hold — the cap
was about build-time agents all along.

## Boot order (next 2 hours)

1. Drop `AGENTS.md`, `FILE_LEDGER.md`, `OPENSOURCE-STACK.md` at the root of your
   AiSOC fork; place `agents/`, `prompts/`, `scripts/` beside it.
2. Materialize the initial tree: `python scripts/bootstrap_initial.py` — creates
   every stub file and directory placeholder listed in `FILE_LEDGER.md`, with owner
   headers; refuses to touch upstream AiSOC files or overwrite existing content.
3. Audit: `python scripts/verify_ledger.py` — must exit 0 before agents start.
4. Start slot 1 (editor-orchestrator): it runs `scripts/bringup.sh` duties at G1.
5. Start slots 2-4 in parallel lanes (that's all 4 slots — no other agent runs).
6. Each agent loads `AGENTS.md` + its own role file; sync happens hourly via
   `docs/lane-*.md` logs through the orchestrator.

## Cross-references

- Decision brief PDF: fit verdict, rubric mapping, gated plan §9, video script §8.
- Spec book: deliverables §7, rules §6, Evidence-mandatory note §7.3, candour note §10.
