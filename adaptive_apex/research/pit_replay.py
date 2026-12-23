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
from adaptive_apex.testing.t1_paper import step_paper, step_paper_averaged
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)

#: The level the permutation p is REPORTED against — KC4's ruled level, cited.
PERMUTATION_LEVEL = 0.05
#: Admissibility states.
ADMISSIBLE = "ADMISSIBLE"
CONTAMINATED = "WINDOW-CONTAMINATED"
UNRESERVED = "UNRESERVED"
#: F199 / CL-59 R1: the register carries no fix for the family, so no bar can be called unseen.
FIX_UNKNOWN = "FIX_UNKNOWN"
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
    #: F199 / CL-59 R1: the window's bars on or before the family's last fix, and after it.
    seen_bars: Optional[int] = None
    unseen_bars: Optional[int] = None
    first_unseen_on: Optional[str] = None
    fix_basis: Optional[str] = None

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


def admissibility_r1(reservation: Optional[Reservation], *, last_fix, window_dates: Sequence[str],
                     first_look_on: Optional[str], first_look_id: Optional[str] = None,
                     map_version: Optional[str] = None) -> Admissibility:
    """CL-59, AS RULED (R1; Hussain, "yes", ledger note 7b8a7f23, addendum 1316).

    ADMISSIBLE describes ONLY the window bars after the family's LAST fix
    (`family_fixes.last_fix`: grid commit, convention version, map version), on ONE clock, each
    bar's market date against the fix date. `seen_bars` and `unseen_bars` are recorded, and the
    reservation is the BOUNDARY only: it is no longer read as evidence that anything was unseen.
    `first_look_on` rides on the label for the audit and decides nothing.

    States: UNRESERVED (no boundary on record), FIX_UNKNOWN (the register carries no fix for
    the family), WINDOW-CONTAMINATED (every window bar is on or before the fix), and ADMISSIBLE
    (some bars after it, and the label describes those bars only).

    **Stated limit, carried from the ruling's own measurement** (note Part 4, step 4b): R1 did
    NOT pass its pre-registered honesty bar at short unseen spans. A short unseen count is
    reported as a count, never as evidence. Record-only (CL-721 "a"), never forward evidence
    (R-L02-2).
    """
    from adaptive_apex.research.family_fixes import split_seen
    fixed_on = getattr(last_fix, "fixed_on", None)
    basis = getattr(last_fix, "basis", None)
    if fixed_on is None:
        seen, unseen, first = None, None, None
    else:
        seen, unseen, first = split_seen(list(window_dates), fixed_on)
    common = dict(reserved_on=getattr(reservation, "reserved_on", None), first_look_on=first_look_on,
                  first_look_id=first_look_id, family_fixed_on=fixed_on, map_version=map_version,
                  seen_bars=seen, unseen_bars=unseen, first_unseen_on=first, fix_basis=basis)
    if reservation is None:
        return Admissibility(UNRESERVED, "no reservation on record: the window's boundary was never "
                             "fixed before the series was read (CL-59)", **common)
    if fixed_on is None:
        return Admissibility(FIX_UNKNOWN, "the family fix register carries no fix for this family, so "
                             "no window bar can be called unseen (CL-59 R1); never admissible", **common)
    if not unseen:
        return Admissibility(
            CONTAMINATED,
            f"every one of the window's {seen} bars is on or before the family's last fix "
            f"({fixed_on}, {basis}): the family was fixed with these bars visible to its designers. "
            "The reservation is the boundary, not evidence they were unseen (CL-59 R1)", **common)
    return Admissibility(
        ADMISSIBLE,
        f"ADMISSIBLE describes the {unseen} unseen bars from {first} only; the {seen} bars on or "
        f"before the family's last fix ({fixed_on}, {basis}) are SEEN. The reservation "
        f"({reservation.reserved_on}) is the boundary, not evidence (CL-59 R1)", **common)


_REGISTER_CACHE: dict = {}


def _default_register() -> Mapping:
    """The committed family fix register beside this code, read once per process."""
    if "r" not in _REGISTER_CACHE:
        from adaptive_apex.research import family_fixes as _ff
        _REGISTER_CACHE["r"] = _ff.load(Path(__file__).resolve().parents[2])
    return _REGISTER_CACHE["r"]


