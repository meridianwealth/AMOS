"""Which judged rows owe a RE-RUN when the delay they were priced on is
superseded, and what each re-run may do: CL-520 as RULED.

F153 / CL-520. Hussain, ledger note under addendum 1148 (a383aeb7): *"A6's
recommendation is sound. my point wasn't re entry for all failed strategies
but ones which failed because of the delay we dont actually have"*. Read as:

1. CUTOVER, retire-only. A PASS priced on the a-priori bound (R-CL517-2's
   declared 3,600 / 3,660 s) is re-run once its venue has a measured
   execution delay or a bound DERIVED from the live bar loop's own decisions;
   a pass that fails under it is RETIRED, and a re-run never creates a pass.
2. DRIFT, retire-only. A PASS priced on a DERIVED bound is re-run when the
   venue's current derived bound moved MATERIALLY from it, by the rule
   `scripts/mc_cl520_rejudge_policy.py` pre-registered (P1):
   |ln b_new - ln b_old| > 1.96 sqrt(s_old^2 + s_new^2), s the bootstrap sd
   of ln(bound) at its n, and only when BOTH bounds stand on at least
   `DRIFT_FLOOR` decisions. The floor was read off that gate's results (19-24%
   noise firing at n 29, 3-4% at 100) and CONFIRMED on fresh seeds 1155 and
   20261112 (`artifacts/mc_cl520_rejudge_policy/floor_confirm_seeds_1155_20261112.json`:
   stationary fire at n 100, 7/150 and 6/150, upper CIs 0.093 and 0.085).
3. RE-ENTRY TO T1. A FAIL priced on the a-priori bound, i.e. one that failed on
   a delay the estate does not actually have, is re-run once a measured or
   derived figure exists. A re-run that PASSES re-enters T1 forward paper
   ONLY. It is never a creation pass for any other purpose, it reaches T2 and
   live only through their own gates, and the re-run is a COUNTED look (the
   live KC4 pool, and the row's second look). Break-tested in
   `scripts/mc_cl520_t1_reentry.py`.
4. The re-entrant's time limit stays out until its own pre-registered run.

Pure: the stores and the current figures are handed in; nothing is judged,
read from disk or written here. `scripts/run_bound_rejudge.py` is the wiring,
and `adaptive_apex/testing/forward_judge.py` turns a RETIRE outcome into the
stage record's one retire event.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import fill_convention as fc

VERSION = "rejudge-bound-1"
RULING = "CL-520 (note under addendum 1148)"
STORE = ("data", "loop_state", "bg_rejudge_bound.jsonl")

CUTOVER = "CUTOVER_RETIRE_ONLY"
DRIFT = "DRIFT_RETIRE_ONLY"
REENTRY = "T1_REENTRY"

RETIRE = "RETIRE"
KEEP = "KEEP"
REENTER_T1 = "REENTER_T1"
STAYS_FAILED = "STAYS_FAILED"

#: Both bounds must stand on at least this many decisions before a drift
#: re-check may fire. R1: derived from data, the pre-registered gate's own
#: results, confirmed on fresh seeds (module docstring).
DRIFT_FLOOR = 100
Z = 1.96

A_PRIORI = "A_PRIORI"
DERIVED = "DERIVED"

_N = re.compile(r"\bn (\d+)\b")
_SD = re.compile(r"\bln-sd ([0-9.]+)\b")


@dataclass(frozen=True)
class Figure:
    """The delay figure a venue has NOW: seconds, its kind, n, ln-sd, basis."""
    seconds: Optional[float]
    kind: Optional[str]          # "MEASURED" | DERIVED | None
    n: int = 0
    ln_sd: Optional[float] = None
    basis: str = ""


def basis_kind(latency_basis: str) -> Optional[str]:
    b = str(latency_basis or "")
    if b.startswith("A PRIORI BOUND"):
        return A_PRIORI
    if b.startswith("DERIVED BOUND"):
        return DERIVED
    return None


def n_and_sd(latency_basis: str) -> Tuple[int, Optional[float]]:
    b = str(latency_basis or "")
    m, s = _N.findall(b), _SD.search(b)
    return (int(m[-1]) if m else 0), (float(s.group(1)) if s else None)


def p1_fires(old_s: float, old_n: int, old_sd: Optional[float],
             new_s: float, new_n: int, new_sd: Optional[float]) -> Tuple[bool, str]:
    """The pre-registered drift test, with its floor."""
    if old_n < DRIFT_FLOOR or new_n < DRIFT_FLOOR:
        return False, f"below the floor: n {old_n} and {new_n}, {DRIFT_FLOOR} each needed"
    if old_sd is None or new_sd is None or old_s <= 0 or new_s <= 0:
        return False, "a bound's sampling spread is unrecorded"
    d = abs(math.log(new_s) - math.log(old_s))
    band = Z * math.sqrt(old_sd ** 2 + new_sd ** 2)
    return d > band, f"|ln ratio| {d:.4f} against the band {band:.4f}"


def _plan(row: Mapping) -> Mapping:
    return ((row.get("fill_convention") or {}).get("plan") or {}) if isinstance(row, Mapping) else {}


def targets(passes: Iterable[Mapping], failures: Iterable[Mapping],
            figure_of: Callable[[str], Figure],
            done: Optional[Iterable[str]] = None) -> List[dict]:
    """Every row owed a re-run now, with its kind. `figure_of(venue)` is the
    venue's current figure; `done` holds keys already re-run (one look per
    (row, figure) pair, so the same figure never re-runs a row twice)."""
    seen = set(done or ())
    out = []

    def consider(row, passed):
        if not fc.priced_under_bound(row):
            return
        plan = _plan(row)
        stood = str(plan.get("latency_basis") or "")
        kind = basis_kind(stood)
        venue = fc.venue_of_symbol(str(row.get("instrument") or ""))
        fig = figure_of(venue or "?")
        if fig.seconds is None:
            return
        if kind == A_PRIORI:
            what = CUTOVER if passed else REENTRY
            why = f"priced on the a-priori bound; the venue now has a {fig.kind} figure"
        elif kind == DERIVED and passed:
            on, osd = n_and_sd(stood)
            fires, why = p1_fires(float(plan.get("latency_s") or 0.0), on, osd,
                                  float(fig.seconds), fig.n, fig.ln_sd)
            if not fires:
                return
            what = DRIFT
        else:
            return                      # a derived-priced FAIL is never re-entered
        key = f"{row.get('strategy_id')}|{what}|{fig.basis}"
        if key in seen:
            return
        seen.add(key)
        out.append({"key": key, "kind": what, "strategy_id": row.get("strategy_id"),
                    "instrument": row.get("instrument"), "interval": row.get("interval"),
                    "family": row.get("family"), "venue": venue, "why": why,
                    "before": {"passed": passed, "latency_s": plan.get("latency_s"),
                               "latency_basis": stood[:300]},
                    "figure": {"seconds": fig.seconds, "kind": fig.kind, "n": fig.n,
                               "ln_sd": fig.ln_sd, "basis": fig.basis[:300]}})

    for r in passes:
        consider(r, True)
    for r in failures:
        consider(r, False)
    return out


def outcome(kind: str, rejudged_pass: bool) -> str:
    """Retire-only for a pass; re-entry to T1 only for an a-priori failure."""
    if kind in (CUTOVER, DRIFT):
        return KEEP if rejudged_pass else RETIRE
    if kind == REENTRY:
        return REENTER_T1 if rejudged_pass else STAYS_FAILED
    raise ValueError(f"not a re-run kind: {kind!r}")


def retire_causes(rows: Iterable[Mapping]) -> Dict[str, str]:
    """strategy_id -> the cause a RETIRE outcome hands the forward judge."""
    out = {}
    for r in rows:
        if r.get("outcome") == RETIRE and r.get("strategy_id"):
            out[str(r["strategy_id"])] = f"{RULING}: {r.get('kind')} {r.get('key')}"[:200]
    return out


def figure_now(venue: str, delay_record: Optional[Mapping], root=None) -> Figure:
    """The venue's current figure from the two owners, in the judge's order:
    the measured execution delay, else the bar loop's derived bound."""
    lat, basis = fc.measured_latency_s(delay_record, venue)
    if lat is not None:
        return Figure(lat, "MEASURED", 0, None, basis)
    from adaptive_apex.runtime.bar_scheduler import scheduler_bound
    b = scheduler_bound(venue, root)
    if b.seconds is None:
        return Figure(None, None, 0, None, b.basis)
    n, sd = n_and_sd(b.basis)
    return Figure(b.seconds, DERIVED, n, sd, "DERIVED BOUND (R-CL629-1 (iii)): " + b.basis)
