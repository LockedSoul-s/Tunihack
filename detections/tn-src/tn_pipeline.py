"""tn_pipeline.py -- enrich message events and evaluate them through the real AiSOC engine.

owner: dev-spine (detections/tn-src/).

The contract, per detections/tn-src/README.md:
- events are OCSF-shaped envelopes: {"ocsf_event": {..., "raw_data": <flat json str>}}
- enrich_event() computes feature fields FROM THE EVENT ITSELF (never from a
  caller-supplied label) and merges them into the flat raw_data namespace
- evaluate() runs the real DetectionEngine over the enriched event with
  our compiled ruleset plus the upstream stock ruleset, and returns hits.

Honesty constraints (upstream doctrine, mirrored here):
- a feature field is absent when it cannot be computed; never defaulted.
  A missing sender domain contributes no tn_typosquat_* keys at all.
- evidence fields (tn_*_evidence) ride along for the verdict narrative but
  never participate in match_when.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from markers import BANK_CONTEXT, BANK_DETAIL_CHANGE, BANK_DETAIL_CHANGE_WEAK, scan as scan_markers

TN_SRC = Path(__file__).resolve().parent
SEEDS_PATH = TN_SRC / "seeds" / "tn-seeds.txt"
COMPILED_PATH = TN_SRC / "compiled" / "tn_ruleset.json"

AISOC_FUSION = TN_SRC.parent.parent / "vendor" / "aisoc" / "services" / "fusion"

# ---------------------------------------------------------------- seeds ----


def load_seeds(path: Path = SEEDS_PATH) -> list[str]:
    """Active seed domains: every non-comment line before the REJECTED block.

    The REJECTED block (after the marker line) stays out of the active list
    -- those entries did not verify at build time and must not silently
    become a typosquat baseline.
    """
    seeds: list[str] = []
    in_rejected = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("# ===== REJECTED"):
            in_rejected = True
            continue
        if in_rejected or not line or line.startswith("#"):
            continue
        domain = line.split("#", 1)[0].strip()
        if domain:
            seeds.append(domain.lower())
    return seeds


# ------------------------------------------------------- typosquat math ----

# Homoglyph swaps actually used in lookalike registrations; the upstream BEC
# table plus the Arabizi digit substitutions (3/ain, 7/ha, 9/qaf) that a
# Latin-script lookalike of an Arabic-flavored brand would use.
_HOMOGLYPHS: tuple[tuple[str, str], ...] = (
    ("rn", "m"),
    ("vv", "w"),
    ("0", "o"),
    ("1", "l"),
    ("3", "e"),
    ("5", "s"),
    ("cl", "d"),
    ("7", "t"),   # 7 lookalike for t in fast-typed Arabizi brand names
    ("9", "g"),
)


def _canonical(domain: str) -> str:
    out = domain.lower().strip().rstrip(".")
    for fake, real in _HOMOGLYPHS:
        out = out.replace(fake, real)
    return out


def levenshtein(a: str, b: str, cap: int = 3) -> int:
    """Banded Levenshtein distance, early-exit above `cap` (returns cap+1)."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def typosquat_check(domain: str | None, seeds: list[str], max_distance: int = 2) -> dict[str, Any]:
    """Distance to the nearest seed, or {} when nothing can be computed.

    Returns {} when the domain is missing/empty -- no keys, not a zero. The
    matched seed and distance ride as evidence; the boolean flag is the only
    field a match_when clause reads.
    """
    d = (domain or "").lower().strip()
    d = d.removeprefix("mailto:")
    if not d or "." not in d:
        return {}
    if d in seeds:
        # The exact seed itself is the REAL domain -- never a lookalike.
        return {}
    best_seed, best_distance = "", levenshtein(d, "", cap=max_distance + 1)
    for seed in seeds:
        # A 3-letter seed (atb.tn, bna.tn) is within distance 2 of half the
        # namespace; cap edit distance by seed length to keep that noise out.
        sld_len = len(seed.split(".")[0])
        cap = 0 if sld_len <= 3 else min(max_distance, 1) if sld_len <= 5 else max_distance
        if cap == 0:
            continue
        dist = levenshtein(d, seed, cap=cap)
        if dist <= cap and dist < best_distance:
            best_seed, best_distance = seed, dist
    canon = _canonical(d)
    if best_seed == "" and canon != d:
        for seed in seeds:
            if _canonical(seed) == canon:
                best_seed, best_distance = seed, 0
                break
    if best_seed == "":
        # Brand-infix lookalike: the seed's brand token appears verbatim at a
        # domain boundary ("biat-verification.tn", "secure-poste.tn"). The
        # token survives, so plain edit distance misses it; record it as
        # distance 1 (one "token substitution" away from the seed).
        for seed in seeds:
            sld = seed.split(".")[0]
            if (
                d.startswith(f"{sld}-")
                or d.startswith(f"{sld}.")
                or f"-{sld}-" in d
                or f".{sld}-" in d
                or f"-{sld}." in d
                or d.endswith(f"-{sld}")
                or d.endswith(f".{sld}")
            ):
                best_seed, best_distance = seed, 1
                break
    if best_seed == "":
        return {}
    return {
        "tn_typosquat_hit": 1,
        "tn_typosquat_distance": best_distance,
        "tn_typosquat_seed": best_seed,
    }