def unseen_figures(result: "ReplayResult", fixed_on: Optional[str]):
    """(Sharpe, net return) of the replay's equity over the UNSEEN span only: the points dated
    after the fix, each return taken from the point before it. (None, None) where the fix is
    unknown or fewer than two returns are unseen."""
    if not fixed_on or not result.equity_dates:
        return None, None
    eq, ds = list(result.equity_points), list(result.equity_dates)
    rets = [eq[i] / eq[i - 1] - 1 for i in range(1, len(eq)) if str(ds[i])[:10] > fixed_on]
    if not rets:
        return None, None
    net = 1.0
    for r in rets:
        net *= 1 + r
    return _sharpe(rets), net - 1.0


_PROOF_ORDER = ("MOVED", "FAILED", "UNSEEN", "PROVEN")
#: CHOSEN A PRIORI (F199 / CL-58): the proof reads at most this many bars past warmup, three years
#: of daily decisions. 20 decision-bar cuts need far fewer, and a leak is a property of the RULE, not
#: of the span. It bounds the first proof of a slow family's station (bollinger_squeeze measured
#: ~36 s per member at 2,500 bars, CL-851 step 1) to about a third, once per fingerprint per process.
PROOF_SPAN = 750


def lookahead_proof(family: str, params: Mapping, series: Sequence) -> dict:
    """F199 / CL-58: the prefix proof of the replayed rule, closes AND aux rows cut
    (`replay_proof`), once per (family, params, code fingerprint). A station is proven member by
    member, and the block takes the WORST state (MOVED, then FAILED, then UNSEEN, then PROVEN).
    Record-only: nothing reads it as a verdict."""
    import scripts.run_specifications as rs
    from adaptive_apex.research import replay_proof as rp
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station
    members = ([dict(m) for m in params[STATION_KEY].get("member_params") or []]
               if is_station(params) else [dict(params)])
    fn = rs.SINGLE.get(family)
    if fn is None or not members:
        return {"state": rp.FAILED, "reason": f"no rule or no members for {family}", "members": []}
    # the proof reads the series' last PROOF_SPAN bars past warmup (chosen a priori, module text)
    tail = series[-(rs.WARMUP + PROOF_SPAN):] if len(series) > rs.WARMUP + PROOF_SPAN else series
    proofs = [rp.proven_once(family, fn, tail, m, warmup=rs.WARMUP) for m in members]
    worst = min(proofs, key=lambda q: _PROOF_ORDER.index(q.state))
    return {"state": worst.state, "reason": worst.reason, "cuts": rp.CUTS,
            "fingerprint": worst.fingerprint, "members": [q.record() for q in proofs]}


def timing_report(sid: str, result: "ReplayResult", series: Sequence, dev_n: int) -> dict:
    """CL-28's uncalled permutation, given its caller (CL-58): the REPLAYED positions against the
    window's log returns, each bar earning the position decided the bar before. REPORTED at KC4's
    ruled level and never a gate: a permutation answers chance, not lookahead (Part 1 research).
    The seed is derived from the strategy and window, so a re-run reads the same (S8)."""
    import hashlib
    import scripts.run_specifications as rs
    try:
        start = rs.WARMUP + dev_n
        closes = [series[k][1] for k in range(start - 1, len(series))]
        rets = [math.log(closes[j] / closes[j - 1]) for j in range(1, len(closes))]
        held = [0] + list(result.positions[:-1])
        seed = int(hashlib.sha256(f"{sid}|{result.window_start}|{result.window_end}".encode())
                   .hexdigest()[:8], 16)
        rep = timing_skill(positions=held[:len(rets)], asset_returns=rets[:len(held)], seed=seed)
        rep["seed"] = seed
        return rep
    except Exception as exc:                                     # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"[:300]}


