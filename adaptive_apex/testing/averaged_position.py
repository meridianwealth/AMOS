"""The averaged position, carried forward — what the forward stage trades for a
creation pass judged on the STATION (F102, fault CL-348).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Since F12 (CL-51 / CL-326, RULED by
Hussain in ledger addendum 814) the creation judge judges the family's averaged
rule: every pre-registered grid member, one averaged position p̄ in [0, 1].
The forward stage knew one grid point and two states, so a station pass was
HELD at intake (`forward_holds.AVERAGED_HOLD`) — admitting it would have
forward-tested another object. This module is the one owner of three things the
forward stage needs to carry the object itself:

1. **The spec** (`station_spec`): the judged row's `judged_object` block names
   its members by key; the members' PARAMETERS are re-derived from the family's
   pre-registered grid and refused by name (`StationUnreproducible`) where the
   grid no longer reproduces exactly the set creation judged. A spec is a
   plain dict under one key, `STATION_KEY`, so it freezes and compares like any
   other T0 params block.
2. **The path** (`position_path`): date -> position. A point strategy's is its
   rule's 0/1 signal as `t0_parity._rule_signals` gives it, as a float; a
   station's is p̄ computed by `station_doors.member_positions` and
   `spec_ensemble.ensemble` — the SHIPPED station arithmetic, so the forward
   object is the judged object bar for bar (not a second implementation).
3. **The execution step** (`rebalance`): how a fractional target is traded.

THE EXECUTION SCHEME (D1, `research/R-F102-forward-averaged-trading.md`)
=======================================================================
Units are HELD between changes of p̄; at a change the book trades to p̄ times
equity, at the close, paying the full side cost on the traded value — buy value
v costs v·(1 + c) of cash, sell value v yields v·(1 − c). Solving for the trade
that lands exactly on the target after its own cost:

    buy   v = (p·E − H) / (1 + p·c)        sell   v = (H − p·E) / (1 − p·c)

where E is equity and H the holding's value, both marked at the close. At
p ∈ {0, 1} from a flat or full book this is the 0/1 engine's own arithmetic
(entry E/(1 + c), exit E·(1 − c)), so a 0/1 path trades as it always did (the
gate's I1). Between changes nothing is traded and nothing is charged: drift
moves the weight and is folded into the next order that goes out anyway. A
scheme that re-weights the drift every bar WITHOUT paying for it is the
backtest's idealisation (`kill_criteria.build_exposure_curve`, correct for
judging) and is an optimistic fill here, which T-R1 makes unrepresentable.

**The order's size** is recorded as `qty` = |p − w|, w = H/E before the trade:
the fraction of the strategy's deployed unit the order moves. A full entry or
exit is exactly 1.0, as the 0/1 engine has always written.

DETERMINISM. Pure: no clock, no randomness, no I/O.
"""

from __future__ import annotations

from typing import Dict, Mapping, Optional, Sequence, Tuple

#: The one key a station spec lives under inside a T0 params block. No family
#: in `run_specifications.GRIDS` has a parameter by this name (pinned by test),
#: so a point spec can never be mistaken for one.
STATION_KEY = "station"

#: The judged row's kind for a station (`spec_ensemble.Station.record`).
STATION_KIND = "station"


class StationUnreproducible(Exception):
    """The judged object names a member set the family grid cannot reproduce."""


class ExecutionMisuse(Exception):
    """The execution step was offered an impossible book."""


def is_station(params: Optional[Mapping]) -> bool:
    return isinstance(params, Mapping) and STATION_KEY in params


def is_station_object(judged_object: Optional[Mapping]) -> bool:
    return (isinstance(judged_object, Mapping)
            and judged_object.get("kind") == STATION_KIND)


#: CL-663 (R-CL486-1 as RULED, note under ledger addendum 1146): the key a
#: point strategy's JUDGED params are stored under on its tester registry row,
#: written once at admission (`intake.verify` / `admit`) from the judged row's
#: own `judged_object.params`, after the forward's derivation was shown to
#: agree with them. A station keeps its `judged_object` record (F102).
JUDGED_PARAMS_KEY = "judged_params"
#: The date the judge ran (the pass row's `run_on`), stored beside the params:
#: the derivation reads the convention version IN FORCE then.
JUDGED_ON_KEY = "judged_on"

#: Where an admitted strategy's params come from — named on every reading so a
#: fallback is never silent.
BASIS_STATION = "station: the judged object's members, re-derived and checked"
BASIS_STORED = "stored: the judged params recorded at admission"
BASIS_DERIVED = ("derived (named fallback): re-derived from family, instrument "
                 "and interval — a row admitted before the store")
