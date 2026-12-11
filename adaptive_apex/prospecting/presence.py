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


#: F333 / CL-1414: the date an attempt's own record does not carry. A source
#: row written before F09 / CL-69 (2026-10-13) has no time; the record says
#: UNRECORDED rather than the day the recut ran, which is a different event
#: (R4 (c): a declared gap explains the ABSENCE of a value, never stands in
#: for one). Not a date, so no date reader can mistake it for one.
UNRECORDED = "UNRECORDED"


@dataclass(frozen=True)
class PresenceAttempt:
    """F333 / CL-1414: ONE attempt behind a recut record, as its source row
    recorded it. Every field is None where that row carries none (a row
    written before F09 / CL-69): never filled in, never guessed.

    * `at` — when the attempt was written (the loop's `t`, UTC ISO);
    * `trial_id` — its KC4 trial: the SCREEN's registered trial id
      (`edge_screen.screen_trial_id`), the trial that asked the presence
      question; `trial_id_basis` says how it was found ("row": written on
      the attempt's own row; "joined": the unique KC4 pool registration
      matching the cell key, `presence_seeding.join_screen_trial`);
    * `data_as_of` — the newest bar the attempt read: the DATA's time, the
      one a held-out boundary is checked against (C-G17), not the clock's;
    * `run_id`, `seq` — which run wrote the row, and where in it;
    * `strategy_id` — on a judged row, the STRATEGY's trial (a later KC4
      trial than the screen), as the row recorded it."""
    at: Optional[str] = None
    trial_id: Optional[str] = None
    trial_id_basis: Optional[str] = None
    data_as_of: Optional[str] = None
    run_id: Optional[str] = None
    seq: Optional[int] = None
    strategy_id: Optional[str] = None

    def __post_init__(self):
        if bool(self.trial_id) != bool(self.trial_id_basis) or (
                self.trial_id_basis not in (None, "row", "joined")):
            raise PresenceMisuse(
                f"attempt trial id {self.trial_id!r} with basis "
                f"{self.trial_id_basis!r}: an id carries how it was found "
                "('row' or 'joined'), and a basis carries an id (CL-1414)")

    @property
    def on(self) -> Optional[str]:
        return self.at[:10] if self.at else None


def attempt_span(attempts) -> Tuple[str, str]:
    """(first, last) attempt dates that the attempts, IN SOURCE ORDER, show.

    The source is append-only, so its first row is the earliest attempt and
    its last row the newest. First is the oldest stamped date only when the
    FIRST attempt is stamped (an unstamped one before it is older and
    unknown); last is the newest stamped date only when the LAST attempt is
    stamped. Otherwise that end is UNRECORDED. Min and max, not the end
    rows' own dates, because concurrent runs append a few rows out of
    clock order."""
    attempts = tuple(attempts)
    dated = [a.on for a in attempts if a.on]
    if not dated:
        return (UNRECORDED, UNRECORDED)
    return (min(dated) if attempts[0].on else UNRECORDED,
            max(dated) if attempts[-1].on else UNRECORDED)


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
    #: F183 / CL-718: of the hits, how many were JUDGED and passed (an outcome
    #: starting "judged: PASSED"). An integer gate-outcome count, P-R35-clean.
    #: None = UNMEASURED: a store written before CL-718, or a tier that does
    #: not count passes (documented, fresh). Never read as zero (R4 (c)).
    n_passes: Optional[int] = None
    #: F333 / CL-1414: the attempts behind a recut record, one per attempt in
    #: source order. Empty = UNMEASURED (a store written before CL-1414, or a
    #: tier that keeps no per-attempt rows), never read as "no attempts".
    attempts: Tuple[PresenceAttempt, ...] = ()
    #: F333 / CL-1414: the day this record was WRITTEN (the recut's own
    #: date), carried apart from the attempt dates it used to overwrite.
    #: None on a store written before CL-1414.
    recorded_on: Optional[str] = None

    @property
    def n_attempts_undated(self) -> Optional[int]:
        """Attempts whose source row carries no time; None = UNMEASURED."""
        if not self.attempts:
            return None
        return sum(1 for a in self.attempts if not a.at)

    @property
    def n_attempts_unidentified(self) -> Optional[int]:
        """Attempts whose source row names no KC4 trial; None = UNMEASURED."""
        if not self.attempts:
            return None
        return sum(1 for a in self.attempts if not a.trial_id)

    def __post_init__(self):
        if self.tier not in TIERS:
            raise PresenceMisuse(f"tier {self.tier!r} is not one of {TIERS}")
        if self.n_attempts < 1 or not (0 <= self.n_hits <= self.n_attempts):
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}: {self.n_hits} hits of "
                f"{self.n_attempts} attempts is not a countable record")
        if self.n_passes is not None and not (0 <= self.n_passes <= self.n_hits):
            raise PresenceMisuse(
                f"{self.family}/{self.instrument}: {self.n_passes} passes of "
                f"{self.n_hits} hits is not a countable record (a pass is a "
                "judged hit)")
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
        if self.attempts:
            if len(self.attempts) != self.n_attempts:
                raise PresenceMisuse(
                    f"{self.family}/{self.instrument}: {len(self.attempts)} "
                    f"attempt rows for {self.n_attempts} attempts")
            span = attempt_span(self.attempts)
            if (self.first_attempt_on, self.last_attempt_on) != span:
                raise PresenceMisuse(
                    f"{self.family}/{self.instrument}: attempt dates "
                    f"{self.first_attempt_on}..{self.last_attempt_on} are not "
                    f"what its attempts show ({span[0]}..{span[1]}); a record "
                    "is dated by its attempts, never by the day it was "
                    "written (CL-1414)")
            ids = tuple(a.trial_id for a in self.attempts if a.trial_id)
            if tuple(self.trial_ids) != ids:
                raise PresenceMisuse(
                    f"{self.family}/{self.instrument}: trial ids "
                    f"{list(self.trial_ids)[:3]} are not its attempts' own "
                    "trial ids, one per identified attempt (CL-1414)")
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