def derive_basis(params: Mapping, *, station_record: Optional[Mapping],
                 convention_candidate: Mapping) -> str:
    """F199 / CL-58 Part 2: where the replayed candidate came from, read from the selection
    that happened (research/R-F199-pit-replay-proofs.md Part 2, d1089f19).

      * a STATION: its merge read members' returns, so it is "dev-chosen" when its record says
        the merge read the development span, and "full-series" (refused by `replay_window`)
        when it says anything else;
      * a POINT: "pre-registered" only when it IS the convention-in-force candidate of the cell
        (`family_scope.cell_convention`, scope included). Anything else is UNDERIVABLE, refused:
        no basis can be asserted for a candidate nobody can trace.
    WHEN the convention was fixed against the window is CL-59's admissibility, never this."""
    from adaptive_apex.testing.averaged_position import STATION_KEY, is_station
    if station_record is None and is_station(params):
        station_record = dict(params[STATION_KEY])       # a station spec carries its own record
    if station_record is not None:
        mw = station_record.get("merge_window")
        if not mw:
            raise ReplayRefused("UNDERIVABLE: the station record names no merge window, so where its "
                                "bets were chosen cannot be read")
        return "dev-chosen" if mw == "development" else "full-series"
    if dict(params) == dict(convention_candidate):
        return "pre-registered"
    raise ReplayRefused(f"UNDERIVABLE: the point {dict(params)} is not the cell's convention candidate "
                        f"{dict(convention_candidate)}; no basis can be asserted for it")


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
    #: F199 / CL-59 R1: the date of each equity point, so the UNSEEN span's own figures can be read
    equity_dates: tuple = ()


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
    # CL-721: the creation judge judges the STATION (F12, addendum 814), so a
    # station is replayed on the averaged engine, the one T1 trades it on; a
    # point keeps `step_paper` exactly as before.
    from adaptive_apex.testing.averaged_position import is_station
    engine = step_paper_averaged if is_station(candidate) else step_paper
    r = engine(state, tele, strategy_id=f"REPLAY-{strategy_id}", family=family,
               instrument=instrument, params=dict(candidate), series=series,
               cost_side=cost_side, start_after=start_after)
    eq = [p["equity"] for p in r["equity_points"]]
    eq_dates = tuple(str(p.get("date")) for p in r["equity_points"])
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
        positions=tuple(win_pos), admissibility=admissibility, equity_dates=eq_dates)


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
    # CL-721: a standing loop reaches this reader now, so its lines pass the
    # estate's NUL-residue guard first (F98 / CL-672, `jsonl_rows.lines`).
    from adaptive_apex.governance import jsonl_rows as _jr
    for line in _jr.lines(p.read_text(encoding="utf-8").splitlines(), str(p)):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def record_replay(path, result: ReplayResult, *, replay_on: str, timing: Optional[Mapping] = None,
                  relook: bool = False, known: Optional[dict] = None) -> dict:
    """One look per window per strategy, append-only. A second look needs
    `relook=True` and is written as the counted look it is (addendum 380)."""
    key = (result.strategy_id, result.window_start, result.window_end)
    if known is not None:
        # CL-721: a caller holding the ledger's index (`ReplayLedgerIndex`) is
        # not made to re-read the whole ledger for every judged cell.
        prior = [None] * int(known.get(key, 0))
    else:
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
    # CL-721: written by a standing loop now, so through the estate's one
    # whole-row append under its lock (F98), never a bare open("a").
    from adaptive_apex.governance.locked_append import append_line
    append_line(path, json.dumps(row, sort_keys=True, default=str))
    if known is not None:
        known[key] = int(known.get(key, 0)) + 1
    return row


# --------------------------------------------------------------------------
# CL-721 (F01): the replay inside the creation judge, RECORD ONLY
# --------------------------------------------------------------------------
#
# RULED by Hussain: CL-721 "a" (ledger 98402954), record first and decide only
# once the owed simulations show it should; R-L02-1 (1f14895b), the replay runs
# INSIDE the judge in the same act as its holdout read, and the reservation at
# a cell's first visit; R-L02-2 (2e7ed7a7), a replay of the window a strategy
# was selected on NEVER counts as forward evidence for sizing, even ADMISSIBLE.
# Design: research/R-L02-replay-walkforward-wiring.md (A7); build note
# research/R-CL721-replay-record-wiring.md.

#: R-L02-2, written on every block so no reader can take the figure as sizing
#: evidence: the replayed window is the one the judge selected the strategy on.
NOT_FORWARD_EVIDENCE = (
    "R-L02-2 (RATIFIED by Hussain, 2026-11-16): a replay of the window the "
    "strategy was selected on never counts as forward evidence for sizing, "
    "even when ADMISSIBLE; sizing evidence stays the forward paper record")