# ---------------------------------------------------------- url helpers ----

_URL_RE = re.compile(r"https?://[^\s<>\"'()\]]+", re.IGNORECASE)
_SHORTENER_SUFFIXES = ("bit.ly", "t.co", "tinyurl.com", "goo.gl", "is.gd", "cutt.ly", "t.ly", "rb.gy")


def extract_urls(text: str) -> list[str]:
    return _URL_RE.findall(text or "")


def host_of(url: str) -> str:
    m = re.match(r"https?://([^/:?#]+)", url, re.IGNORECASE)
    return (m.group(1) if m else "").lower().strip(".")


def amount_present(text: str) -> bool:
    """A currency-amount pattern in TND / millimes / dinar / explicit forms."""
    t = (text or "").lower()
    if re.search(r"\b\d[\d\s.,]{0,11}\s*(?:tnd|dt\b|dinars?|millimes)", t):
        return True
    if re.search(r"(?:montant|total|amount|mablagh|mablagh\u0627)\s*[:\u061b]?\s*\d", t):
        return True
    if re.search(r"(?:tnd|dinar\w*)\s*[:\s]\s*\d", t):
        return True
    return False


# --------------------------------------------------- first-seen history ----


class SenderHistory:
    """Per-recipient sender history with optional JSONL persistence.

    Honest scope, upstream BEC phrasing: first seen by *this pipeline*, not
    first email ever. Without `path` it stays in-memory (restart resets it).
    With `path`, entries survive restarts as JSONL rows labeled
    `kind: sender_history`; load errors degrade to in-memory rather than
    inventing memory the deployment does not have.
    """

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self._seen: dict[tuple[str, str], float] = {}
        if self.path is not None:
            self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("kind") == "sender_history":
                    key = (str(row.get("recipient", "")).lower(),
                           str(row.get("sender", "")).lower())
                    self._seen[key] = float(row.get("ts", 0.0))
        except OSError:
            pass  # unreadable state degrades to in-memory, never invents memory

    def _persist(self, recipient: str, sender: str, ts: float) -> None:
        if self.path is None:
            return
        row = {"kind": "sender_history", "recipient": recipient,
               "sender": sender, "ts": ts}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def first_contact(self, recipient: str, sender: str, *, now: float | None = None) -> bool:
        if not recipient or not sender:
            return False
        t = time.time() if now is None else now
        key = (recipient.lower(), sender.lower())
        if key in self._seen:
            return False
        self._seen[key] = t
        self._persist(recipient.lower(), sender.lower(), t)
        return True


