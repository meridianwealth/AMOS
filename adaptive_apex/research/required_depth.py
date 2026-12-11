"""How much data a cell needs BEFORE it spawns, and how many variants an
instrument's history can support — CL-41's two ruled mechanisms.

F03 (CL-41; ledger addendum 665):

* **(ii) THE VARIANT CAP** (2026-10-09, Hussain *"yes"*): *"cap how many
  variants may be tried on one instrument from its HOLDOUT span (Bailey,
  Borwein, López de Prado & Zhu's MinBTL), counted nominally per instrument
  across every family, bar size and re-ask, with re-asks counted per addendum
  643."*
* **(i) THE PARK LINE, TIERED** (2026-10-12, *"yes"*): *"tier the park line by
  a cell's OWN near-miss only, a near-miss being a cell that passed every door
  and KC4 except sample sufficiency ... FAIL-screened instruments are never
  tier 1; the re-judgement runs the whole judge, only on data that did not
  select the cell ... with every look counted"*, and the routing condition
  that a data-sufficiency failure enters open-items as ONE item per distinct
  missing input (`research/data_gaps.py` carries it).

THE GAP, NAMED (R3). CL-41: *"A flat 504-bar floor for every family and
speed ... MinTRL only AFTER the run on the observed Sharpe; MinBTL absent from
the codebase"* (`grep -ri minbtl` found it only in research scripts). The loop
spent trials on instruments already tried hundreds of times (median 26, q90
275, max 960 trial cells per instrument, `bg_progress.jsonl`), each look
raising the expected best null Sharpe, with nothing turning the depth on hand
into a limit on looks. This module is that limit and the park line, ported
from the ruled break-tests (`scripts/mc_cl41_required_depth.py`,
`scripts/mc_cl41_tiered_park.py`) with their constants, never re-derived.

THE SOURCE, QUOTED (A; read in the paper, Notices of the AMS 61(5), 2014):
*"Theorem 3.1. The Minimum Backtest Length (MinBTL, in years) needed to avoid
selecting a strategy with an IS Sharpe ratio of E[maxN] among N independent
strategies with an expected OOS Sharpe ratio of zero is MinBTL ≈
(((1−γ)Z⁻¹[1−1/N] + γZ⁻¹[1−1/(Ne)]) / E[maxN])² < 2 ln[N] / E[maxN]²"*, and,
AGAINST leaning on it hard: *"Proposition 2.1 assumed the N trials to be
independent, which leads to a quite conservative estimate. If the trials
performed were not independent, the number of independent trials N involved
can be derived using a dimension-reduction procedure."* The cap counts
NOMINAL variants (the ruling's word), so it is the conservative side of that
caveat by design, and says so.

THE PARK SHARPE 1.5, AND WHY ONE NUMBER (self-resolved, PROVISIONAL, R-F03-3).
The ruling's evidence ("with a Sharpe-1.5 park line it parks about 600 more
judged cells") is the break-test run in which 1.5 is BOTH the park line's
Sharpe and the MinBTL bar; the "12 vs 308" illustration beside it was a 0.75
bar. The production reads the run whose count was put to him: 1.5 for both.

κ (serial correlation). The park line is the door's power at κ = 1, the
i.i.d. door the judge itself runs — the tiered break-test's `PARK_SPAN` (4.81
years) is that figure. A κ > 1 parks more; it is recorded as a stated limit,
not applied.

DETERMINISM. Pure functions; the store readers read files and no clock.
"""

from __future__ import annotations

import ast
import json
import math
import os
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Mapping, Optional

from adaptive_apex.research.deflated_sharpe import (
    _norm_cdf, _norm_ppf, expected_max_sharpe)
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

