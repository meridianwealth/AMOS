"""Presence records and family x bucket odds — the bucket-construction
vocabulary, with P-R35 living in the constructors.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The updated spec's
`bucket_construction_screens` node defines the family-conditional
predictability-presence screen — binary "is family F present in instrument
i" hit counts feeding Beta(a,b) odds per family x bucket — and rules P-R35:
no fabric decision may rank instruments or patches by realised or simulated
performance. No type in the repo can hold a presence record, and nothing
enforces the prohibition; a future edit could smuggle a Sharpe into a
rank basis unchallenged (finding F2 of the outstanding-order review).

P-R35 IS A CONSTRUCTOR REFUSAL, NOT A REVIEW ITEM
==================================================
The spec's wording: "a P&L number appearing anywhere in a presence record
is a defect, not a detail." So the defect is made unconstructable:

* The record carries NO numeric performance field by construction — its
  closed field set holds presence, counts, dates, hash and trial citations.
* Every free-text field is scanned against `PERFORMANCE_TERMS`; a basis
  that mentions Sharpe, P&L, returns or drawdown is refused at
  construction. Structural and presence language only.

Basis for the prohibition (from the spec, R1): Wiecki et al. 2016 across
888 strategies — in-sample performance metrics predict out-of-sample at
R^2 < 0.025 with returns negatively correlated, while structural and
behavioural features reach R^2 = 0.17 (grade A/B). Profitability is
verified ONLY by the judge, on held-out data, deflated.

THE THREE TIERS, DISTINGUISHED IN THE TYPE
===========================================
* `recut` — tier 1: re-cut from the estate's measured strategies,
  calibration-only under R-CL-20, ZERO new trials; `trial_ids` cite the
  ORIGINAL trials the attempts already consumed.
* `documented` — tier 2: published-effect presence from the known-knowns
  inventory; no trials, `source_citation` required instead.
* `fresh` — tier 3: new screens; EVERY attempt carries its own KC4 trial
  id, registered before the answer (the trial registry's rule) — a fresh
  record with fewer trial ids than attempts is refused.

Bucket admission (which records share a bucket) is P-R33, PENDING — this
module deliberately stops at (family, instrument) records and per-key Beta
odds keyed by a caller-supplied bucket id, so the admission rule attaches
when ratified without rework.

DETERMINISM: no clock; dates and hashes supplied.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Tuple

STORE_VERSION = 1

#: Performance vocabulary refused anywhere in a presence record's text
#: fields (P-R35). Deliberately broad: a term list can only under-match,
#: and the repo-level test pins the surfaces this cannot see.
PERFORMANCE_TERMS = re.compile(
    r"sharpe|p&l|pnl|profit|\breturn(s)?\b|drawdown|sortino|calmar"
    r"|win.?rate|cagr|alpha\b", re.IGNORECASE)

#: The narrowed scan for `source_citation` ONLY. Journal titles legitimately
#: carry the words "returns" and "alpha" ("The Cross-Section of Expected
#: Stock Returns"; "Predictable Behavior of Security Returns") — a
#: bibliographic reference is not a performance quantity, and refusing the
#: literature's own titles would block tier-2 documented presence entirely
#: (found live 2026-09-02: Jegadeesh 1990 tripped the full pattern). Metric
#: NAMES stay banned even in citations; the generic word-forms do not.
CITATION_TERMS = re.compile(
    r"sharpe|p&l|pnl|drawdown|sortino|calmar|win.?rate|cagr", re.IGNORECASE)

TIERS = ("recut", "documented", "fresh")


class PresenceMisuse(Exception):
    """The record was asked to carry what P-R35 forbids, or to claim
    evidence it does not have."""


def _refuse_performance_text(value: Optional[str], where: str) -> None:
    hit = PERFORMANCE_TERMS.search(value or "")
    if hit:
        raise PresenceMisuse(
            f"{where}: contains {hit.group(0)!r} — a performance quantity "
            "in a presence record is a defect, not a detail (P-R35). "
            "Structural and presence language only; profitability is the "
            "judge's question, on held-out data, deflated.")


@dataclass(frozen=True)
class PresenceRecord:
    family: str
    instrument: str
    present: bool
    n_hits: int
    n_attempts: int
    first_attempt_on: str
    last_attempt_on: str
    data_snapshot_hash: str
    tier: str
    #: One KC4 trial id per attempt for `fresh`; the ORIGINAL trials for
    #: `recut`; empty for `documented` (which cites a source instead).
    trial_ids: Tuple[str, ...] = ()
    source_citation: Optional[str] = None
    #: R1 — the pre-registered statistic and threshold this record used.
    statistic_basis: str = ""
    note: str = ""

    def __post_init__(self):
        if self.tier not in TIERS:
            raise PresenceMisuse(f"tier {self.tier!r} is not one of {TIERS}")
        if self.n_attempts < 1 or not (0 <= self.n_hits <= self.n_attempts):
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}: {self.n_hits} hits of "
                f"{self.n_attempts} attempts is not a countable record")
        for name in ("family", "instrument", "first_attempt_on",
                     "last_attempt_on", "data_snapshot_hash",
                     "statistic_basis"):
            if not (getattr(self, name) or "").strip():
                raise PresenceMisuse(
                    f"{self.family or '<blank>'}: {name} is required "
                    "non-blank — an unanchored presence record cannot be "
                    "audited (R1)")
        if self.tier == "fresh" and len(self.trial_ids) != self.n_attempts:
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}: fresh record with "
                f"{len(self.trial_ids)} trial ids for {self.n_attempts} "
                "attempts — every fresh attempt costs one KC4 trial, "
                "registered before its answer (the spec's own wording)")
        if self.tier == "documented" and not (self.source_citation or "").strip():
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}: documented presence "
                "without a source citation is an assertion, not a document")
        for name in ("statistic_basis", "note"):
            _refuse_performance_text(getattr(self, name),
                                     f"{self.family}/{self.instrument}.{name}")
        hit = CITATION_TERMS.search(self.source_citation or "")
        if hit:
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}.source_citation: contains "
                f"the metric name {hit.group(0)!r} — a citation names a "
                "paper, not a performance number (P-R35)")


@dataclass(frozen=True)
class BetaOdds:
    """Posterior presence odds for one (family, bucket) key, grade E."""
    family: str
    bucket_id: str
    a: float
    b: float
    n_records: int
    basis: str

    def __post_init__(self):
        if self.a <= 0 or self.b <= 0:
            raise PresenceMisuse(
                f"{self.family}x{self.bucket_id}: Beta({self.a},{self.b}) "
                "is not a distribution — both parameters must be positive")
        _refuse_performance_text(self.basis,
                                 f"{self.family}x{self.bucket_id}.basis")

    @property
    def mean(self) -> float:
        return self.a / (self.a + self.b)


#: The uniform prior every key starts from — Beta(1,1), chosen a priori:
#: one pseudo-hit and one pseudo-miss, so no key claims odds before a
#: record arrives. Grade E.
PRIOR_A = 1.0
PRIOR_B = 1.0


def fold_odds(records, *, bucket_of: Mapping[Tuple[str, str], str],
              membership_weight: Optional[Mapping[str, float]] = None
              ) -> Mapping[Tuple[str, str], BetaOdds]:
    """Fold presence records into Beta odds per (family, bucket). The
    bucket mapping is CALLER-SUPPLIED — admission is P-R33's question
    (ratified 2026-09-02), and this function still refuses to invent it:
    a record whose (family, instrument) has no bucket assignment is
    skipped, never guessed. `membership_weight` (instrument -> k/(k+2),
    P-R33 bracket 3 via the P-R16 route) scales each record's pseudo-count
    contribution, so thin evidence pools weakly and a decay-zeroed member
    pools nothing; omitted, every weight is 1 — the pre-ratification fold,
    unchanged."""
    weights = membership_weight or {}
    acc: dict = {}
    for r in records:
        bucket = bucket_of.get((r.family, r.instrument))
        if bucket is None:
            continue
        w = weights.get(r.instrument, 1.0)
        if w <= 0:
            continue  # R-CL-26 decay: in the bucket, pooling nothing
        key = (r.family, bucket)
        a, b, n = acc.get(key, (PRIOR_A, PRIOR_B, 0))
        acc[key] = (a + w * r.n_hits,
                    b + w * (r.n_attempts - r.n_hits), n + 1)
    return {
        key: BetaOdds(family=key[0], bucket_id=key[1], a=a, b=b,
                      n_records=n,
                      basis=(f"Beta({PRIOR_A},{PRIOR_B}) uniform prior + "
                             f"{n} presence record(s); "
                             f"{'k/(k+2)-weighted' if weights else 'unweighted'} "
                             "hit-count fold, grade E; bucket assignment "
                             "caller-supplied per P-R33 (ratified "
                             "2026-09-02)"))
        for key, (a, b, n) in sorted(acc.items())
    }


def save_records(records, path) -> int:
    rows = [{
        "family": r.family, "instrument": r.instrument,
        "present": r.present, "n_hits": r.n_hits,
        "n_attempts": r.n_attempts,
        "first_attempt_on": r.first_attempt_on,
        "last_attempt_on": r.last_attempt_on,
        "data_snapshot_hash": r.data_snapshot_hash, "tier": r.tier,
        "trial_ids": list(r.trial_ids),
        "source_citation": r.source_citation,
        "statistic_basis": r.statistic_basis, "note": r.note,
    } for r in records]
    payload = {"store_version": STORE_VERSION,
               "record_count": len(rows), "records": rows}
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(rows)


def load_records(path) -> tuple:
    p = Path(path)
    if not p.exists():
        raise PresenceMisuse(f"{p}: no presence store at this path")
    payload = json.loads(p.read_text(encoding="utf-8"))
    if payload.get("store_version") != STORE_VERSION:
        raise PresenceMisuse(
            f"{p}: store_version {payload.get('store_version')!r} unsupported")
    rows = payload.get("records")
    if not isinstance(rows, list) or payload.get("record_count") != len(rows):
        raise PresenceMisuse(f"{p}: record census disagrees with rows")
    return tuple(PresenceRecord(**{**d, "trial_ids": tuple(d.get("trial_ids") or ())})
                 for d in rows)