# ---------------------------------------------------------------------------
# F15 / CL-46 — the MEMBER detail crosses the seam (2026-10-26).
# ---------------------------------------------------------------------------
#
# THE GAP (R3, named): CL-46 — "the fabric holds presence at family x
# instrument and hands creation only family x bucket". The P-R37 coverage
# quota (`hunt_allocation.quota_rows`) hands creation one pending look per
# (family, bucket) and the loop spends it on WHICHEVER member of the bucket
# its sweep reaches first — the same member every phase, decided or not, so
# the one look the fabric budgets for learning presence can fall on a member
# whose presence is already settled. The per-instrument record that would say
# so was folded away at the seam.
#
# WHAT CROSSES NOW: `member_presence` gives, per member of a bucket, the
# family's (hits, attempts) and its P-R33 state (present / absent /
# undecided, the ruling's own 0.8 / 0.2 posterior bars), and
# `choose_quota_member` spends the quota look on the member whose state the
# look can still move, by the policy `QUOTA_POLICY` that MC-3's
# pre-registered rule R-F selected. A REORDERING of which member carries the
# quota flag — never a filter, never a judge input (P-R35 stands: presence
# bits and counts only), never a re-look of a settled member.
#
# A FINDING THAT BOUNDS IT (station 1, 2026-10-26): 7,478 of the 7,490 live
# records are tier-1 RECUTS of creation's own screen outcomes (CL-76), so the
# member detail is creation's own memory handed back. That is legitimate for
# allocating a COVERAGE look (it decides where to look, not what passes) and
# it is not evidence of an edge.

STATE_PRESENT, STATE_ABSENT, UNDECIDED = "present", "absent", "undecided"
QUOTA_POLICIES = ("FEWEST", "MAXVAR", "APT", "THOMPSON")
#: Set by MC-3's rule R-F (`scripts/mc_f15_premium_bucket_route.py`, run 1):
#: FEWEST made 6.6 members decisive and correct per 20-member bucket in 20
#: looks, against SWEEP 2.7, MAXVAR 3.2, APT 2.4, THOMPSON 5.6. MAXVAR and APT
#: lose because a member whose true presence is 0.5 never settles and keeps
#: drawing the look; round-robin does not (Frazier et al. 2008 note it is
#: asymptotically optimal). FEWEST is the round-robin.
QUOTA_POLICY = "FEWEST"
#: R1 — Locatelli, Gutzeit & Carpentier 2016's epsilon, chosen a priori in the
#: pre-registration's amendment 1.
APT_EPSILON = 0.05