class _AppendFold:
    """Folds an append-only JSON-lines store INCREMENTALLY: each read takes
    only the bytes appended since the last one (the trial pool is ~147 MB and
    a standing loop judges thousands of cells). Lines go through the estate's
    NUL-residue guard (`jsonl_rows.lines`, F98 / CL-672). A store that shrank
    (rewound or replaced) is folded again from its start."""

    def __init__(self):
        self.path, self.offset = None, 0
        self._reset()

    def _reset(self):
        raise NotImplementedError

    def _fold(self, row: Mapping) -> None:
        raise NotImplementedError

    def refresh(self, path) -> None:
        from adaptive_apex.governance import jsonl_rows as _jr
        p = os.fspath(path)
        if p != self.path:
            self.path, self.offset = p, 0
            self._reset()
        if not os.path.exists(p):
            return
        size = os.path.getsize(p)
        if size < self.offset:
            self.offset = 0
            self._reset()
        if size == self.offset:
            return
        with open(p, "rb") as fh:
            fh.seek(self.offset)
            chunk = fh.read(size - self.offset)
        end = chunk.rfind(b"\n")
        if end < 0:
            return                      # a row still being written: next read
        for raw in _jr.lines(chunk[:end + 1].splitlines()):
            raw = raw.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row, dict):
                self._fold(row)
        self.offset += end + 1


class FirstLookIndex(_AppendFold):
    """`first_look` over the pool, folded incrementally: (instrument, family)
    -> the earliest (date, trial_id) of a REGISTERED trial. Same rule as
    `first_look`, which stays the one definition for a list of rows."""

    def _reset(self):
        self.best = {}

    def _fold(self, r):
        if r.get("event") != "REGISTERED":
            return
        ibs = str(r.get("instrument_bar_size") or "")
        k = (ibs.split(" ")[0], r.get("family"))
        d = r.get("date") or ""
        cur = self.best.get(k)
        if cur is None or d < cur[0]:
            self.best[k] = (d, r.get("trial_id"))

    def first_look(self, path, *, instrument: str, family: str):
        self.refresh(path)
        return self.best.get((instrument, family), (None, None))


class ReplayLedgerIndex(_AppendFold):
    """(strategy_id, window_start, window_end) -> looks on record, so
    `record_replay`'s one-look rule is kept without re-reading the ledger.

    CL-977: it also keeps each window's FIRST recorded look (`first`), so a relook can
    carry the figures that look recorded instead of recomputing them."""

    def _reset(self):
        self.looks = {}
        self.first = {}

    def _fold(self, r):
        k = (r.get("strategy_id"), r.get("window_start"), r.get("window_end"))
        self.looks[k] = self.looks.get(k, 0) + 1
        self.first.setdefault(k, r)


# CL-977: the figures a relook carries, copied from the window's first recorded look
_RECORDED_FIGURES = ("window_start", "window_end", "window_bars", "paper_trades", "paper_sharpe",
                     "paper_net_return", "round_trips_completed", "regimes_spanned")


# CL-1070: what a relook's block says when the first look's ledger row holds no timing. Every row
# written before CL-1070's build has `"timing": null` (297 of 297 on 2026-12-11), and the p of 263 of
# them was never computed anywhere (the running release predated `timing_report`); the absence is
# said in words, never read as a missing key.
TIMING_UNRECORDED = "UNRECORDED"
TIMING_UNRECORDED_REASON = ("the first look's ledger row records no timing permutation: rows written "
                            "before CL-1070's build carry null; nothing is recomputed on a relook")


def _recorded_timing(first: Mapping) -> dict:
    t = first.get("timing")
    if isinstance(t, Mapping) and t:
        return dict(t)
    return {"state": TIMING_UNRECORDED, "reason": TIMING_UNRECORDED_REASON}


def _relook_block(block: dict, first: Mapping, prior: int) -> dict:
    """A relook's block: no computation, the FIRST look's recorded figures and its
    admissibility, marked as read from the ledger (CL-977), and its recorded timing
    permutation (CL-1070), or UNRECORDED with the reason where the row holds none."""
    adm = first.get("admissibility") or {}
    block.update({f: first.get(f) for f in _RECORDED_FIGURES})
    block["timing"] = _recorded_timing(first)
    block.update(admissibility=adm.get("state"), admissibility_reason=adm.get("reason"),
                 reserved_on=adm.get("reserved_on"), first_look_on=adm.get("first_look_on"),
                 state="already_replayed", looks_on_record=prior,
                 figures_from=f"replay ledger, look {first.get('look_number') or 1}",
                 reason="one look per window: this window is already on the replay ledger, and a "
                        "second look is a counted relook, never a re-run; the figures are the "
                        "first look's as recorded, and the holdout was not read again")
    return block