class BulkWindow:
    """Sliding-window near-identical-lure counter (campaign shape, Rule 12).

    Keeps a bounded deque of (time, simhash-band, recipient). A message joins
    the window and the flag fires when >= N entries in the same band with
    >= M distinct recipients arrived within T seconds -- including the
    arriving message itself, so a replay of N messages in order proves it.
    With `path`, deliveries persist as JSONL rows (`kind: bulk_delivery`)
    so a campaign burst spanning a restart still crosses the threshold.
    """

    def __init__(self, *, n_messages: int = 5, m_recipients: int = 3, window_s: int = 1800, band_bits: int = 6, path: Path | str | None = None) -> None:
        self.n, self.m, self.window = n_messages, m_recipients, window_s
        self.band_bits = band_bits
        self.path = Path(path) if path is not None else None
        self._events: dict[int, list[tuple[float, str]]] = {}
        if self.path is not None:
            self._load()

    def _band_of_text(self, text: str) -> int:
        return _simhash_band(text or "", self.band_bits)

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("kind") == "bulk_delivery":
                    bucket = self._events.setdefault(int(row.get("band", 0)), [])
                    bucket.append((float(row.get("ts", 0.0)),
                                   str(row.get("recipient", "")).lower()))
        except OSError:
            pass

    def _persist(self, band: int, ts: float, recipient: str) -> None:
        if self.path is None:
            return
        row = {"kind": "bulk_delivery", "band": band, "ts": ts,
               "recipient": recipient}
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def observe(self, text: str, recipient: str, *, now: float | None = None) -> bool:
        t = time.time() if now is None else now
        band = self._band_of_text(text)
        bucket = self._events.setdefault(band, [])
        bucket[:] = [(ts, rc) for ts, rc in bucket if t - ts <= self.window]
        rcpt = recipient.lower()
        bucket.append((t, rcpt))
        self._persist(band, t, rcpt)
        if len(bucket) > 512:
            bucket[:] = bucket[-512:]
        distinct = len({rc for _ts, rc in bucket})
        return len(bucket) >= self.n and distinct >= self.m


def _simhash_band(text: str, bits: int) -> int:
    """Cheap 64-bit simhash over word 3-grams, folded to `bits` for bucketing."""
    words = re.findall(r"[a-z0-9\u0600-\u06FF]{3,}", text.lower())
    grams = [f"{words[i]} {words[i+1]}" for i in range(max(0, len(words) - 1))] or words
    v = [0] * 64
    for g in grams:
        h = _fnv1a(g)
        for b in range(64):
            v[b] += 1 if (h >> b) & 1 else -1
    full = 0
    for b in range(64):
        if v[b] > 0:
            full |= 1 << b
    return full >> (64 - bits)


def _fnv1a(s: str) -> int:
    h = 0xCBF29CE484222325
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def similar(a: str, b: str) -> float:
    """Word-level SequenceMatcher ratio, 0..1, for fixture sanity checks."""
    wa, wb = re.findall(r"\w+", a.lower()), re.findall(r"\w+", b.lower())
    if not wa or not wb:
        return 0.0
    return SequenceMatcher(None, " ".join(wa), " ".join(wb)).ratio()


# ------------------------------------------------------- header parsing ----

_PUBLIC_SUFFIXES = {"com.tn", "gov.tn", "org.tn", "net.tn", "edu.tn", "nat.tn",
                    "ens.tn", "rnu.tn", "rnrt.tn", "co.uk", "com.fr"}


def domains_aligned(a: str, b: str) -> bool:
    """Relaxed (DMARC-style) alignment: equal, or one is a subdomain of the
    other on a label boundary, never across a public suffix."""
    a, b = a.lower().strip("."), b.lower().strip(".")
    if a == b:
        return True
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    return (long_.endswith("." + short) and "." in short
            and short not in _PUBLIC_SUFFIXES)



def _domain_of(address: str) -> str:
    from email.utils import parseaddr  # noqa: PLC0415
    addr = (parseaddr(address or "")[1] or (address or "")).strip().lower()
    if "@" in addr:
        return addr.rsplit("@", 1)[-1].strip(">").strip()
    return ""


