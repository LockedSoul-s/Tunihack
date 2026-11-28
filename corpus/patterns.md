# corpus/patterns.md — provenance of the threat patterns (owner: dev-forensics)

Study notes from public corpora and published research. **No real message
text is reproduced here or shipped in the corpus** — every row in `dev/` and
`heldout/` is synthesized by `generators/` from the *pattern descriptions*
below. This file records what informed those descriptions and why.

## Sources consulted (28 Nov 2026)

| Source | What was taken from it | What was NOT taken |
| --- | --- | --- |
| Nazario phishing corpus (public phishing research corpus) | structural shapes: lure categories (credential, invoice/payment), header tricks (Reply-To vs From), urgency framing as a *category*, URL/shortener usage rates | any verbatim text; sender/recipient names; real URLs |
| DODa / TunBERT-era Tunisian dialect corpora (published academic NLP work) | register facts: French–ar-TN code-switch patterns, arabizi digit-substitution conventions (3/7/9), bank-SMS conventions | any real SMS/mail text; person names |
| Enron corpus (public legitimate mail) | legitimate-side shapes: invoice threads, vendor correspondence cadence, newsletter tone | any real text, names, or attachments |
| Public bank/phishing advisories (Tunisian banks' published fraud warnings) | which Tunisian institutions are commonly impersonated → the seed-domain list provenance (`detections/tn-src/seeds/tn-seeds.txt`, each entry resolve-verified) | any real lure text |

## Pattern families extracted (and where they landed)

1. **Bank-detail change (invoice fraud)** — lure asserts a *changed RIB/IBAN*
   plus payment pressure. Markers: `markers.py::BANK_DETAIL_CHANGE`.
   Generator: `lure_invoice_fraud`. Rule: det-tn-004.
   Design note from the FP-trap class: a legitimate invoice carries an IBAN —
   only the *change assertion* is the signal.
2. **Credential harvest** — password/OTP request via form or reply.
   Generator: `lure_credential_phish`. Rule: det-tn-006 (form POST off-allowlist).
3. **Sender-identity spoof** — typosquat domains, young domains, SPF-pass
   lookalikes. Markers: Levenshtein ≤ 2 to seeds (`tn_pipeline.typosquat_check`).
   Rules: det-tn-001/002/003.
4. **Authority+urgency pressure** — deadline + institutional power framing.
   Markers: `URGENCY`, `AUTHORITY`. Rule: det-tn-011.
5. **Channel-specific spoofs** — bank-claimed SMS with hidden links (det-tn-009),
   QR payload redirection (det-tn-010), first-contact invoice requests
   (det-tn-008), attachment metadata mismatch (det-tn-007), bulk near-identical
   campaigns (det-tn-012).
6. **Prompt-injection lures** (forensics-only) — instructions embedded in mail
   body trying to steer an AI analyst. Recorded as *neutral-weight* evidence
   (never moves the verdict): `schemas.find_manipulation_attempts`.

## Language-mix decisions

Corpus targets the mix a Tunisian organisation actually receives: French
business register as base, ar-TN script and arabizi (digit-substituted)
laced through lures, code-switch mid-sentence — because that mix is exactly
what generic (English-trained) filters miss. Split manifests record the
observed distribution per split.

## Honest limits of this provenance

- Pattern *frequencies* are design choices, not measured prevalence —
  we did not run a prevalence study.
- Generators reuse template families; real campaigns vary more. This is the
  main reason held-out numbers must not be read as field performance.