#: The door's one-sided 5% critical value (`mc_cl41_required_depth.Z_DOOR`).
Z_DOOR = _norm_ppf(0.95)
#: The judge's holdout share (`research/holdout.boundary_for_dated`).
HOLDOUT_FRACTION = 0.25
#: The park Sharpe and the MinBTL bar. R1 — **ruled** (CL-41 (i)/(ii), the
#: run put to Hussain; see the module docstring, R-F03-3).
PARK_SHARPE = 1.5
#: Door power under which a cell PARKS. R1 — **ruled** (the break-test's
#: `POWER_PARK`, pre-registered 2026-10-09).
POWER_PARK = 0.5
#: The registered Sharpe a RE-JUDGEMENT block is sized at — never the cell's
#: own observed Sharpe (B6). R1 — **ruled** (tiered-park pre-registration).
REGISTERED_RETRY_SR = 1.0
#: A near-miss's calendar multiple ceiling. R1 — **ruled** (the
#: pre-registration's primary `near = 4.0`; B5 found it not fragile).
NEAR_MULTIPLE = 4.0

TIER_1 = "TIER 1 — FIX NOW, WORTH THE DATA"
TIER_2 = "TIER 2"

#: Progress outcomes that ARE a trial (the break-test's `TRIAL_OUTCOMES`):
#: a data gate or an ex-ante infeasible window is not a look.
TRIAL_OUTCOMES = ("toll gate", "screen", "pilot", "judged",
                  "holdout discipline", "cost abstain", "hunt-config")
#: F03 / CL-1349 (2026-12-11, session A1): outcomes a TRIAL_OUTCOMES prefix
#: matches that are NOT a look. The creation loop writes 'screen refused
#: before the look' when the screening stage refuses a cell before its
#: holdout is read, and its own comment says that spends no trial; the bare
#: prefix 'screen' counted it (2 keys on the live store, A2's measurement).
NOT_A_TRIAL = ("screen refused before the look",)


def is_trial(outcome: str) -> bool:
    """THE one predicate for 'this progress outcome is a trial' (CL-1349):
    `variants_spent`, the sweep context's rebuild from the store, and the
    loop's writer (`creation_gate.note_outcome`) all read it, so the
    in-memory count and the next day's rebuild cannot disagree."""
    out = str(outcome or "")
    return out.startswith(TRIAL_OUTCOMES) and not out.startswith(NOT_A_TRIAL)


def door_power(sr_ann: float, holdout_years: float, kappa: float = 1.0) -> float:
    if holdout_years <= 0:
        return 0.0
    return _norm_cdf((sr_ann * math.sqrt(holdout_years) - Z_DOOR) / math.sqrt(kappa))


def holdout_years_for(sr_ann: float, power: float, kappa: float = 1.0) -> float:
    zp = _norm_ppf(power)
    return ((Z_DOOR + zp * math.sqrt(kappa)) / sr_ann) ** 2


#: Total span under which the park line parks at kappa 1: 4.81 years.
PARK_SPAN_YEARS = holdout_years_for(PARK_SHARPE, POWER_PARK) / HOLDOUT_FRACTION
#: The fresh block a parked near-miss's re-judgement needs: 2.71 years.
FRESH_BLOCK_YEARS = holdout_years_for(REGISTERED_RETRY_SR, 0.5)


def _emax(n: int) -> float:
    return 0.0 if n <= 1 else expected_max_sharpe(trials=n, trial_sr_variance=1.0)


def minbtl_cap(span_years: float, sr_bar: float = PARK_SHARPE,
               ceiling: int = 100000) -> int:
    """MinBTL turned round: the most configurations `span_years` supports
    before the best is EXPECTED to show `sr_bar` with no edge. Matches the
    paper's figure: `minbtl_cap(5.0, 1.0) == 45`."""
    if span_years <= 0:
        return 1
    bound = sr_bar * math.sqrt(span_years)
    lo, hi = 1, 2
    while hi < ceiling and _emax(hi) <= bound:
        lo, hi = hi, hi * 2
    if hi >= ceiling:
        return ceiling
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _emax(mid) <= bound:
            lo = mid
        else:
            hi = mid
    return lo


def span_years(dates) -> Optional[float]:
    if not dates:
        return None
    from datetime import date
    try:
        a = date.fromisoformat(str(dates[0])[:10])
        b = date.fromisoformat(str(dates[-1])[:10])
    except ValueError:
        return None
    return max((b - a).days, 0) / 365.25


