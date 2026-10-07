"""F18 / CL-97 — the estate's OUTLIER POLICY, written before the model.

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
Arnott, Harvey & Markowitz (2019, *J. Financial Data Science*, item 3(d)):
*"Do not arbitrarily exclude outliers ... Ideally, a solid economic case
should be made for exclusion —before the model is estimated. In general, no
influential observations should be deleted. Assuming the observation is based
on valid data, the model should explain all data"*; and 3(e): *"the choice to
winsorize, and at which level, should be decided before constructing the
model."* Grade A. The nightly protocol lens reads both items ABSENT
(`HC.protocol.P3.4`, `.P3.5`).

**What the estate does today, measured 2026-10-07 — not what the fault row
said.** CL-97 says *"No outlier or winsorization policy exists anywhere"*
from a glob over FILE NAMES. The CONTENT holds four bad-data rules in four
different units, none of them written as policy, and none called on the path
that judges a strategy:

  =======  ===========================================  ==================  =========================
  id       where                                        unit                acts
  =======  ===========================================  ==================  =========================
  R50      `data_vendors/quality_checks.py`             simple return       flags; 0 production callers
  R6Z      `runtime/data_integrity.py` plausibility     z of the PRICE      live ingest
                                                         LEVEL vs prior 200
  R8MAD    `scripts/measure_strategy_metrics.py`        log return vs       EXCISES rows from the
           `_MAD_K` (R-A1)                              whole-series MAD    published metrics
  =======  ===========================================  ==================  =========================

Every one keys on the SIZE of a move. A data error has a different signature:
an isolated print far from BOTH neighbours, which the next bar undoes. On the
estate's own adjusted daily cache (134 series, 771,206 bars) R8MAD flags
6,949 bars, **82.6% of which PERSIST** (the next bar does not revert them)
and **31.7% of which fall on market-wide days** — real events, the crash days
AHM name as the egregious exclusion (*"delete the global financial crisis
data, the tech bubble or the 1987 market crash"*).

WHAT THIS MODULE IS
===================
The one owner of the policy, in three parts, each read from
`config/outlier_policy.yaml` (dated, written before any model reads it):

1. **DATA ERRORS are excluded, by ONE rule keyed on neighbours.**
   `neighbour_flags` is Barndorff-Nielsen, Hansen, Lunde & Shephard (2009,
   *Econometrics Journal*) rule Q4, applied to bar prices as their footnote 8
   allows: *"Delete entries for which the mid-quote deviated by more than 10
   mean absolute deviations from a rolling centered median (excluding the
   observation under consideration) of 50 observations (25 observations
   before and 25 after)."* Grade A, the standard TAQ cleaning step; the
   window is theirs, *"ad hoc, but validated through extensive
   experimentation"* — at TICK frequency. Re-validated here at bar frequency
   by `scripts/mc_f18_statistical_policy.py` (grade D). It runs on LOG prices
   so a decimal shift up and down are the same size. A non-positive price is
   an error with no statistic needed.
   **Two refusals, stated:** a neighbourhood with zero dispersion (a stale
   series) is NOT judged — no band exists, the estate's own precedent in
   `_dispersion`; and a bar without enough neighbours on BOTH sides is not
   judged, because a one-sided window cannot tell a spike from a jump. That
   second refusal is why this is a HISTORY rule: on a live feed the right
   neighbours do not exist yet, so live ingest QUARANTINES and this rule
   decides once the bar is `half_window` bars old.

2. **GENUINE EXTREMES are never excluded or capped in EVALUATION.** The P&L
   that feeds Sharpe, PSR, MinTRL or DSR is not winsorized and not trimmed.
   Bailey & López de Prado (2012, *J. Risk*, §2.4): skewness and kurtosis
   *"greatly impact"* the Sharpe's confidence bands; Goetzmann, Ingersoll,
   Spiegel & Welch (2007, *RFS*): a strategy whose rare losses are absent
   from the evaluated sample shows an inflated Sharpe. `winsorize` exists
   ONLY to measure that flattery as a labelled sensitivity
   (`winsorization_flattery`), never to produce a headline figure.

3. **WINSORIZATION IN SIGNAL CONSTRUCTION is permitted only at a level
   declared in the config, dated, before the family is built.** No family
   winsorizes a feature today; the config says so, and `declared_level`
   REFUSES a family with no declaration rather than defaulting.

Every exclusion is a record (`Exclusion`) naming its rule, the rule's
version, the statistic and the band — AHM's checklist question *"If outliers
are excluded, are the exclusion rules reasonable?"* is answerable only from
such a record.

WHAT IT DOES NOT DO
===================
It is wired into NOTHING. Moving any decision path onto it — the judge, the
metrics publisher, the live gate — changes what that path reads, which is
HALT class 7 (*"any number a decision path newly reads"*,
`config/delegation_interval.yaml`), and each consumer belongs to another
cluster. The registered existing rules are recorded at their CURRENT values
with the policy's measured finding against each; none is changed here.

Deterministic: no clock, no randomness.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import List, Mapping, Optional, Sequence, Tuple

POLICY_PATH = os.path.join("config", "outlier_policy.yaml")

NONPOSITIVE = "nonpositive_price"
NEIGHBOUR = "neighbour_deviation"


class OutlierPolicyMisuse(Exception):
    """The policy was asked something it cannot answer honestly."""


@dataclass(frozen=True)
class Exclusion:
    """One excluded bar and the rule that excluded it."""

    index: int
    rule: str
    rule_version: int
    statistic: Optional[float]   # deviation in neighbourhood-scale units
    band: Optional[float]        # the rule's k

    def as_record(self) -> dict:
        return {"index": self.index, "rule": self.rule,
                "rule_version": self.rule_version,
                "statistic": self.statistic, "band": self.band}


@dataclass(frozen=True)
class NeighbourScan:
    """What the rule did to one series — including what it could not judge."""

    exclusions: Tuple[Exclusion, ...]
    judged: int
    unjudged_edge: int
    unjudged_degenerate: int

    @property
    def indices(self) -> List[int]:
        return [e.index for e in self.exclusions]


def _median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _tick(seq: Sequence[float]) -> float:
    """The smallest positive step between consecutive log prices — the
    series' own price increment, inferred, since a bar carries no tick size."""
    steps = [abs(b - a) for a, b in zip(seq, seq[1:]) if b != a]
    return min(steps) if steps else 0.0


