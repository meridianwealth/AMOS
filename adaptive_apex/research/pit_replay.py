r"""Point-in-time REPLAY through the paper engine — paper trading at historical
speed, labelled for admissibility, with its two double-checks (CL-57, CL-58,
CL-59; register row `L02 CR-PIT-REPLAY`; research/R-CL57-59-pit-replay.md).

THE GAP, NAMED BEFORE THE BUILD (R3)
=====================================
**What is missing:** the creation judge scores `run_specifications.single_returns`
(same-bar, half the round-trip cost on the flip); the paper engine
`testing.t1_paper.step_paper` walks LIVE bars one day at a time (decide at
t-1, fill at t's close worsened by the full side cost). Nothing hands the
paper engine a historical series over a reserved window, so forward evidence
accrues at calendar speed — measured 2026-10-05 on the fourteen pass cells:
the two conventions AGREE IN SIGN on 14 of 14 and differ in level up to
3.05x, and 9 of 14 reserved windows hold 30+ completed round trips
(`scripts/measure_pit_replay.py`). **And the level gap is NOT cost, which
CL-57 reads it as:** paper reads HIGHER on ten of the fourteen cells, and
the gap decomposes into the return convention (the backtest streams LOG
returns, the engine compounds SIMPLE ones: +0.015 to +0.237 on twelve cells,
negative on two) plus ONE MORE BAR of delay (-0.569 to +0.399, the larger
term). T-R1's pessimism is a claim about FILLS and holds exactly there. The information is there; no path reads
it. And were a path built naively it would carry two faults the log names:
nothing PROVES a replay did not look ahead (CL-58: the permutation test has
no production caller; no planted leak is ever rejected), and nothing RECORDS
whether the window was reserved before the family touched it (CL-59: the
reservation store I46 built has zero rows; "unseen" is asserted, never
checked).

**What the system does in its absence:** the paper book produced six trades in
twenty-two days; 21.4 trades a strategy-year against a 30-observation floor
is about 1.4 years per verdict. That is the binding constraint on the first
live-ready strategy (`CLAUDE.md`, 2026-09-23).

WHAT THIS MODULE IS, IN FOUR PARTS, EACH SEPARABLE
====================================================
1. **The PATH — `replay_window`.** Runs the SHIPPED `step_paper` — never a
   copy — over the reserved window with `start_after` = the last development
   bar, into REPLAY stores (its own state and telemetry files). The engine's
   contract says history before admission *"would write reconstructed trades
   into a decision-time store ... and dress a backtest up as forward
   evidence"*; this module honours it by construction: a store path under the
   decision-time tester directory is REFUSED, and every row it writes is
   labelled a replay. Round trips are counted on the position sequence
   (`pilot_test.round_trips`, L01's one definition); regimes are the causal
   labels inside the window.
2. **The SNOOPING double-check — `admissibility`.** CL-59's rule, derived from
   the row's own words *"reserved before the family touched it"* and made
   checkable from two records: the reservation (`holdout_reservation`,
   `reserved_on`) and the FIRST LOOK — the earliest registered trial on that
   instrument and family in the pool. ADMISSIBLE only where a reservation
   exists AND `reserved_on` is on or before the first look; otherwise
   WINDOW-CONTAMINATED with the look named (its date and trial id), or
   UNRESERVED where no record exists. The family convention's fix date and the
   map version ride on the label for the audit (the row's (b) and (c)), and a
   replay of any of the sixteen existing families on a window their first
   look predates is contaminated by construction — which is the finding, not
   an exception. **PROVISIONAL (R1: derived from CL-59's own text and the
   two stores; Hussain's to confirm — see the research note, ruling 1).**
3. **The LOOKAHEAD double-check — two plants.** `timing_skill` runs
   `monte_carlo.signal_permutation` on the REPLAYED positions against the
   window's asset returns (CL-28's uncalled test gets its caller) and reports
   the p-value at the level KC4 already rules (0.05, cited not chosen) —
   REPORTED on the record, never a gate, because no ruling makes it one.
   `replay_window` REFUSES a candidate whose `candidate_basis` is
   "full-series": a rule chosen on the window it is replayed on is the leak
   addendum 454 measured (36 of 48 cells moved, 2 passes from 0), and a
   replay must carry where its candidate came from.
4. **The LOOK — `record_replay`.** Every replay is one row in an append-only
   ledger beside the pool (`data/trials/pit_replays.jsonl`): strategy, window,
   admissibility label, paper Sharpe, trips, regimes, permutation p, the
   candidate basis. **One look per window per strategy**: a second replay of
   the same key is REFUSED unless `relook=True`, and a relook is written as a
   counted second look (addendum 380: a relook is a trial, and a passing
   replay must be able to UN-pass). The ledger is NOT the trial registry —
   a seventh `TrialType` would move every deflated score — so the caller
   registers the look there under the existing vocabulary when it judges.

WHAT THIS DOES THAT THE MEASUREMENT DID NOT REQUIRE
=====================================================
The measurement needed only the path. The admissibility label, the refusal
of a full-series candidate, the permutation report, the one-look rule and
the store-path refusal are what make a replay EVIDENCE rather than a number
— and each is pinned RED-able in `scripts/mc_pit_replay.py`.

NOT DONE HERE, NAMED: the universe half (a replay today still trades names
whose survival it could not have known — F04/F05 built the derivation and
the store still reads one status); the tester loop's wiring (which stage
calls `replay_window` on admission is the testing track's step).

DETERMINISM: dates from the data; the permutation seed is threaded; no
clock is read on a decision path (`replay_on` is a parameter).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.holdout_reservation import Reservation
from adaptive_apex.research.pilot_test import round_trips
from adaptive_apex.testing.t1_paper import step_paper

#: The level the permutation p is REPORTED against — KC4's ruled level, cited.
PERMUTATION_LEVEL = 0.05
#: Admissibility states.
ADMISSIBLE = "ADMISSIBLE"
CONTAMINATED = "WINDOW-CONTAMINATED"
UNRESERVED = "UNRESERVED"
#: Where a replay's candidate came from. "full-series" is REFUSED.
CANDIDATE_BASES = ("pre-registered", "dev-chosen", "full-series")
DEFAULT_LEDGER_BASENAME = "pit_replays.jsonl"
#: The decision-time stores a replay may never write (T1's own contract).
DECISION_TIME_DIRS = ("tester",)


class ReplayRefused(ValueError):
    """The replay was asked for in a way its own rules forbid."""


@dataclass(frozen=True)
class Admissibility:
    state: str
    reason: str
    reserved_on: Optional[str]
    first_look_on: Optional[str]
    first_look_id: Optional[str]
    family_fixed_on: Optional[str]
    map_version: Optional[str]

    @property
    def admissible(self) -> bool:
        return self.state == ADMISSIBLE


def admissibility(reservation: Optional[Reservation], *, first_look_on: Optional[str],
                  first_look_id: Optional[str] = None, family_fixed_on: Optional[str] = None,
                  map_version: Optional[str] = None) -> Admissibility:
    """CL-59's rule: a replay is forward evidence only where the window was
    reserved BEFORE the family touched the instrument.

    `first_look_on` is the date of the earliest registered trial on this
    (instrument, family) in the pool — the family "touching" the series in
    the only form the estate records. None means no look is on record, which
    is admissible if the reservation exists: nothing touched it yet.
    """
    if reservation is None:
        return Admissibility(UNRESERVED, "no reservation on record: the boundary was never fixed "
                             "before the series was read, so nothing can say the window was unseen "
                             "(CL-59)", None, first_look_on, first_look_id, family_fixed_on, map_version)
    r_on = reservation.reserved_on
    if first_look_on is not None and r_on > first_look_on:
        return Admissibility(
            CONTAMINATED,
            f"the window was reserved on {r_on} but this family's first registered look at the "
            f"instrument is {first_look_on}" + (f" ({first_look_id})" if first_look_id else "") +
            ": a selection on the very window the replay scores; labelled, counted as a look, "
            "never forward evidence toward a pre-registered window",
            r_on, first_look_on, first_look_id, family_fixed_on, map_version)
    return Admissibility(ADMISSIBLE, f"reserved on {r_on}, before the family's first look"
                         + (f" ({first_look_on})" if first_look_on else " (none on record)")
                         + "; order and boundary, not purity (Szollosi et al. 2020)",
                         r_on, first_look_on, first_look_id, family_fixed_on, map_version)


def first_look(pool_rows: Sequence[Mapping], *, instrument: str, family: str):
    """(date, trial_id) of the earliest REGISTERED trial on this instrument
    and family in the pool, or (None, None). `instrument_bar_size` rows read
    'SYM 1d'; the instrument is matched on its first token."""
    best = (None, None)
    for r in pool_rows:
        if r.get("event") != "REGISTERED" or r.get("family") != family:
            continue
        ibs = str(r.get("instrument_bar_size") or "")
        if ibs.split(" ")[0] != instrument:
            continue
        d = r.get("date") or ""
        if best[0] is None or d < best[0]:
            best = (d, r.get("trial_id"))
    return best


@dataclass(frozen=True)
class ReplayResult:
    strategy_id: str
    instrument: str
    family: str
    candidate: dict
    candidate_basis: str
    window_start: str
    window_end: str
    window_bars: int
    paper_trades: int
    paper_sharpe: Optional[float]
    paper_net_return: Optional[float]
    round_trips_opened: int
    round_trips_completed: int
    regimes_spanned: int
    equity_points: tuple
    positions: tuple
    admissibility: Admissibility


def _refuse_decision_time_store(path) -> None:
    parts = {p.lower() for p in Path(path).resolve().parts}
    if any(d in parts for d in DECISION_TIME_DIRS) and "replay" not in parts:
        raise ReplayRefused(
            f"{path}: a replay may not write into a decision-time store. T1's own contract: "
            "replaying history there would dress a backtest up as forward evidence. Use a store "
            "whose path carries 'replay'.")


def _sharpe(rets: Sequence[float]) -> Optional[float]:
    if len(rets) < 2:
        return None
    m = sum(rets) / len(rets)
    var = sum((x - m) ** 2 for x in rets) / (len(rets) - 1)
    return (m / math.sqrt(var)) * math.sqrt(252) if var > 0 else None


def replay_window(*, strategy_id: str, family: str, instrument: str, candidate: Mapping,
                  candidate_basis: str, series: Sequence, dev_n: int, cost_side: float,
                  positions: Sequence, regime_labels: Mapping, admissibility: Admissibility,
                  replay_store_dir) -> ReplayResult:
    """Run the shipped paper engine over the reserved window into replay stores.

    `series` is the dated close series the rule was judged on (WARMUP
    included); `dev_n` is the development length in RETURN bars, i.e. the
    holdout starts at series index WARMUP + dev_n; `positions` is the rule's
    position at every series bar from WARMUP (the one definition of a trade,
    L01), `regime_labels` the causal labels keyed by date.
    """
    if candidate_basis not in CANDIDATE_BASES:
        raise ReplayRefused(f"candidate_basis {candidate_basis!r} is not one of {CANDIDATE_BASES}")
    if candidate_basis == "full-series":
        raise ReplayRefused(
            "the candidate was chosen on the full series, holdout included — the leak addendum 454 "
            "measured (36 of 48 cells moved, 2 passes from 0). A replay of it would score the "
            "window it was chosen on. REFUSED; choose on the development span or pre-register.")
    import scripts.run_specifications as rs
    warm = rs.WARMUP
    n_ret = len(series) - warm
    if not 0 < dev_n < n_ret:
        raise ReplayRefused(f"dev_n {dev_n} leaves no window inside {n_ret} return bars")
    if len(positions) != n_ret:
        raise ReplayRefused(f"{len(positions)} positions against {n_ret} return bars: the position "
                            "sequence must cover the series from WARMUP bar for bar")
    store = Path(replay_store_dir)
    _refuse_decision_time_store(store)
    store.mkdir(parents=True, exist_ok=True)
    state = store / f"replay_state_{strategy_id}.jsonl"
    tele = store / f"replay_telemetry_{strategy_id}.jsonl"
    start_after = series[warm + dev_n - 1][0]
    r = step_paper(state, tele, strategy_id=f"REPLAY-{strategy_id}", family=family,
                   instrument=instrument, params=dict(candidate), series=series,
                   cost_side=cost_side, start_after=start_after)
    eq = [p["equity"] for p in r["equity_points"]]
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq))]
    win_pos = list(positions[dev_n:])
    opened, done = round_trips(win_pos, prior=positions[dev_n - 1] if dev_n else 0)
    win_dates = [series[warm + k][0] for k in range(dev_n, n_ret)]
    states = set()
    for d in win_dates:
        v = regime_labels.get(d)
        if isinstance(v, tuple) and len(v) == 2:
            if v[1] != "FILTERED":
                raise ReplayRefused(f"label at {d} is not FILTERED: a replay whose regime coverage "
                                    "rests on hindsight labels claims breadth it would not have had")
            states.add(v[0])
    return ReplayResult(
        strategy_id=strategy_id, instrument=instrument, family=family, candidate=dict(candidate),
        candidate_basis=candidate_basis, window_start=win_dates[0], window_end=win_dates[-1],
        window_bars=len(win_dates), paper_trades=len(r["trades"]), paper_sharpe=_sharpe(rets),
        paper_net_return=(eq[-1] - 1.0) if eq else None, round_trips_opened=opened,
        round_trips_completed=done, regimes_spanned=len(states), equity_points=tuple(eq),
        positions=tuple(win_pos), admissibility=admissibility)


def timing_skill(*, positions: Sequence[float], asset_returns: Sequence[float], seed: int,
                 permutations: int = 1000):
    """CL-58's second double-check: Masters' permutation on the REPLAYED positions.
    Reported at KC4's ruled level; never a gate here."""
    from adaptive_apex.research.monte_carlo import signal_permutation
    sp = signal_permutation(positions=list(positions), asset_returns=list(asset_returns),
                            permutations=permutations, seed=seed)
    return {"p_value": sp.p_value, "level": PERMUTATION_LEVEL,
            "timing_beats_chance": sp.p_value < PERMUTATION_LEVEL,
            "realised_return": sp.realised_return, "permuted_mean": sp.permuted_mean}


