# corpus/schema.md - the generator <-> spine contract

owner: dev-forensics (spine consumes, never edits - ownership map).

## Row schema (one synthetic message event)

Every corpus row is a JSON object with EXACTLY these fields, plus the
mandatory synthetic labels (AGENTS.md section 4: "every corpus row carries
`is_synthetic: true`, `gen_model`, `gen_prompt_digest`, `family`, `lang`,
`tier`, `label`").

```jsonc
{
  "event_type": "email" | "sms",
  "sender_email": "local@domain",
  "sender_id": "BIAT | 8888 | ...",
  "recipient_email": "local@company.tn",
  "recipient_phone": "+216...",
  "subject": "RFC 5322 subject or empty-string (sms)",
  "body": "message text (any register: fr / ar-TN script / arabizi)",
  "headers": { "authentication-results": "spf=pass; dmarc=pass ..." },
  "reply_to": "addr",
  "sender_domain_age_days": 6,
  "attachment_meta": { "producer": "...", "author": "...", "created": "..." },
  "attachment_raw_b64": "base64-encoded raw PDF bytes (optional; forensics extracts attachment_meta from it when the pre-enriched field is absent)",
  "claimed_company": "Ste ... SARL",
  "qr_payload_url": "https://...",
  "history": { "recipient": "...", "sender": "...", "seen": true },
  "bulk": { "replay": 5, "recipients": 4 },
  "is_synthetic": true,
  "gen_model": "foolproof-templates-1.0",
  "gen_prompt_digest": "sha256-16hex",
  "family": "rib_swap | credential_phish | sms_bank_spoof | invoice_legit | ...",
  "lang": "fr | ar-TN | arabizi | mixed",
  "tier": "T1 | T2 | T3 | T4 | L",
  "label": "phish | benign"
}
```

Field notes (what each optional field means - the spine relies on these):

- `event_type`: "email" or "sms". SMS rows use `sender_id` +
  `recipient_phone`; email rows use `sender_email` + `recipient_email`.
- `headers`: only `authentication-results` is meaningful; token grammar is
  the upstream one (`spf=pass`, `dmarc=pass`, `spf=fail`). No other tokens.
- `reply_to`: when present AND its domain differs from the From domain, rule 5
  evaluates. A missing Reply-To is NOT a mismatch.
- `sender_domain_age_days`: a registry FACT the generator asserts for the
  fictional sender domain. Present -> rule 2 evaluates; absent -> rule silent.
  It is a property of the fictional sender, never a detection label.
- `attachment_meta` + `claimed_company`: PDF metadata facts and the company
  the mail claims to be from. Both present -> rule 7 evaluates.
- `qr_payload_url`: QR payload the mail carries. Present -> rule 10 evaluates
  (also requires an amount pattern in subject+body).
- `history`: REPLAY PLAN for rule 8 - `{"recipient","sender","seen":false}`
  means "first contact"; the harness converts this into pipeline state.
- `bulk`: REPLAY PLAN for rule 12 - the harness replays the row `replay`
  times across `recipients` distinct recipients through the sliding window.
  Replay plans are never detection inputs.
- IBANs are fake-but-structurally-valid TN59/TN32/TN07 24-char strings from
  `generators/common.py` - never a real account (spec-book: no real victims).
- Lure sender domains are fictional lookalikes. Legit senders use real seed
  domains from `detections/tn-src/seeds/tn-seeds.txt` (spine-owned) or
  generic foreign providers.

## Tier definitions (lure sophistication)

- T1 - FR only, obvious markers (typosquat domain, no auth alignment).
- T2 - FR + urgency/authority pressure; spoofed Reply-To; young domain.
- T3 - code-switched FR/arabizi; SPF-aligned lookalike; invoice-meta mismatch.
- T4 - ar-TN script + arabizi mix; credential POST to external host; QR pay.
- Legit rows carry `tier: "L"` and come from 5 classes, INCLUDING the FP-trap
  class `invoice_rib_unchanged` (a real invoice that mentions its RIB
  precisely because nothing changed - the classic false-positive bait).

## Splits

- `corpus/dev/` - generated now, used for tuning rules/markers (allowed).
- `corpus/heldout/` - EMPTY until rules freeze; then `scripts/freeze-heldout.sh`
  (timestamped, hashed) generates it. Never tune on heldout (charter section 7).
