"""P-R33 edge-family buckets — presence-profile admission, per the
ratified brackets (Hussain, 2026-09-02; spec node `edge_family_buckets`,
ledger addendum 176).

**THE GAP, NAMED BEFORE THE BUILD (R3).** P-R33 is now ratified with all
three brackets closed, and 1,802 instrument-level presence records sit
unfolded because `fold_odds` refuses to invent admission. This module IS
the admission — nothing here chooses; every constant below is the
ruling's own number.

THE RULING, ENFORCED CLAUSE BY CLAUSE
======================================
* **Decisive posteriors only**: a family compares for a pair only when
  BOTH instruments' presence posteriors are decisive — posterior mean
  P(present) >= 0.8 or <= 0.2 under the store's Beta(1,1) prior.
  Undecided families are EXCLUDED, never rounded (the ruling's words).
* **Distance** = disagreeing decisive-shared / decisive-shared; admission
  at distance exactly 0. No tolerance parameter EXISTS — adding one is a
  boundary ruling from bucket vindication evidence, not an argument here.
* **Overlap**: below 2 decisive shared families a pair is UNCOMPARABLE
  (R-CL-25 posture — never assumed similar). Membership weight k/(k+2)
  at overlap k, carried per instrument for P-R16's weighted pooling.
* **Decay (R-CL-26)**: a flagged instrument's membership weight is 0
  until cleared — it stays IN the bucket record (single-writer: the flag
  is the testing loop's fact) but pools nothing.
* **Boundaries**: cuts are versioned; recomputation is a research-lane
  boundary act; a re-cut is a new version, never an edit.
* **P-R35 stands** structurally: inputs are presence bits and counts;
  no performance quantity exists anywhere in this path.

DETERMINISM: pure functions; version and date supplied.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence, Set, Tuple

from adaptive_apex.prospecting.presence import PRIOR_A, PRIOR_B, PresenceRecord

STORE_VERSION = 1

#: The ruling's numbers — not this module's to tune.
DECISIVE_PRESENT = 0.8
DECISIVE_ABSENT = 0.2
MIN_DECISIVE_OVERLAP = 2


class AdmissionMisuse(Exception):
    pass


@dataclass(frozen=True)
class BucketCut:
    version: str
    cut_on: str
    #: instrument -> bucket id. Uncomparable instruments are absent —
    #: each waits alone, never assumed into a crowd.
    bucket_of: Mapping[str, str]
    #: instrument -> k/(k+2) membership weight (k = the instrument's
    #: decisive-family count, its evidence depth for pooling).
    membership_weight: Mapping[str, float]
    uncomparable: Tuple[str, ...]
    basis: str


def decisive_profile(records_for_instrument: Mapping[str, Tuple[int, int]]
                     ) -> Mapping[str, bool]:
    """family -> present, DECISIVE families only. Input: family ->
    (n_hits, n_attempts). Posterior mean under the store's Beta(1,1)."""
    out = {}
    for family, (hits, attempts) in records_for_instrument.items():
        mean = (PRIOR_A + hits) / (PRIOR_A + PRIOR_B + attempts)
        if mean >= DECISIVE_PRESENT:
            out[family] = True
        elif mean <= DECISIVE_ABSENT:
            out[family] = False
        # undecided: excluded, never rounded — the ruling's words.
    return out


def profiles_from_records(records: Sequence[PresenceRecord]
                          ) -> Mapping[str, Mapping[str, bool]]:
    """instrument -> decisive profile. Instrument-level only: tier-2
    `class:*` markers seed odds, not admission."""
    counts: dict = {}
    for r in records:
        if r.instrument.startswith("class:"):
            continue
        hits, attempts = counts.setdefault(r.instrument, {}).get(
            r.family, (0, 0))
        counts[r.instrument][r.family] = (hits + r.n_hits,
                                          attempts + r.n_attempts)
    return {inst: decisive_profile(fams) for inst, fams in counts.items()}