def ledger_beside_pool(pool_path) -> str:
    return os.path.join(os.path.dirname(str(pool_path)) or ".", DEFAULT_LEDGER_BASENAME)


def _rows(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def record_replay(path, result: ReplayResult, *, replay_on: str, timing: Optional[Mapping] = None,
                  relook: bool = False) -> dict:
    """One look per window per strategy, append-only. A second look needs
    `relook=True` and is written as the counted look it is (addendum 380)."""
    key = (result.strategy_id, result.window_start, result.window_end)
    prior = [r for r in _rows(path)
             if (r.get("strategy_id"), r.get("window_start"), r.get("window_end")) == key]
    if prior and not relook:
        raise ReplayRefused(
            f"{result.strategy_id} has already been replayed on {result.window_start}..{result.window_end} "
            f"({len(prior)} look(s) on record). A second look is a counted trial, never a free re-run: "
            "pass relook=True and register the look.")
    row = {
        "strategy_id": result.strategy_id, "instrument": result.instrument, "family": result.family,
        "candidate": result.candidate, "candidate_basis": result.candidate_basis,
        "window_start": result.window_start, "window_end": result.window_end,
        "window_bars": result.window_bars, "paper_trades": result.paper_trades,
        "paper_sharpe": result.paper_sharpe, "paper_net_return": result.paper_net_return,
        "round_trips_completed": result.round_trips_completed, "regimes_spanned": result.regimes_spanned,
        "admissibility": asdict(result.admissibility), "timing": dict(timing) if timing else None,
        "look_number": len(prior) + 1, "relook": bool(relook), "replay_on": replay_on,
        "kind": "pit_replay",
    }
    os.makedirs(os.path.dirname(str(path)) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    return row