def judged_positions(family: str, params: Mapping, series: Sequence) -> list:
    """The judged object's position at every series bar from WARMUP: the
    station's p-bar on the averaged engine's own definition (`position_path`),
    or the point's 0/1 walk of `run_specifications.SINGLE` (L01)."""
    import scripts.run_specifications as rs
    from adaptive_apex.testing.averaged_position import is_station, position_path
    warm = rs.WARMUP
    if is_station(params):
        path = position_path(family, params, series)
        return [float(path.get(series[i][0], 0.0)) for i in range(warm, len(series))]
    fn, pos, out = rs.SINGLE[family], 0, []
    for i in range(warm, len(series)):
        pos = fn(_StepView(series, i), i, dict(params), pos)
        out.append(pos)
    return out


_AS_OF_FIGURES = ("paper_trades", "paper_sharpe", "paper_net_return", "round_trips_completed")


def first_print_leg(source: Optional[Mapping], *, sid: str, family: str, instrument: str,
                    params: Mapping, candidate_basis: str, series: Sequence, dev_n: int,
                    cost_side: float, labels: Mapping, admissibility: Admissibility,
                    today: "ReplayResult") -> dict:
    """The strict as-of leg (F199 / CL-972, R-CL972-1 (a′), RECORD-ONLY): the window's
    first-print classes and, where the window is wholly first-printed or kept, the paper
    figures on the rebuilt as-of series beside today's. Never raises."""
    from adaptive_apex.research import first_print as _fpr
    if not source or not source.get("path"):
        return {"decides": False, "state": _fpr.UNKNOWN, "lag_days": _fpr.LAG_DAYS,
                "reason": "no served cache file was handed to the replay (a direct caller, a "
                          "test, or a series the data layer did not serve)"}
    import scripts.run_specifications as rs
    warm = rs.WARMUP
    win = [str(series[warm + k][0]) for k in range(dev_n, len(series) - warm)]
    rd = _fpr.reading(source["path"], served_digest=source.get("digest"), window_dates=win,
                      consumed_dates=[str(b[0]) for b in series])
    rec = rd.record
    if rec.get("state") != _fpr.COMPLETE:
        return rec
    try:
        today_figs = {f: getattr(today, f) for f in _AS_OF_FIGURES}
        rec["today"] = today_figs
        if not rec.get("bars_differing"):
            rec.update(as_of=dict(today_figs), as_of_equals_today=True,
                       figures_differ=False, as_of_basis="every consumed bar is as first printed: "
                                                          "the as-of series IS today's")
            return rec
        aseries = _fpr.as_of_series(series, rd.ratios)
        import tempfile
        with tempfile.TemporaryDirectory(prefix="pit_replay_asof_") as td:
            res = replay_window(
                strategy_id=sid, family=family, instrument=instrument, candidate=dict(params),
                candidate_basis=candidate_basis, series=aseries, dev_n=dev_n,
                cost_side=cost_side, positions=judged_positions(family, params, aseries),
                regime_labels=labels, admissibility=admissibility, replay_store_dir=td)
        as_of = {f: getattr(res, f) for f in _AS_OF_FIGURES}
        rec.update(as_of=as_of, as_of_equals_today=False, figures_differ=as_of != today_figs,
                   as_of_basis="the paper engine on the rebuilt vintage, positions recomputed on it")
    except Exception as exc:                        # noqa: BLE001 - a record never stops a judgement
        rec.update(state="error", reason=f"as-of replay: {type(exc).__name__}: {exc}"[:400])
        rec.pop("as_of", None)
    return rec