def cut_buckets(records: Sequence[PresenceRecord], *, version: str,
                cut_on: str,
                decayed: Optional[Set[str]] = None) -> BucketCut:
    profiles = profiles_from_records(records)
    if not profiles:
        raise AdmissionMisuse(
            "no instrument-level presence records — seed before cutting")
    names = sorted(profiles)
    parent = {n: n for n in names}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comparable: set = set()
    for i, a in enumerate(names):
        pa = profiles[a]
        for b in names[i + 1:]:
            pb = profiles[b]
            shared = [f for f in pa if f in pb]
            if len(shared) < MIN_DECISIVE_OVERLAP:
                continue
            comparable.update((a, b))
            if all(pa[f] == pb[f] for f in shared):  # distance exactly 0
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[rb] = ra

    blocs: dict = {}
    for n in names:
        if n in comparable:
            blocs.setdefault(find(n), []).append(n)
    bucket_of: dict = {}
    for i, root in enumerate(sorted(blocs)):
        for inst in blocs[root]:
            bucket_of[inst] = f"ebkt-{i:03d}"

    decayed = decayed or set()
    membership_weight = {}
    for inst in bucket_of:
        if inst in decayed:
            membership_weight[inst] = 0.0  # R-CL-26: zero until cleared
        else:
            k = len(profiles[inst])
            membership_weight[inst] = k / (k + 2)

    uncomparable = tuple(n for n in names if n not in comparable)
    return BucketCut(
        version=version, cut_on=cut_on,
        bucket_of=dict(sorted(bucket_of.items())),
        membership_weight=dict(sorted(membership_weight.items())),
        uncomparable=uncomparable,
        basis=(f"P-R33 ratified 2026-09-02 (addendum 176): decisive "
               f">= {DECISIVE_PRESENT} / <= {DECISIVE_ABSENT} posterior, "
               f"exact match over >= {MIN_DECISIVE_OVERLAP} decisive shared "
               f"families, weight k/(k+2); "
               f"{len(set(bucket_of.values()))} bucket(s) over "
               f"{len(bucket_of)} instrument(s), {len(uncomparable)} "
               f"uncomparable (never assumed similar), "
               f"{len(decayed & set(bucket_of))} decay-zeroed"))


def bucket_mapping_for_odds(cut: BucketCut,
                            records: Sequence[PresenceRecord]
                            ) -> Mapping[Tuple[str, str], str]:
    """(family, instrument) -> bucket id, for `fold_odds`."""
    return {(r.family, r.instrument): cut.bucket_of[r.instrument]
            for r in records if r.instrument in cut.bucket_of}


def save(cut: BucketCut, path) -> int:
    payload = {
        "store_version": STORE_VERSION, "version": cut.version,
        "cut_on": cut.cut_on, "basis": cut.basis,
        "instrument_count": len(cut.bucket_of),
        "bucket_of": dict(cut.bucket_of),
        "membership_weight": dict(cut.membership_weight),
        "uncomparable": list(cut.uncomparable),
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(cut.bucket_of)


def load(path) -> BucketCut:
    p = Path(path)
    if not p.exists():
        raise AdmissionMisuse(f"{p}: no bucket cut at this path")
    payload = json.loads(p.read_text(encoding="utf-8"))
    if payload.get("store_version") != STORE_VERSION:
        raise AdmissionMisuse(f"{p}: store_version "
                              f"{payload.get('store_version')!r} unsupported")
    if payload.get("instrument_count") != len(payload.get("bucket_of", {})):
        raise AdmissionMisuse(f"{p}: instrument census disagrees")
    return BucketCut(version=payload["version"], cut_on=payload["cut_on"],
                     bucket_of=payload["bucket_of"],
                     membership_weight=payload.get("membership_weight", {}),
                     uncomparable=tuple(payload.get("uncomparable", ())),
                     basis=payload.get("basis", ""))