def quota_state(hits: int, attempts: int) -> str:
    """P-R33's decisive bars on the store's Beta(1,1) posterior mean."""
    from adaptive_apex.prospecting.bucket_admission import (DECISIVE_ABSENT,
                                                            DECISIVE_PRESENT)
    mean = (PRIOR_A + hits) / (PRIOR_A + PRIOR_B + attempts)
    if mean >= DECISIVE_PRESENT:
        return STATE_PRESENT
    if mean <= DECISIVE_ABSENT:
        return STATE_ABSENT
    return UNDECIDED


def member_presence(records, *, family: str, members) -> list:
    """[(instrument, hits, attempts, state)] for one family over a bucket's
    members, in the members' given order. A member with no record has 0 of 0
    and reads undecided — it has never been looked at, never 'absent'."""
    mset = set(members)
    acc: dict = {}
    for r in records:
        if r.family == family and r.instrument in mset:
            h, a = acc.get(r.instrument, (0, 0))
            acc[r.instrument] = (h + r.n_hits, a + r.n_attempts)
    out = []
    for m in members:
        h, a = acc.get(m, (0, 0))
        out.append((m, h, a, quota_state(h, a)))
    return out


def choose_quota_member(candidates, *, policy: str = None, rng=None):
    """The member that carries the quota look, or None when every member is
    settled. `candidates` is [(instrument, hits, attempts)] in sweep order;
    ties keep sweep order (a stable choice, so the plan is reproducible).

    FEWEST: fewest attempts. MAXVAR: largest Beta posterior variance. APT
    (Locatelli et al. 2016, the thresholding bandit): the smallest
    sqrt(attempts + 2) * (|mean - 0.5| + epsilon). THOMPSON: a posterior
    draw closest to 0.5 (needs `rng`)."""
    pol = policy or QUOTA_POLICY
    if pol not in QUOTA_POLICIES:
        raise PresenceMisuse(f"quota policy {pol!r} is not one of {QUOTA_POLICIES}")
    open_ = [(i, m, h, a) for i, (m, h, a) in enumerate(candidates)
             if quota_state(h, a) == UNDECIDED]
    if not open_:
        return None

    def key(item):
        i, _m, h, a = item
        al, be = PRIOR_A + h, PRIOR_B + (a - h)
        mean = al / (al + be)
        if pol == "FEWEST":
            return (a, i)
        if pol == "MAXVAR":
            return (-(al * be) / ((al + be) ** 2 * (al + be + 1)), i)
        if pol == "APT":
            return (((a + 2) ** 0.5) * (abs(mean - 0.5) + APT_EPSILON), i)
        if rng is None:
            raise PresenceMisuse("THOMPSON draws from the posterior: pass a seeded rng")
        return (abs(rng.beta(al, be) - 0.5), i)

    return min(open_, key=key)[1]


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
        "n_passes": r.n_passes,
        # F333 / CL-1414: written only where measured, so a record with none
        # keeps the shape every earlier store had.
        **({"recorded_on": r.recorded_on} if r.recorded_on else {}),
        **({"attempts": [[a.at, a.trial_id, a.trial_id_basis, a.data_as_of,
                          a.run_id, a.seq, a.strategy_id]
                         for a in r.attempts]} if r.attempts else {}),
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
    return tuple(PresenceRecord(**{
        **d, "trial_ids": tuple(d.get("trial_ids") or ()),
        "attempts": tuple(PresenceAttempt(*a) for a in d.get("attempts") or ())})
        for d in rows)


def patch_pass_counts(rows, patch_of) -> dict:
    """F183 / CL-718: the judged-pass evidence of each patch, folded from the
    store's RECUT rows (raw dicts, as the allocator reads them).

    `patch_of(instrument)` maps a record's instrument to its patch, or None to
    leave the record out (an instrument not in today's universe, exactly as
    the allocator's hit fold leaves it out). Returns
    {patch: (passes or None, attempts)}. ONE record without a count makes its
    whole patch's passes None, UNMEASURED: a partial sum would read the
    missing records as zero passes, R4 clause (c)'s silent zero."""
    out: dict = {}
    for r in rows:
        if r.get("tier") != "recut":
            continue
        patch = patch_of(r.get("instrument"))
        if patch is None:
            continue
        passes, attempts = out.get(patch, (0, 0))
        n = r.get("n_passes")
        passes = None if (passes is None or n is None) else passes + int(n)
        out[patch] = (passes, attempts + int(r["n_attempts"]))
    return out