def _parse_auth_results(headers: dict[str, str]) -> dict[str, str]:
    """{method: result} from Authentication-Results / Received-SPF.

    Mirrors the upstream vocabulary (pass / fail / not_evaluated) with the
    same refusal to read neutral/none/permerror as a pass.
    """
    results: dict[str, str] = {}
    combined = "\n".join(
        v for k, v in (headers or {}).items() if k.lower() in ("authentication-results", "arc-authentication-results")
    )
    for method, token in re.findall(r"\b(spf|dkim|dmarc)\s*=\s*([a-z]+)", combined, re.IGNORECASE):
        key = method.lower()
        if key in results:
            continue
        tok = token.lower()
        if tok == "pass":
            results[key] = "pass"
        elif tok in ("fail", "softfail", "hardfail"):
            results[key] = "fail"
        else:
            results[key] = "not_evaluated"
    received_spf = ""
    for k, v in (headers or {}).items():
        if k.lower() == "received-spf":
            received_spf = v
            break
    if "spf" not in results and received_spf:
        m = re.match(r"\s*([a-z]+)", received_spf, re.IGNORECASE)
        tok = m.group(1).lower() if m else ""
        results["spf"] = (
            "pass" if tok == "pass" else ("fail" if tok in ("fail", "softfail", "hardfail") else "not_evaluated")
        )
    return results


# ------------------------------------------------------ event enrichment ----