BASIS_NONE = "none: buy-and-hold"


def _convention_versions() -> dict:
    """The ruled convention versions (`config/family_conventions.yaml`), read
    from the tree the rules module lives in, as the creation loop reads them.
    A record that cannot be read reads as the book, version 1 — the creation
    loop's own reading (`loop_background._conventions`)."""
    try:
        import scripts.run_specifications as rs
        from adaptive_apex.research import family_convention as fc
        return fc.read_versions(rs.REPO)
    except Exception:                                   # noqa: BLE001
        return {}


def convention_as_of(family: str, on: Optional[str] = None,
                     versions: Optional[Mapping] = None):
    """The family's convention in force on `on` (None: the newest). CL-663:
    the forward re-derives from the ruled VERSION, never `GRIDS` directly; a
    version whose `effective` date is after `on` was not what the judge ran.
    Version 1 is the book read from its pristine copy, so a cell's scope left
    on `rs.GRIDS` in this process cannot leak into another strategy's
    derivation."""
    import scripts.run_specifications as rs
    from adaptive_apex.research import family_convention as fc
    from adaptive_apex.research import family_scope as _fs
    vs = _convention_versions() if versions is None else versions
    entries = list((vs or {}).get(family) or [])
    if on:
        entries = [e for e in entries if str(e.get("effective") or "") <= str(on)[:10]]
    book = {family: (_fs._PRISTINE[family] if family in _fs._PRISTINE
                     else rs.GRIDS[family])} if family in rs.GRIDS else {}
    return fc.convention(family, book, {family: entries} if entries else {})


def station_spec(family: str, judged_object: Mapping,
                 over: Optional[Mapping] = None,
                 base_grid: Optional[Sequence[Mapping]] = None) -> dict:
    """The frozen params block for a station pass: `{STATION_KEY: {...}}`.

    Re-derives every member's parameters from the family's pre-registered grid
    and refuses — never repairs — a record whose member keys, bets or
    weighting the grid and the ensemble's own rules cannot reproduce."""
    if not is_station_object(judged_object):
        raise StationUnreproducible(
            f"{family}: the judged object is not a station "
            f"(kind={dict(judged_object or {}).get('kind')!r})")
    import scripts.run_specifications as rs
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research.station_doors import member_key
    if family not in rs.GRIDS:
        raise StationUnreproducible(f"{family}: no pre-registered grid")
    # CL-486 (F125): a SCOPED family's station was built over the grid the
    # cell's scope set (`apply_grid`), so its members are re-derived from that
    # grid (`family_scope.scoped_grid` with the cell's `over`); unscoped, a
    # `volume_spike` member keyed ticker=ADBE.US could never match.
    # CL-663: `base_grid` is the ruled convention version's grid
    # (`convention_as_of`); None keeps the pre-fold reading exactly.
    if base_grid is not None:
        grid = [{**dict(g), **dict(over or {})} for g in base_grid]
    elif over is not None:
        from adaptive_apex.research import family_scope as _fs
        grid = _fs.scoped_grid(rs, family, over)
    else:
        grid = rs.GRIDS[family][0]
    by_key = {member_key(p): dict(p) for p in grid}
    members = [str(m) for m in judged_object.get("members") or []]
    if sorted(members) != sorted(by_key):
        raise StationUnreproducible(
            f"{family}: the station creation judged has members {sorted(members)} "
            f"and the grid now reproduces {sorted(by_key)} — the object would "
            "not be the one that passed")
    omitted = judged_object.get("omitted") or []
    # F147 / CL-584 (R-CL584-2, self-resolved, provisional): the one-point
    # statement is a fact about the GRID, which the forward stage re-derives
    # above and so repeats exactly; it is not a fact about the judged series.
    # It is read only when the grid as re-derived has one point and the entry
    # is the station module's own constant, verbatim; anything else is refused.
    from adaptive_apex.research.station_doors import ONE_POINT_OMISSION
    if (len(by_key) == 1
            and [list(o) for o in omitted]
            == [list(kv) for kv in ONE_POINT_OMISSION.items()]):
        omitted = []
    if omitted:
        raise StationUnreproducible(
            f"{family}: the judged station omitted {omitted}; an omission is a "
            "fact about the judged series, which the forward series cannot "
            "be assumed to repeat")
    weighting = str(judged_object.get("weighting") or "")
    if weighting not in se.WEIGHTINGS:
        raise StationUnreproducible(f"{family}: weighting {weighting!r}")
    bets = [sorted(str(k) for k in b) for b in judged_object.get("bets") or []]
    if sorted(k for b in bets for k in b) != sorted(members):
        raise StationUnreproducible(
            f"{family}: the recorded bets are not a partition of the members")
    keys = sorted(members)
    return {STATION_KEY: {
        "members": keys,
        "member_params": [by_key[k] for k in keys],
        "bets": sorted(bets),
        "weighting": weighting,
    }}


