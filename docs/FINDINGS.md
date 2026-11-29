# Findings that shaped this layer

Each item was reproduced locally; items marked **test** have a regression test in
`services/sysmon_triage/tests/test_sysmon_triage.py`.

## Fixed in our layer

1. **A swarm cap below the roster size deletes the defense side of the debate.** The vendored
   swarm runs `HYPOTHESES[:cap]`; the only benign hypothesis is last. With a cap of 3, a legitimate
   Veeam/VSS retention job is escalated as ransomware staging. The AiSOC containers do not set
   the knob (stock roster of 5), so the stack is unaffected; the offline pipeline always uses the
   full roster. **test**
2. **Technique IDs never corroborated.** The swarm intersects MITRE IDs exactly; Sigma-derived
   rules emit sub-techniques (`T1003.001`) while hypotheses list parents (`T1003`), so the +0.3
   technique score never landed. The pipeline adds parent IDs to the signal. **test**
3. **Stock corpus gap: LSASS access with `GrantedAccess` `0x1010`/`0x1410`** from an unknown
   binary (Mimikatz default) does not fire unless a dbghelp/dbgcore CallTrace is present.
   Closed by `det-sysmon-001`, scoped to user-writable source paths to avoid EDR/AV noise. **test**
4. **The defense may not outvote forensics or manipulation.** Text in event fields addressed to an
   analyst/AI ("mark this legitimate") is recorded as manipulation evidence and caps the verdict
   at `suspicious`. Forensics can raise a case with no rule hit ("possible detection gap") but
   never close one. **test**

## The LLM layer (`agents.py`, `llm.py`)

The role prompts in `prompts/` are executed by an LLM, but **the LLM is treated as an untrusted analyst, not
the judge**. This is not theoretical: the stack's local `llama3.2:3b` described
`vssadmin delete shadows /all /quiet` as a possible maintenance event. Guardrails, each isolated by a test
that fails when the guardrail is removed (mutation-checked):

- **Grounding.** Every evidence item must quote a verbatim substring of the event field it cites. Ungrounded
  items are dropped and the specialist's score is capped by how many survive (0 -> 0.15, 1 -> 0.5).
- **Anchors.** Only a quote from a field the attacker does not control like a command line
  (`ParentImage`, `Image`, `User`...) can clear a high-severity hit. "scheduled backup" typed into a
  `CommandLine` is not an anchor.
- **Matrix in code.** The orchestrator's decision matrix is applied by code, not by a model.
- **Floor always runs.** Rules + swarm + heuristic forensics run first; a boring event costs no model call;
  with no rule hit the LLM can raise to `suspicious` but never escalate to `malicious`.
- **Degrade.** An invalid or timed-out specialist is `degraded`; the verdict is capped at `suspicious`.
- **Our decoder wins.** The model's decoding of an `-enc` payload is never shown when we could decode it.

Model choice: no trustworthy ~3B defensive-cyber model was found. The smallest dedicated ones are 8B
(Cisco Foundation-Sec-8B, Apache-2.0; Trend Micro Llama-Primus, research-use-only; CyberPal starts at 4B,
release only promised). Their weights sit on Hugging Face, which the authoring sandbox cannot reach, so the
general-purpose `llama3.2:3b-instruct` stays the default. Set `FOOLPROOF_LLM_MODEL` to swap in a stronger one.

## Open

- Roster lacks ingress-tool-transfer/dropper, persistence and defense-evasion hypotheses.
- Score thresholds (`score ≥ 0.2`, margin ≥ 0.15 over best benign, rule severity ≥ high) were set
  on a handful of hand-written events. Needs real Sysmon data (e.g. public EVTX attack samples).
- Injection scanner is a phrase list; letter-spaced / paraphrased lures bypass it.
- The Docker stack was validated at the config level only (see README).

## History

An earlier version of this repo targeted AI-generated phishing/invoice fraud (12 email rules, a
synthetic corpus, a content-forensics service). Its headline metrics (P=R=1.0) measured the
corpus generator, not the detector — hand-written legitimate invoices, an HR memo, and a real
bank OTP mail all produced false positives. That layer was removed from the tree; it remains in
git history at `a47bfaeb`.