def replay_judged(*, sid: str, family: str, instrument: str, bar_size: str,
                  series: Sequence, dev_end_i: int, params: Mapping,
                  cost_side: float, labels: Mapping,
                  pool_path, reservation_path, ledger_path, run_on: str,
                  candidate_basis: Optional[str] = None,
                  convention_candidate: Optional[Mapping] = None,
                  first_looks: Optional[FirstLookIndex] = None,
                  looks: Optional[ReplayLedgerIndex] = None,
                  station_record: Optional[Mapping] = None,
                  fix_register: Optional[Mapping] = None, conventions: Optional[Mapping] = None,
                  uses_map: bool = False, companion_provider=None,
                  first_print_source: Optional[Mapping] = None) -> dict:
    """The replay the creation judge runs in its own act (R-L02-1): the paper
    engine over exactly the holdout it just read, one look recorded in the
    replay ledger, and the block for the judged row. RECORDS ONLY: nothing in
    the block is read by a verdict, and `forward_evidence` is always False
    (R-L02-2). Never raises: a refusal or a failure is the block's state.

    `dev_end_i` is the judge's own: the series index one past the last
    development bar, so the holdout is `series[dev_end_i:]`.

    `station_record` is the judge's station (`sb.station.record()`): when given,
    the replayed params are the ones the forward stage would trade, derived by
    the intake's own `averaged_position.derived_params` (scope and convention
    version included), and `params` is ignored.

    F199 / CL-59 R1 (RULED, addendum 1316): the label is `admissibility_r1`, with the family's last
    fix read from `fix_register` (default: the committed `config/family_fixes.json` beside this
    code) and `conventions` (`family_convention.read_versions`). The UNSEEN span's own paper
    figures are recorded beside the whole window's.

    F199 / CL-972 (R-CL972-1, RULED "yes to each", ledger addendum 1445): `first_print_source`
    is the served cache file, `{"path": ..., "digest": ...}` (the judged row's `data.source`
    digest). The block's `first_print` section classifies every window bar against that file's
    vintage ledger (`research.first_print`) and, only where the whole window is first-printed
    or kept, replays the rebuilt as-of series and records its figures beside today's. Otherwise
    it is UNKNOWN with the counts and never a figure. Record-only, like the rest of the block."""
    import scripts.run_specifications as rs
    from adaptive_apex.research.holdout_reservation import lookup
    from adaptive_apex.testing.averaged_position import derived_params, is_station
    block = {"decides": False, "forward_evidence": False,
             "forward_evidence_reason": NOT_FORWARD_EVIDENCE,
             "engine": "averaged" if (station_record is not None or is_station(params)) else "point",
             "declared_basis": candidate_basis}
    try:
        # F199 Part 2: the basis is DERIVED from the selection that happened; a caller's
        # literal is kept as `declared_basis` for the audit and decides nothing
        if convention_candidate is None:
            from adaptive_apex.research import family_scope as _fs
            # F17 / CL-1624: the version in force on the replayed row's day
            convention_candidate = _fs.cell_convention(rs, family, instrument, bar_size,
                                                       conventions, on=run_on).candidate
        candidate_basis = derive_basis(params, station_record=station_record,
                                       convention_candidate=convention_candidate)
        block["candidate_basis"] = candidate_basis
        if station_record is not None:
            params = derived_params({"family": family, "instrument": instrument,
                                     "interval": bar_size, "judged_object": dict(station_record)},
                                    on=run_on)
        if candidate_basis not in CANDIDATE_BASES:
            raise ReplayRefused(f"candidate_basis {candidate_basis!r} is not one of {CANDIDATE_BASES}")
        dev_n = int(dev_end_i) - rs.WARMUP
        # CL-977: the look check comes BEFORE the look. The window is fixed by dev_n and the
        # series alone (replay_window's own window_start / window_end), so a window already on
        # the replay ledger is answered from the ledger and the holdout is not read again.
        idx = looks
        if idx is not None:
            idx.refresh(ledger_path)
        known = idx.looks if idx is not None else None
        if 0 < dev_n < len(series) - rs.WARMUP:
            key = (sid, str(series[rs.WARMUP + dev_n][0]), str(series[-1][0]))
            if idx is not None:
                prior, first = known.get(key, 0), idx.first.get(key)
            else:
                same = [r for r in _rows(ledger_path)
                        if (r.get("strategy_id"), str(r.get("window_start")),
                            str(r.get("window_end"))) == key]
                prior, first = len(same), (same[0] if same else None)
            if prior and first is not None:
                return _relook_block(block, first, prior)
        res = lookup(os.fspath(reservation_path), instrument, bar_size)
        fl = first_looks or FirstLookIndex()
        look_on, look_id = fl.first_look(pool_path, instrument=instrument, family=family)
        adm = admissibility(res, first_look_on=look_on, first_look_id=look_id)   # replaced below (R1)
        import tempfile
        with tempfile.TemporaryDirectory(prefix="pit_replay_") as td:
            result = replay_window(
                strategy_id=sid, family=family, instrument=instrument, candidate=dict(params),
                candidate_basis=candidate_basis, series=series, dev_n=dev_n,
                cost_side=cost_side, positions=judged_positions(family, params, series),
                regime_labels=labels, admissibility=adm, replay_store_dir=td)
        from dataclasses import replace as _replace
        from adaptive_apex.research import family_fixes as _ff
        reg = fix_register if fix_register is not None else _default_register()
        lf = _ff.last_fix(family, register=reg, conventions=conventions, uses_map=uses_map)
        win_dates = [series[rs.WARMUP + k][0] for k in range(dev_n, len(series) - rs.WARMUP)]
        adm = admissibility_r1(res, last_fix=lf, window_dates=win_dates, first_look_on=look_on,
                               first_look_id=look_id,
                               map_version=(reg.get("map_version") or {}).get("value") if uses_map else None)
        result = _replace(result, admissibility=adm)
        u_sh, u_ret = unseen_figures(result, adm.family_fixed_on)
        block.update(seen_bars=adm.seen_bars, unseen_bars=adm.unseen_bars,
                     first_unseen_on=adm.first_unseen_on, family_fixed_on=adm.family_fixed_on,
                     fix_basis=adm.fix_basis, unseen_paper_sharpe=u_sh, unseen_paper_net_return=u_ret)
        block["lookahead_proof"] = lookahead_proof(family, params, series)
        # F199 / CL-58 survivorship (b), part (a): where the instrument came from, and the family's
        # measured bound (None with its reason where unmeasured, never 0)
        from adaptive_apex.research import survivorship_label as _sl
        block["selection_label"] = _sl.label(family, instrument, result.window_start)
        # part (b): the point-in-time companion, one look per (family, params, window); its
        # provider is the live tree's breadth cache unless one is given (tests)
        from adaptive_apex.research import pit_companion as _pc
        block["companion"] = _pc.companion(
            family, instrument, dict(params), result.window_start, result.window_end,
            ledger=_pc.ledger_beside(ledger_path), provider=companion_provider, on=run_on,
            bar_size=bar_size)                      # F313 / CL-1366: an intraday cell, named
        block["timing"] = timing_report(sid, result, series, dev_n)
        block["first_print"] = first_print_leg(
            first_print_source, sid=sid, family=family, instrument=instrument,
            params=params, candidate_basis=candidate_basis, series=series, dev_n=dev_n,
            cost_side=cost_side, labels=labels, admissibility=adm, today=result)
        key = (result.strategy_id, result.window_start, result.window_end)
        prior = (known.get(key, 0) if known is not None else
                 sum(1 for r in _rows(ledger_path)
                     if (r.get("strategy_id"), r.get("window_start"), r.get("window_end")) == key))
        block.update(
            window_start=result.window_start, window_end=result.window_end,
            window_bars=result.window_bars, paper_trades=result.paper_trades,
            paper_sharpe=result.paper_sharpe, paper_net_return=result.paper_net_return,
            round_trips_completed=result.round_trips_completed,
            regimes_spanned=result.regimes_spanned, admissibility=adm.state,
            admissibility_reason=adm.reason, reserved_on=adm.reserved_on,
            first_look_on=adm.first_look_on)
        if prior:
            # CL-977: reached only if the early key missed the ledger's (a caller's series
            # dates not in the ledger's text form). Still never the recomputed figures.
            first = (idx.first.get(key) if idx is not None else
                     next((r for r in _rows(ledger_path)
                           if (r.get("strategy_id"), r.get("window_start"),
                               r.get("window_end")) == key), None))
            if first is not None:
                return _relook_block(block, first, prior)
            for f in _RECORDED_FIGURES[2:]:
                block[f] = None
            block["timing"] = _recorded_timing({})     # CL-1070: the recomputed p is not the look's
            block.update(state="already_replayed", looks_on_record=prior,
                         reason="one look per window: this window is already on the replay "
                                "ledger, and a second look is a counted relook, never a re-run")
            return block
        # CL-988: a COPY, so the index counts this look once, when its next refresh folds the
        # appended line; the index's own dict raised here AND by the fold counted it twice
        # CL-1070: the look's ledger row carries the SAME timing report as this block (part 4 of the
        # module docstring); before it, every row read null and the p lived on the judged row only
        row = record_replay(ledger_path, result, replay_on=run_on, timing=block["timing"],
                            known=dict(known) if known is not None else None)
        block.update(state="replayed", look_number=row["look_number"])
        return block
    except ReplayRefused as exc:
        block.update(state="refused", reason=str(exc)[:400])
        return block
    except Exception as exc:                        # noqa: BLE001 - a record never stops a judgement
        block.update(state="error", reason=f"{type(exc).__name__}: {exc}"[:400])
        return block
