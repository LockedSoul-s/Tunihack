# detections/tn-src/ — Foolproof's 12 Tunisian detection rules

owner: dev-spine · This directory holds our **rule sources**. The compiled
ruleset JSON that the engine actually loads is **generated output** (upstream
doctrine: never hand-edit generated YAML/JSON — edit sources, re-compile).

## Source -> compiled-set procedure

1. **Sources** live in `rules/*.yml`. Each is a declarative skeleton:
   metadata (id, name, severity, mitre, category) plus the `match_when`
   expression in the upstream engine's vocabulary (field names, operator
   suffixes `_gt`, `_in`, `_contains_any`, `any_of`, ...). The vocabulary is
   the one `services/fusion/app/services/detection_matcher.py` evaluates --
   see the vendored fork under `vendor/aisoc/`.
2. **Compilation** runs `python detections/tn-src/compile.py`:
   - parses every `rules/*.yml` (pure-Python mini-parser -- no PyYAML needed
     at runtime, no dependency risk at demo time);
   - emits `compiled/tn_ruleset.json` in the upstream `detection_ruleset.json`
     schema (`{count, version, rules:[{id, name, slug, severity, category,
     product, service, mitre, match_when}]}`);
   - refuses to emit if two rules share an id or a slug.
3. **Proof** runs `python detections/tn-src/replay.py` (called by
   `replay_tn.sh`): for every fixture pair in `fixtures/<rule>/`, it loads the
   compiled set **together with** the upstream stock ruleset into the real
   `DetectionEngine` (`vendor/aisoc/services/fusion`), evaluates
   `phish.json` -> the rule must fire, and `benign.json` -> the rule must not
   fire. A rule without a proven fixture pair does not ship (upstream:
   "executable is earned").
4. **Runtime surface** (`tn_pipeline.py`) consumes the same compiled set:
   feature-enriches normalized message events (typosquat distance, Arabizi
   normalization, urgency windows) and evaluates through the real engine --
   the same evaluation the fixtures prove.

## Rule index

| # | rule id | source | severity | core? |
| --- | --- | --- | --- | --- |
| 1 | det-tn-001 | tn-sender-domain-typosquat.yml | high | yes |
| 2 | det-tn-002 | tn-domain-young.yml | medium | yes |
| 3 | det-tn-003 | tn-spf-pass-but-typosquat.yml | high | yes |
| 4 | det-tn-004 | tn-payment-redirect-request.yml | high | yes |
| 5 | det-tn-005 | tn-replyto-mismatch.yml | medium | yes |
| 6 | det-tn-006 | tn-credential-post-external.yml | critical | yes |
| 7 | det-tn-007 | tn-invoice-attachment-mismatch.yml | medium | no |
| 8 | det-tn-008 | tn-first-contact-invoice.yml | medium | no |
| 9 | det-tn-009 | tn-sms-sender-spoof.yml | medium | no |
| 10 | det-tn-010 | tn-qr-payment-redirect.yml | low | no |
| 11 | det-tn-011 | tn-urgency-authority-pattern.yml | low | no |
| 12 | det-tn-012 | tn-bulk-similar-lures.yml | high | no |

Rules 1-6 are the detection core (protect first under time pressure);
7-12 raise fusion quality and campaign visibility.

## The enrich -> match contract (how rules 1-4 and 7-11 become matchable)

The engine matches **flat event fields**. Our rules read feature fields that
`tn_pipeline.enrich_event()` computes **from the event itself** -- never from
a caller-supplied label. Field vocabulary:

| feature field | computed from | semantics (absent, never defaulted) |
| --- | --- | --- |
| `tn_typosquat_hit` | sender domain vs seeds | `1` when Levenshtein <= 2 or homoglyph-normalizes to a seed; absent otherwise |
| `tn_typosquat_distance` | sender domain vs seeds | integer distance to nearest seed; absent when no sender domain |
| `tn_typosquat_seed` | - | the matched seed (evidence only, never in match_when) |
| `tn_domain_age_days` | event-supplied `sender_domain_age_days` | passes through when the payload carries a registry fact; **never invented** (upstream BEC precedent: refused signal) |
| `tn_spf_aligned` + `tn_dmarc_pass` | Authentication-Results header | upstream `analyse_headers()` result tokens |
| `tn_payment_markers` | subject+body, trilingual marker list | markers found (evidence field) |
| `tn_amount_present` | body regex (TND / millimes forms) | `1` when a currency amount pattern matches |
| `tn_replyto_mismatch` | headers | `1` when Reply-To domain differs from From domain |
| `tn_credpost_host_external` | body form-action host vs seed allowlist | `1` when a credential form POSTs to a non-seed host |
| `tn_invoice_meta_mismatch` | attachment PDF metadata vs claimed sender | `1` on producer/author inconsistency (forensics enrichment field) |
| `tn_first_contact` | per-recipient sender history (in-memory store) | `1` on first-ever sender; `tn_has_invoice_request` from body |
| `tn_sms_claims_bank` + `tn_sms_link_unseeded` | SMS event fields | both must hold (Rule 9) |
| `tn_qr_url_host_unseeded` | QR payload URL host | `1` when host is not a seed and not allowlisted |
| `tn_urgency_count` + `tn_authority_count` | subject+body in one window | integer counts; Rule 11 uses `_gte` thresholds |
| `tn_bulk_campaign` | sliding-window similar-lure counter (stateful) | `1` when >= N similar messages to >= M recipients in T minutes |

Marker lists (FR / ar-TN script / Arabizi incl. digit-substituted forms) live
in `markers.py` -- single source of truth for rules 4, 8, 11 and for the
corpus generators tier definitions (forensics consumes the same file; the
spine owns it, forensics reads).