@dataclass(frozen=True)
class Depth:
    span_years: float
    holdout_years: float
    power: float
    cap: int
    spent: int
    park_power: bool
    park_cap: bool

    def as_dict(self) -> dict:
        return {"span_years": round(self.span_years, 3),
                "holdout_years": round(self.holdout_years, 3),
                "door_power_at_park_sharpe": round(self.power, 4),
                "variant_cap": self.cap, "variants_spent": self.spent,
                "park_power": self.park_power, "park_cap": self.park_cap,
                "park_sharpe": PARK_SHARPE,
                "basis": "CL-41 (i) and (ii), addendum 665; MinBTL on the "
                         "holdout span, nominal variants, re-asks per 643"}


def assess(*, span: float, spent: int) -> Depth:
    hy = span * HOLDOUT_FRACTION
    p = door_power(PARK_SHARPE, hy)
    cap = minbtl_cap(hy, PARK_SHARPE)
    return Depth(span, hy, p, cap, spent, p < POWER_PARK, spent + 1 > cap)


def variants_spent(progress_rows: Iterable[Mapping],
                   failure_rows: Iterable[Mapping] = ()) -> Counter:
    """Variants tried per instrument (the cell's symbol), NOMINAL: one per
    distinct (symbol, effect, interval) that reached a trial outcome, across
    every family and bar size; plus, per addendum 643, one for each
    re-judgement the holdout discipline ALLOWED and counted (a refused or
    overlapping re-read adds nothing — 642: re-reads are not trials)."""
    seen = set()
    for r in progress_rows:
        if not is_trial(r.get("outcome")):
            continue
        parts = str(r.get("cell") or "").split("|")
        if len(parts) < 2:
            continue
        iv = parts[2][1:] if len(parts) > 2 and parts[2].startswith("@") else "1d"
        seen.add((parts[0], parts[1], iv))
    c = Counter(sym for sym, _, _ in seen)
    for r in failure_rows:
        hd = r.get("holdout_discipline")
        if isinstance(hd, str):
            try:
                hd = ast.literal_eval(hd)
            except (ValueError, SyntaxError):
                hd = None
        # F70: a CL-41 (i) pre-sample retry is a counted look too.
        if isinstance(hd, Mapping) and hd.get("decision") in (
                "RETRY_ALLOWED", "PRESAMPLE_RETRY"):
            c[str(r.get("instrument") or "")] += 1
    return c


def read_jsonl(path: str):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def _doors(r: Mapping) -> Mapping:
    d = r.get("g1_doors") or {}
    if isinstance(d, str):
        try:
            d = ast.literal_eval(d)
        except (ValueError, SyntaxError):
            d = {}
    return d if isinstance(d, Mapping) else {}


def near_miss(row: Mapping) -> Optional[float]:
    """The calendar multiple of a cell that passed EVERY other door and KC4
    and failed only sample sufficiency, SHORT within `NEAR_MULTIPLE`; else
    None. Strict reading of the pre-registration's "every other gate door
    PASSED" — a door in any state but PASSED (CANNOT_EVALUATE included) is not
    a pass, which the break-test's code read loosely."""
    from adaptive_apex.research.sufficiency_attribution import SHORT, read_row
    rd = read_row(dict(row, g1_doors=_doors(row)))
    if rd.reading != SHORT:
        return None
    doors = _doors(row)
    if any(v != "PASSED" for d, v in doors.items() if d != "sample_sufficiency"):
        return None
    if not row.get("kc4_pass"):
        return None
    m = rd.calendar_multiple
    return m if m is not None and m <= NEAR_MULTIPLE else None


def tier(row: Mapping, screening_status: str) -> str:
    """CL-41 (i): tier 1 only on the cell's OWN near-miss, never for a
    FAIL-screened instrument; the sibling clause is dropped (it chased noise,
    lift 1.00-1.35)."""
    if screening_status == "FAIL":
        return TIER_2
    return TIER_1 if near_miss(row) is not None else TIER_2