def params_basis(strategy: Mapping) -> str:
    """Which of the four sources `forward_params` reads for this row."""
    family = str(strategy.get("family") or "")
    if is_station_object(strategy.get("judged_object")):
        return BASIS_STATION
    if family == "buy_and_hold":
        return BASIS_NONE
    if isinstance(strategy.get(JUDGED_PARAMS_KEY), Mapping):
        return BASIS_STORED
    return BASIS_DERIVED


def forward_params(strategy: Mapping, *,
                   versions: Optional[Mapping] = None) -> dict:
    """The params block an ADMITTED strategy is run with — the one answer both
    daily runners (`scripts/t0_parity_run.py`, `scripts/t1_paper_run.py`) and
    the metrics replay read.

    A station pass (its registry row carries the judged object) runs its
    station spec. CL-663 (R-CL486-1 as RULED): a point strategy admitted since
    the store runs the JUDGED params recorded on its row at admission, read
    back verbatim; a row admitted before the store runs the re-derivation
    (`derived_params`) as a NAMED fallback (`params_basis`). Buy-and-hold runs
    nothing."""
    if (not is_station_object(strategy.get("judged_object"))
            and str(strategy.get("family") or "") != "buy_and_hold"
            and isinstance(strategy.get(JUDGED_PARAMS_KEY), Mapping)):
        return dict(strategy[JUDGED_PARAMS_KEY])
    return derived_params(strategy, versions=versions,
                          on=admitted_on(strategy))


#: F67 / CL-1131: the dates an admitted row carries, in the order read. The
#: judge's own date where it was stored, else the admission check's
#: (`verified_on`, every tester registry row), else the pass row's `run_on`.
ADMITTED_DATE_KEYS = (JUDGED_ON_KEY, "verified_on", "run_on")


def admitted_on(strategy: Mapping) -> Optional[str]:
    """The date whose convention VERSION an admitted row's re-derivation
    reads (F67 / CL-1131, R-CL1131-1 PROVISIONAL; research note
    `research/R-CL1131-library-rule-fidelity.md` section 3b).

    THE GAP. `derived_params` reads the version in force on `on`, CL-663's
    own rule (*"a version whose effective date is after `on` was not what the
    judge ran"*), but this, its forward caller, passed no `on`: a row admitted
    before the store would have re-derived from the NEWEST version, so the
    first ruled convention version would have moved every such live leg on
    its next bar, with no marker (measured 2026-12-21: all five live legs of
    stoch_rsi, breakout and macd are such rows).

    A dict with no `strategy_id` is an intake question about what would be
    traded now: None, the newest version, as before. An admitted row reads its
    first date in `ADMITTED_DATE_KEYS`. An admitted row with none also reads
    None, the newest version, exactly as before this pin: CL-663's own plant
    (`tests/test_cl663_params_provenance.py`) pins that an undated row reads
    the ruled version, and every real row carries a date (measured
    2026-12-21: all five registry legs `verified_on`, every pass row
    `run_on`). The gate's pre-registered refusal (I5) is NOT built, because it
    would re-open that settled behaviour (research note section 3b)."""
    if not strategy.get("strategy_id"):
        return None
    for key in ADMITTED_DATE_KEYS:
        if strategy.get(key):
            return str(strategy[key])[:10]
    return None


def _same(a, b) -> bool:
    import json
    return (json.dumps(a, sort_keys=True, default=str)
            == json.dumps(b, sort_keys=True, default=str))


