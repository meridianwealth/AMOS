"""Same exposure held twice in the paper book: surfaced from BEHAVIOUR, not labels.

**THE GAP, NAMED BEFORE THE BUILD (R3; F13 / CL-1143, session A10,
2026-12-10).** `scripts/loop_tester.py`'s intake sweep surfaced a
near-duplicate only when a new strategy's (family, instrument) was already
admitted. That is the very key `testing/intake.verify` PARKS on (addendum
141, `_spec_key`), so the surfacing could not fire: 2,502 progress rows carry
`duplicates_surfaced` and every one is empty. Meanwhile HOLD-DPLM.LSE-1d
(buy_and_hold) and S-BG-12567 (ma_crossover) on DPLM.LSE ran at paper return
correlation 0.9946 over 29 shared days: one bet, two forward records, and
nothing said so.

**What the system did in its absence:** two paper records of one exposure
read as two pieces of forward evidence, and T-R15..T-R18's slot allocation
was never told there was a question. Admission is NOT in question here: the
loop's docstring rules near-duplicates are admitted and only SURFACED.

WHAT THIS DOES THAT THE ROW'S CHECK DOES NOT REQUIRE
======================================================
* It reads the PAPER RETURNS, so a copy under any family, any spelling
  (`ma_cross` / `ma_crossover`) or any instrument (a hold and a proxy of it)
  is seen, not only the DPLM pair the row names.
* It refuses to call a pair one exposure on a short window's point estimate:
  a pair is surfaced only when the LOWER two-sided 95% bound of its Fisher-z
  interval exceeds `shortlist.CLUSTER_LINKAGE` (0.70, the estate's existing
  return-correlation bloc line, reused, not re-chosen). On 2026-12-10, 39
  pairs had r >= 0.70 on 25-29 shared days, mostly sector neighbours in one
  market move; 6 clear the bound.
* At intake, before any paper return exists, it names every admitted
  strategy on the same instrument whatever its family: a label match, stated
  as one.

Nothing here decides. Deterministic: no clock, no randomness.

**WHAT IS WIRED, AND WHAT IS NOT (dated 2026-12-10, the gate's verdict).**
Only `instrument_overlaps` is wired (the tester's intake sweep). The
behavioural readings are NOT wired: both pre-registered rules were NOT
ADOPTED by their gates. Trial 1, the Pearson bound above
(`same_exposure_pairs`, `scripts/mc_cl1143_same_exposure.py`, record
`artifacts/gate/mc_cl1143_same_exposure_run1_bfbbbc3c.json`), surfaced
true-rho 0.6 pairs 19-48% of the time under a 2-day common shock. Trial 2,
the rank bound (`spearman`, `rank_lower`,
`scripts/mc_cl1143_same_exposure_rank.py`), held its false rate at or under
7.5% everywhere but caught a rho-0.95 copy under t3 tails at n 26-29 only
79-82% of the time, below the pre-registered 95%. They stay here as the
seam the next trial starts from, with their verdicts, not as a reading.

R1 — BASES: `CLUSTER_LINKAGE` is `compliance/shortlist.py`'s (chosen a
priori there: r^2 = 0.49, the second name repeats more than it adds).
`Z_95` is `testing/evidence_sizing.Z_95` (T-R3's alpha 0.05, two-sided).
The interval is Fisher's z-transform (Fisher 1921), whose standard error is
1/sqrt(n - 3).
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.compliance.shortlist import CLUSTER_LINKAGE
from adaptive_apex.stats.alignment import pearson
from adaptive_apex.testing.evidence_sizing import Z_95


@dataclass(frozen=True)
class SameExposure:
    a: str
    b: str
    n: int
    r: float
    lower: float

    def as_record(self) -> dict:
        return {"a": self.a, "b": self.b, "shared_days": self.n,
                "r": round(self.r, 4), "lower95": round(self.lower, 4)}


def _pearson(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """`stats.alignment.pearson`, the estate's one coefficient (None, never
    0.0, on a zero-variance leg), clamped to [-1, 1] for the z-transform."""
    r = pearson(x, y)
    return None if r is None else max(-1.0, min(1.0, r))


def fisher_lower(r: float, n: int, z: float = Z_95) -> Optional[float]:
    """Lower two-sided bound of r by Fisher's z; None when n - 3 < 1."""
    if n - 3 < 1:
        return None
    r = max(-0.999999999, min(0.999999999, r))
    return math.tanh(math.atanh(r) - z / math.sqrt(n - 3))