def enrich_event(
    event: dict[str, Any],
    seeds: list[str],
    *,
    history: SenderHistory | None = None,
    bulk: BulkWindow | None = None,
) -> dict[str, Any]:
    """Compute feature fields from one normalized flat event and merge them.

    `event` is the flat connector-normalized dict (what raw_data carries).
    Returns a NEW dict with feature keys added; the input is never mutated.
    Feature keys are derived only when computable -- absent otherwise.
    """
    out = dict(event)
    subject = str(event.get("subject") or "")
    body = str(event.get("body") or event.get("body_text") or "")
    text = f"{subject}\n{body}"
    sender = str(event.get("sender_email") or event.get("from") or "")
    sender_domain = event.get("sender_domain") or _domain_of(sender)

    # Rule 1/3: typosquat distance to seeds (only with a sender domain).
    if sender_domain:
        out.update(typosquat_check(str(sender_domain), seeds))

    # Rule 2: domain age passes through ONLY if the event carries the
    # registry fact; we never invent an age.
    for age_key in ("sender_domain_age_days", "domain_age_days", "link_domain_age_days"):
        v = event.get(age_key)
        if isinstance(v, int | float) and not isinstance(v, bool):
            out["tn_domain_age_days"] = v
            break

    # Rule 3 inputs: SPF/DMARC alignment from Authentication-Results.
    headers = event.get("headers") if isinstance(event.get("headers"), dict) else {}
    auth = _parse_auth_results(headers)
    if auth.get("spf") == "pass":
        out["tn_spf_aligned"] = 1
    if auth.get("dmarc") == "pass":
        out["tn_dmarc_pass"] = 1

    # Rules 4/8/9/11: trilingual marker families (evidence + counts).
    hits = scan_markers(text)
    out["tn_payment_markers"] = hits.rib_change
    out["tn_payment_marker_count"] = len(hits.rib_change)
    # Rule 4 requires an explicit bank-detail-change assertion (new account /
    # IBAN present), not merely payment vocabulary -- a regular invoice
    # mentions payment too, and "pay this" must never read as "redirect".
    change_l = text.lower()
    strong = any(m.lower() in change_l for m in BANK_DETAIL_CHANGE)
    weak = (any(m in change_l for m in BANK_DETAIL_CHANGE_WEAK)
            and any(re.search(rf"(?<![^\W_]){c}", change_l) for c in BANK_CONTEXT))
    if strong or weak:
        out["tn_bank_detail_change_present"] = 1
    out["tn_bank_claim_markers"] = hits.bank_claim
    out["tn_urgency_markers"] = hits.urgency
    out["tn_urgency_count"] = len(hits.urgency)
    out["tn_authority_markers"] = hits.authority
    out["tn_authority_count"] = len(hits.authority)

    # Rule 4/10: currency amount present.
    if amount_present(text):
        out["tn_amount_present"] = 1

    # Rule 5: Reply-To vs From mismatch (only when BOTH domains resolve).
    reply_to = str(event.get("reply_to") or (headers or {}).get("reply-to") or "")
    rd, fd = _domain_of(reply_to), _domain_of(str(sender))
    if rd and fd and not domains_aligned(rd, fd):
        out["tn_replyto_mismatch"] = 1
        out["tn_replyto_domain"] = rd
        out["tn_from_domain"] = fd

    # Rule 6: credentials POSTed to a non-allowlisted host.
    credpost = _credpost_external(body, event, seeds)
    if credpost is not None:
        out["tn_credpost_host_external"] = credpost

    # Rule 7: PDF attachment metadata mismatch (forensics-supplied facts).
    mismatch = _invoice_meta_mismatch(event)
    if mismatch is not None:
        out["tn_invoice_meta_mismatch"] = mismatch

    # Rule 8: first contact + invoice request.
    if history is not None:
        recipient = str(event.get("recipient_email") or event.get("to") or "")
        if recipient:
            out["tn_first_contact"] = 1 if history.first_contact(recipient, sender) else 0
    if hits.invoice_request:
        out["tn_invoice_request_present"] = 1

    # Rule 9: SMS identity claim + unseeded/shortened link.
    channel = str(event.get("event_type") or event.get("channel") or "").lower()
    if channel in ("sms", "tn_sms"):
        claim = bool(hits.bank_claim) or bool(event.get("sms_sender_claims_bank"))
        out["tn_sms_claims_bank"] = 1 if claim else 0
        urls = extract_urls(text)
        if urls:
            hosts = [host_of(u) for u in urls]
            # A shortener is itself suspicious in a bank-claimed SMS (the
            # destination is hidden); a subdomain of a seed is legitimate.
            unseeded = [h for h in hosts if h and not _is_seeded_host(h, seeds)]
            out["tn_sms_link_unseeded"] = 1 if unseeded else 0
            out["tn_sms_link_hosts"] = hosts

    # Rule 10: QR payload URL host not a seed (only when both computable).
    qr_url = str(event.get("qr_payload_url") or "")
    if qr_url:
        host = host_of(qr_url)
        if host:
            out["tn_qr_url_host"] = host
            out["tn_qr_url_host_unseeded"] = 0 if _is_seeded_host(host, seeds) else 1

    # Rule 12: campaign window (only when a window store was supplied).
    if bulk is not None:
        recipient = str(event.get("recipient_email") or event.get("to") or "")
        out["tn_bulk_campaign"] = 1 if bulk.observe(text, recipient) else 0

    return out


def _is_seeded_host(host: str, seeds: list[str]) -> bool:
    """True when host IS a seed or a subdomain of one (e-dinar.poste.tn)."""
    h = host.lower().strip(".")
    return any(h == s or h.endswith("." + s) for s in seeds)


def _credpost_external(body: str, event: dict[str, Any], seeds: list[str] | None = None) -> int | None:
    """1 when a credential-bearing form POSTs to a non-allowlisted host.

    Returns None (never False) when no form/login target can be extracted --
    silence, not a negative, is the honest answer for a body with no links.
    The allowlist check needs the seed list; the caller-boundary here reads
    the event's allowlisted_hosts when the deployment supplies one.
    """
    urls = extract_urls(body or "")
    if not urls and not event.get("form_action_url"):
        return None
    action = str(event.get("form_action_url") or "")
    if not action:
        lower = (body or "").lower()
        cred_hints = ("password", "mot de passe", "motdepasse", "otp", "code secret", "كلمة السر", "كلمة المرور")
        # "otp" must be a word: it sat inside unrelated words before.
        if not any(re.search(rf"(?<![^\W_]){re.escape(h)}(?![^\W_])", lower) for h in cred_hints):
            return None
        action = urls[0] if urls else ""
    host = host_of(action)
    if not host:
        return None
    if host in (event.get("allowlisted_hosts") or ()):
        return 0
    # The docstring always promised a seed allowlist; honour it. A link to a
    # verified seed is not an exfiltration host. The sender's own domain is NOT
    # trusted: a phisher's sender domain is usually their harvest host.
    if seeds and _is_seeded_host(host, seeds):
        return 0
    return 1