def params_hold(strategy: Mapping, *, frozen: Optional[Mapping] = None,
                versions: Optional[Mapping] = None) -> Optional[str]:
    """CL-663 (R-CL486-1 as RULED): why T1 must HOLD this strategy's leg, or
    None. Never raises — an unreadable derivation is a hold naming why.

    1. THE T0 PIN. `frozen` is the leg's `t0_frozen` row (None before T0's
       first sight). Params or spec hash that differ from the pin are the
       drift T0 refuses as a `ParityDefect`; before this fold T1 kept stepping
       on them (research/R-PAPER-PARAMS-PROVENANCE.md, F9).
    2. THE DERIVATION MOVED. A row with stored judged params runs them, so a
       later scope or convention edit cannot reach its runtime params — and
       would otherwise be invisible. Where today's derivation (as of the judged
       date) no longer equals the stored params, the leg is held and named:
       the recorded object and the estate's reading of what that family runs
       on that cell now disagree, and which is right is a question, not a
       default."""
    try:
        params = forward_params(strategy, versions=versions)
    except Exception as exc:                            # noqa: BLE001
        return f"params unreadable: {type(exc).__name__}: {exc}"[:300]
    if frozen is not None:
        if not _same(dict(frozen.get("params") or {}), params):
            return (f"params drifted from the T0 pin (frozen "
                    f"{frozen.get('params')}, runtime {params})")[:300]
        sh = strategy.get("spec_hash")
        if sh is not None and frozen.get("spec_hash") not in (None, sh):
            return (f"spec hash drifted from the T0 pin (frozen "
                    f"{frozen.get('spec_hash')}, registry {sh})")[:300]
    if params_basis(strategy) == BASIS_STORED:
        try:
            now = derived_params(strategy, versions=versions,
                                 on=strategy.get(JUDGED_ON_KEY))
        except Exception as exc:                        # noqa: BLE001
            return (f"the derivation of the stored params is unreadable: "
                    f"{type(exc).__name__}: {exc}")[:300]
        if not _same(now, params):
            return (f"the derivation moved since admission: stored judged "
                    f"params {params}, derived now {now}")[:300]
    return None


def derived_params(strategy: Mapping, *, versions: Optional[Mapping] = None,
                   on: Optional[str] = None) -> dict:
    """The params re-derived from (family, instrument, interval): the family's
    ruled convention VERSION in force on `on` (`convention_as_of`; CL-663 —
    never `GRIDS` directly), with the cell's scope merged (CL-486,
    `family_scope.cell_params`). A station's members are re-derived from that
    version's grid and checked against its record. This is what intake
    COMPARES the judged params with at admission, and the named fallback for
    a row admitted before the store."""
    family = str(strategy.get("family") or "")
    obj = strategy.get("judged_object")
    # CL-486 (F125, 2026-11-11): a SCOPED family runs the point the judge ran —
    # the cell's injected params (`family_scope.cell_params`, the gate's own
    # function) merged into the candidate, or into every station member.
    # Before this the forward ran `volume_spike` on SPY's volume and
    # `low_vol_rank` on no ticker, and refused every scoped station. A family
    # the scope does not parameterise gets None and runs what it always ran.
    from adaptive_apex.research import family_scope as _fs
    over = (None if family == "buy_and_hold" else
            _fs.cell_params(family, str(strategy.get("instrument") or ""),
                            str(strategy.get("interval") or "1d")))
    if family == "buy_and_hold" and not is_station_object(obj):
        return {}
    conv = convention_as_of(family, on, versions)
    if is_station_object(obj):
        return station_spec(family, obj, over=over,
                            base_grid=(conv.grid if conv.version > 1 else None))
    if conv.version == 1:
        # the book, read exactly as before the fold (the same object for an
        # unscoped family, the pristine copy plus the scope for a scoped one)
        import scripts.run_specifications as rs
        return (_fs.scoped_candidate(rs, family, over) if over is not None
                else rs.GRIDS[family][1])
    return {**dict(conv.candidate), **dict(over or {})}


def station_positions(family: str, spec: Mapping,
                      series: Sequence) -> Dict[str, float]:
    """date -> p̄, by the shipped station arithmetic, from `WARMUP` on."""
    import scripts.run_specifications as rs
    from adaptive_apex.research import spec_ensemble as se
    from adaptive_apex.research import station_doors as sd
    st = spec[STATION_KEY]
    fn = rs.SINGLE[family]
    series = list(series)
    if len(series) <= rs.WARMUP:
        return {}
    # CL-486 (F125): each member reads the aux series the judge registered for
    # it, named by its own params (an lvrank member per window), registered
    # before the walk exactly as `t0_parity._rule_signals` does for a point
    from adaptive_apex.testing.t0_parity import with_inputs
    pos = with_inputs(family, st["member_params"], lambda: {
        k: sd.member_positions(series, fn, p, rs.WARMUP)
        for k, p in zip(st["members"], st["member_params"])})
    dates = [series[i][0] for i in range(rs.WARMUP, len(series))]
    station = se.ensemble(pos, dates=dates,
                          logret=sd.bar_logrets(series, rs.WARMUP), cost=0.0,
                          bets=st["bets"], weighting=st["weighting"],
                          omitted=({} if len(pos) > 1
                                   else sd.ONE_POINT_OMISSION))
    return dict(zip(dates, station.positions))