#: Fieller, Hartley & Pearson (1957, Biometrika 44): the variance of Fisher's
#: z applied to Spearman's r_s is about 1.06/(n - 3). R1: primary source cited
#: (as commonly cited; the paper was not read in this build's run).
SPEARMAN_Z_VARIANCE = 1.06


def _ranks(v: Sequence[float]) -> List[float]:
    """Average ranks (ties share the mean of their positions)."""
    order = sorted(range(len(v)), key=lambda i: v[i])
    ranks = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(x: Sequence[float], y: Sequence[float]) -> Optional[float]:
    """Spearman's r_s: Pearson on average ranks; None on a constant leg."""
    return _pearson(_ranks(x), _ranks(y))


def rank_lower(r_s: float, n: int, z: float = Z_95) -> Optional[float]:
    """Lower two-sided bound of r_s by Fisher's z with Fieller-Hartley-Pearson's
    variance 1.06/(n - 3); None when n - 3 < 1."""
    if n - 3 < 1:
        return None
    r_s = max(-0.999999999, min(0.999999999, r_s))
    return math.tanh(math.atanh(r_s) - z * math.sqrt(SPEARMAN_Z_VARIANCE / (n - 3)))


def same_exposure_pairs(series: Mapping[str, Mapping[str, float]], *,
                        linkage: float = CLUSTER_LINKAGE,
                        z: float = Z_95) -> List[SameExposure]:
    """Every pair whose shared-date return correlation is DEMONSTRABLY above
    `linkage` (its lower bound clears it), sorted by (a, b)."""
    out: List[SameExposure] = []
    for a, b in itertools.combinations(sorted(series), 2):
        common = sorted(set(series[a]) & set(series[b]))
        r = _pearson([series[a][d] for d in common],
                     [series[b][d] for d in common])
        if r is None:
            continue
        lo = fisher_lower(r, len(common), z)
        if lo is not None and lo > linkage:
            out.append(SameExposure(a, b, len(common), r, lo))
    return out


def instrument_overlaps(*, candidate_instruments: Iterable[str],
                        admitted_rows: Iterable[Mapping]
                        ) -> List[Tuple[str, str, str]]:
    """(admitted id, shared instrument, its family) for every admitted
    strategy trading an instrument the candidate trades, ANY family."""
    want = {str(i) for i in candidate_instruments if i}
    hits = []
    for row in admitted_rows:
        insts = row.get("instruments") or [row.get("instrument")]
        for inst in insts:
            if inst and str(inst) in want:
                hits.append((str(row.get("strategy_id")), str(inst),
                             str(row.get("family"))))
    return sorted(set(hits))


def measure(root: str) -> dict:
    """The tester cycle's reading: same-exposure pairs among the admitted
    strategies' paper returns (`g3_resolution.paper_daily_returns`, the
    estate's one reader of a paper equity path)."""
    import pathlib
    from adaptive_apex.governance import jsonl_rows
    from adaptive_apex.testing.g3_resolution import paper_daily_returns
    base = pathlib.Path(root) / "data" / "tester"
    reg = base / "registry.jsonl"
    state = base / "t1_state.jsonl"
    if not reg.exists() or not state.exists():
        return {"strategies": 0, "pairs": [], "basis": _BASIS}
    ids = sorted({str(r.get("strategy_id")) for r in jsonl_rows.rows(reg)
                  if r.get("strategy_id")})
    rows = list(jsonl_rows.rows(state))
    series = {}
    for sid in ids:
        rets = paper_daily_returns(rows, sid)
        if len(rets) >= 2:
            series[sid] = dict(rets)
    pairs = same_exposure_pairs(series)
    return {"strategies": len(series), "pairs": [p.as_record() for p in pairs],
            "basis": _BASIS}


_BASIS = (f"lower 95% Fisher-z bound of paper return r > CLUSTER_LINKAGE "
          f"{CLUSTER_LINKAGE}; surfaced only, decides nothing (CL-1143)")
