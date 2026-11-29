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