def neighbour_flags(prices: Sequence[float], *, half_window: int, k: float,
                    min_side: int, granularity_ticks: float,
                    rule_version: int) -> NeighbourScan:
    """BNHLS (2009) Q4 on bar log-prices: flag bar i when its log price is
    more than `k` mean absolute deviations PLUS a granularity allowance from
    the median of its neighbourhood — up to `half_window` bars each side,
    EXCLUDING bar i.

    **The granularity allowance is Brownlees & Gallo's (2006) gamma**, *"a
    granularity parameter ... a multiple of the minimum price variation"*.
    It was left out of the first draft of this function and the estate's own
    cache refuted that within the hour: MXNZAR is quantised to one
    significant digit, so one price increment (0.0007 -> 0.0008) is ~13%,
    the neighbourhood's dispersion is near zero, and 27 of the first 30
    daily exclusions were single increments of a valid series. A bar carries
    no tick size, so the increment is INFERRED as the smallest positive step
    among the neighbours (`_tick`), and the allowance is
    `granularity_ticks` of it.

    `min_side` neighbours are required on EACH side; with fewer the bar is
    counted as unjudged, never as clean or as an error. Every argument is
    REQUIRED: the values live in the dated policy file, and a default here
    would be a second, undated copy of them.
    """
    if half_window < 1 or min_side < 1 or min_side > half_window:
        raise OutlierPolicyMisuse(
            f"need 1 <= min_side ({min_side}) <= half_window ({half_window})")
    if k <= 0:
        raise OutlierPolicyMisuse("k must be positive")
    if granularity_ticks < 0:
        raise OutlierPolicyMisuse("granularity_ticks cannot be negative")
    n = len(prices)
    logs: List[Optional[float]] = [math.log(p) if p > 0 else None for p in prices]
    out: List[Exclusion] = []
    judged = edge = degenerate = 0
    for i in range(n):
        if logs[i] is None:
            out.append(Exclusion(i, NONPOSITIVE, rule_version, None, None))
            continue
        left = [x for x in logs[max(0, i - half_window):i] if x is not None]
        right = [x for x in logs[i + 1:i + 1 + half_window] if x is not None]
        if len(left) < min_side or len(right) < min_side:
            edge += 1
            continue
        hood = left + right
        med = _median(hood)
        scale = sum(abs(x - med) for x in hood) / len(hood)
        if scale <= 0.0:
            degenerate += 1
            continue
        judged += 1
        ticks = [t for t in (_tick(left), _tick(right)) if t > 0]
        allowance = granularity_ticks * min(ticks) if ticks else 0.0
        dev = abs(logs[i] - med)
        if dev > k * scale + allowance:
            out.append(Exclusion(i, NEIGHBOUR, rule_version, dev / scale, k))
    return NeighbourScan(tuple(out), judged, edge, degenerate)