def position_path(family: str, params: Mapping,
                  series: Sequence) -> Dict[str, float]:
    """date -> the position the rule DECIDES at that bar's close, as a float
    in [0, 1]: p̄ for a station, the 0/1 signal for a point."""
    if is_station(params):
        return station_positions(family, params, series)
    from adaptive_apex.testing.t0_parity import _rule_signals
    return {d: float(s) for d, s in _rule_signals(family, params, series).items()}


def rebalance(equity: float, holding: float, target: float,
              cost_side: float, *, unpriced: bool = False
              ) -> Tuple[float, float, Optional[str], float, float]:
    """One order at the close: (equity', holding', side, value, qty).

    `equity` and `holding` are marked at this close; `target` is the weight to
    land on. side is "buy", "sell" or None (no order); value is the traded
    market value; qty is |target − holding/equity|.

    `unpriced` (F95 / CL-801, R-CL801-1 option T-prime, ledger addendum 1538):
    the one case a zero charge is accepted, an order on a bar whose instrument
    has no cost schedule known on that date. The paper twin then records the
    fill UNPRICED, never as a zero cost, and `testing/paper_rate` restates it
    at the judge day. Any other zero or negative charge is refused as before."""
    if unpriced and cost_side == 0.0:
        pass
    elif cost_side <= 0:
        raise ExecutionMisuse("cost_side must be positive (T-R1)")
    if not 0.0 <= target <= 1.0:
        raise ExecutionMisuse(f"target {target} outside [0, 1]: the families "
                              "are long/flat")
    if equity <= 0:
        raise ExecutionMisuse(f"equity {equity}: a book with nothing in it")
    if holding < 0 or holding > equity * (1 + 1e-12):
        raise ExecutionMisuse(f"holding {holding} against equity {equity}: "
                              "no borrowing and no short")
    w = holding / equity
    # Rounded to 12 places: a full entry or exit is EXACTLY 1.0, as the 0/1
    # engine writes it, and the restatement leaves a q = 1 order unchanged.
    qty = round(abs(target - w), 12)
    gap = target * equity - holding
    if gap > 0:
        v = gap / (1.0 + target * cost_side)
        eq = equity - cost_side * v
        # fully in is fully in: no residual cash of one ulp either way
        return eq, (eq if target == 1.0 else holding + v), "buy", v, qty
    if gap < 0:
        v = -gap / (1.0 - target * cost_side)
        v = min(v, holding)            # a sell of everything is the holding
        if target == 0.0:
            v = holding
        return equity - cost_side * v, holding - v, "sell", v, qty
    return equity, holding, None, 0.0, 0.0


def replay_equity(targets: Mapping[str, float], series: Sequence,
                  cost_side: float, *, delay: int = 0) -> Tuple[Dict[str, float], float]:
    """{date: net daily return}, final equity — a fractional path traded by
    the forward scheme over a whole series, for the REPLAYS of admitted
    strategies (`research/held_book.py`, `research/forward_edge_check.py`,
    `scripts/measure_strategy_metrics.py`).

    `delay=0` is the replays' own convention (a decision at d's close is
    executed at d's close); `delay=1` is T1's. Decisions are acted on only
    where the target CHANGES, as T1 acts on them."""
    equity, holding, last_target = 1.0, 0.0, 0.0
    pend: list = []
    rets: Dict[str, float] = {}
    prev_px = None
    prev_eq = None
    for d, px in series:
        if prev_px is not None and holding > 0:
            cash = equity - holding
            holding *= px / prev_px
            equity = cash + holding
        ready = [t for when, t in pend if when <= 0]
        pend = [(when - 1, t) for when, t in pend if when > 0]
        if ready:
            equity, holding, *_ = rebalance(equity, holding, ready[-1], cost_side)
        tgt = targets.get(d)
        if tgt is not None and tgt != last_target:
            last_target = tgt
            if delay == 0:
                equity, holding, *_ = rebalance(equity, holding, tgt, cost_side)
            else:
                pend.append((delay - 1, tgt))
        if prev_eq is not None:
            rets[d] = equity / prev_eq - 1.0
        prev_eq = equity
        prev_px = px
    return rets, equity