def _invoice_meta_mismatch(event: dict[str, Any]) -> int | None:
    """Compare attachment PDF metadata facts with the claimed sender company.

    Both sides must exist for a comparison; anything missing returns None
    (no keys). The metadata facts are forensics-supplied keys -- the spine
    does not parse PDFs (that is services/forensics/features/pdf_meta.py).
    """
    meta = event.get("attachment_meta") if isinstance(event.get("attachment_meta"), dict) else None
    claimed = str(event.get("claimed_company") or "")
    if not meta or not claimed:
        return None
    author = str(meta.get("author") or "").strip().lower()
    producer = str(meta.get("producer") or "").strip().lower()
    claim_tokens = {t for t in re.split(r"[\s'\-]+", claimed.strip().lower()) if len(t) > 2}
    tokens_in_meta = any(tok and (tok in author or tok in producer) for tok in claim_tokens)
    generic_producers = ("", "microsoft: print to pdf", "skia/pdf", "chromium", "itext", "pdf candy", "online2pdf")
    if author and not tokens_in_meta and producer in generic_producers:
        return 1
    return 0


# ------------------------------------------------------------- evaluation ----


def load_engine():
    """Load the real DetectionEngine over our compiled ruleset.

    Returns (engine, rule_count). Raises with a clear message when the
    vendored fork or the compiled set is missing -- bring-up must run
    `compile.py` first.
    """
    import sys

    if not COMPILED_PATH.exists():
        raise SystemExit("compiled ruleset missing - run: python detections/tn-src/compile.py")
    fusion_path = AISOC_FUSION
    if not (fusion_path / "app" / "services" / "detection_engine.py").exists():
        raise SystemExit("vendored AiSOC fusion service not found under vendor/aisoc - run scripts/bringup.sh")
    if str(fusion_path) not in sys.path:
        sys.path.insert(0, str(fusion_path))
    from app.services.detection_engine import DetectionEngine  # noqa: PLC0415

    tn_rules = json.loads(COMPILED_PATH.read_text(encoding="utf-8"))["rules"]
    engine = DetectionEngine(rules=tn_rules)
    return engine, engine.rule_count


def evaluate_enriched(engine, enriched: dict[str, Any]) -> list[Any]:
    """Evaluate one enriched flat event through the real engine.

    Builds the OCSF-shaped envelope the fusion consumer would carry: the
    flat namespace rides under both raw_data (engine contract) and raw_event
    (upstream envelope doctrine), class 2001 Security Finding.
    """
    raw = json.dumps(enriched, ensure_ascii=False)
    envelope = {
        "tenant_id": "demo",
        "ocsf_event": {
            "class_uid": 2001,
            "class_name": "Security Finding",
            "activity_id": 1,
            "severity_id": 1,
            "raw_event": {"raw_data": raw},
            "raw_data": raw,
        },
    }
    return engine.evaluate(envelope)


def run_event(event: dict[str, Any], engine=None, seeds: list[str] | None = None, **kw: Any) -> list[Any]:
    """One-call surface: enrich + evaluate. Used by replay.py and the demo."""
    if seeds is None:
        seeds = load_seeds()
    if engine is None:
        engine, _ = load_engine()
    enriched = enrich_event(event, seeds, **kw)
    return evaluate_enriched(engine, enriched)