# ------------------------------------------------------------------ evaluation

def winsorize(returns: Sequence[float], *, lower_q: float,
              upper_q: float) -> List[float]:
    """Cap `returns` at their own empirical quantiles.

    **FOR MEASURING FLATTERY ONLY.** The policy forbids a winsorized series as
    an evaluation figure; this exists so the size of what it would hide can be
    reported beside the raw figure."""
    if not 0.0 <= lower_q < upper_q <= 1.0:
        raise OutlierPolicyMisuse("need 0 <= lower_q < upper_q <= 1")
    if len(returns) < 2:
        raise OutlierPolicyMisuse("nothing to winsorize")
    s = sorted(returns)
    lo = s[int(math.floor(lower_q * (len(s) - 1)))]
    hi = s[int(math.ceil(upper_q * (len(s) - 1)))]
    return [min(max(r, lo), hi) for r in returns]


@dataclass(frozen=True)
class Flattery:
    """What winsorizing a P&L series would change — the reason it is banned."""

    sharpe_raw: float
    sharpe_winsorized: float
    psr_raw: float
    psr_winsorized: float
    skew_raw: float
    skew_winsorized: float

    @property
    def sharpe_inflation(self) -> float:
        return self.sharpe_winsorized - self.sharpe_raw


def winsorization_flattery(returns: Sequence[float], *, lower_q: float,
                           upper_q: float) -> Flattery:
    """Sharpe and PSR (threshold 0) raw and winsorized, with the estate's own
    PSR (`deflated_sharpe.probabilistic_sharpe`) and moment conventions."""
    from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe

    def stats(xs):
        n = len(xs)
        m = sum(xs) / n
        d = [x - m for x in xs]
        s2 = sum(v * v for v in d) / n
        if s2 <= 0:
            raise OutlierPolicyMisuse("a series with no variance has no Sharpe")
        sd = math.sqrt(sum(v * v for v in d) / (n - 1))
        sk = (sum(v ** 3 for v in d) / n) / s2 ** 1.5
        ku = (sum(v ** 4 for v in d) / n) / s2 ** 2
        sr = m / sd
        return sr, probabilistic_sharpe(sharpe=sr, threshold=0.0,
                                        observations=n, skewness=sk,
                                        kurtosis=ku), sk

    w = winsorize(returns, lower_q=lower_q, upper_q=upper_q)
    sr0, p0, k0 = stats(list(returns))
    sr1, p1, k1 = stats(w)
    return Flattery(sr0, sr1, p0, p1, k0, k1)


# ---------------------------------------------------------------- the config

def load_policy(root: str = ".") -> dict:
    """The dated policy file. Refuses one missing its date or its three
    parts: an undated policy cannot show it was written before the model."""
    import yaml  # the estate's config reader; PyYAML is a stated dependency

    path = os.path.join(root, POLICY_PATH)
    with open(path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    for key in ("written_on", "data_errors", "evaluation", "features",
                "registered_rules"):
        if key not in doc:
            raise OutlierPolicyMisuse(f"{POLICY_PATH} carries no `{key}`")
    return doc


def scan_with_policy(prices: Sequence[float], policy: Mapping) -> NeighbourScan:
    """`neighbour_flags` at the policy's own values — the one route a caller
    should take, so no caller holds a copy of k or the window."""
    rule = policy["data_errors"]["rule"]
    return neighbour_flags(prices, half_window=int(rule["half_window"]),
                           k=float(rule["k"]), min_side=int(rule["min_side"]),
                           granularity_ticks=float(rule["granularity_ticks"]),
                           rule_version=int(rule["version"]))


def evaluation_may_winsorize(policy: Mapping) -> bool:
    """False by policy. Read from the file so a change to it is a dated,
    visible act rather than a flag flipped in code."""
    return bool(policy["evaluation"].get("winsorize_pnl", False))


def declared_level(policy: Mapping, family: str) -> Optional[Tuple[float, float]]:
    """The winsorization level a family declared BEFORE it was built, or None
    where it declared that it does not winsorize. A family absent from the
    declarations is REFUSED: silence is not a declaration of 'none'."""
    decl = (policy.get("features") or {}).get("declarations") or {}
    if family not in decl:
        default = (policy.get("features") or {}).get("undeclared")
        if default == "none_in_use":
            return None
        raise OutlierPolicyMisuse(
            f"family {family!r} has no winsorization declaration in "
            f"{POLICY_PATH}; declare one (dated) before the family is built")
    lv = decl[family]
    if lv in (None, "none"):
        return None
    return float(lv["lower_q"]), float(lv["upper_q"])
