"""The daily T1 pass: step every admitted strategy's pessimistic paper
life, write telemetry, update the forward-only running score through
the ledger's ruled gate. ~~and grey-write the scorecard~~ — retired
2026-10-19 (F97 / CL-334, ledger addendum 810): the records are the
whole output.

Run after `t0_parity_run.py` each data day. Idempotent.

Usage:
    python scripts/t1_paper_run.py --fetched-on 2026-08-30
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                       # noqa: E402
from adaptive_apex.data_vendors.market_data import get_daily  # noqa: E402
from adaptive_apex.testing.asset_access import (              # noqa: E402
    SIDE_COST_BY_CLASS, Blocked, asset_class_of, leg_key, legs_of,
    resolve_access)
from adaptive_apex.testing.t0_parity import series_spec, scoring_spec  # noqa: E402
from adaptive_apex.testing.t1_paper import (                  # noqa: E402
    running_score_field, running_score_record, step_paper,
    step_paper_averaged)
from adaptive_apex.testing.paper_rate import registry_side_rate  # noqa: E402
from adaptive_apex.testing.averaged_position import (         # noqa: E402
    StationUnreproducible, forward_params, is_station, params_hold)
from adaptive_apex.testing.telemetry_store import (            # noqa: E402
    write_exposure, write_period)
from adaptive_apex.testing.forward_exposure import (           # noqa: E402
    BLOCKED, classify_leg_step, period_exposure)
from adaptive_apex.research.forward_feedback import (         # noqa: E402
    RunningScoreLedger)
from adaptive_apex.testing.composition_wire import composition_for  # noqa: E402
from adaptive_apex.testing.exchange_rate_wire import (        # noqa: E402
    ledger_update, load_t2_status, rate_for)
from adaptive_apex.testing.g3_resolution import paper_daily_returns  # noqa: E402
from adaptive_apex.prospecting.phase_calendar import previous_tick_on  # noqa: E402
from adaptive_apex.testing.forward_series import (            # noqa: E402
    consumable, record_consumed as _fsx_record_consumed)

REG = REPO / "data" / "tester" / "registry.jsonl"
#: F03 / CL-847: the root the screening hold reads (register and universe), as
#: `scripts/t2_live_run.SCREENING_ROOT` (a plant points it at its own world;
#: live, the repository). Before it the hold read `REPO`, so a test that moved
#: `REPO` to a bare world raised on the missing hand universe file.
SCREENING_ROOT = REPO
STATE = REPO / "data" / "tester" / "t1_state.jsonl"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
#: ~~BOOK = REPO / "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"~~ — the workbook is retired
#: from the tester (F97 / CL-334, ledger addendum 810); T1 writes only its JSON records.
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"
T2_STATUS = REPO / "data" / "tester" / "t2_status.json"
LOOP_PROGRESS = REPO / "data" / "tester" / "loop_progress.jsonl"
#: `G13`: fx added. The three fx crosses are registered at ibkr
#: (`cost_registry.fx_cross_ibkr_interim`), and with the two-way ternary
#: gone they now resolve as fx rather than silently as equity.
VENUE_BY_CLASS = {"crypto": "kraken", "equity": "ibkr", "fx": "ibkr"}


_CONSUMED_INDEX = None
#: The execution-delay record the creation judge reads (`runtime/execution_delay.py`).
#: F235 / CL-869: a seam naming the LIVE FOLDER only. `sub_day_delay` reads
#: `execution_delay.reading(DELAY_RECORD.parent)`, derived from the order
#: journal there at each read; the stored file is a hand-run receipt.
DELAY_RECORD = REPO / "data" / "live" / "execution_delay.json"
_DELAY_REC = {}
#: The day the reading is taken as of, set once by `main` from --fetched-on.
READING_DAY = None


def sub_day_delay(symbol, interval, series):
    """F16 / CL-523: the `t1_paper.FillDelay` a SUB-DAY leg is stepped with,
    or None for a daily leg (the engine as before). The seconds are the
    judge's own (`fill_convention.decision_delay_s`: the venue's measured
    delay, else R-CL517-2's declared bound); each bar's close instant is the
    vendor's convention (`intraday_session.close_instant`). With no delay the
    FillDelay carries None and the step keeps the next close, marked
    UNBOUNDED against live on its state row. Raises only on a stamp the
    clock cannot read; the caller blocks the leg by name."""
    if interval == "1d":
        return None
    from adaptive_apex.research import fill_convention as fc
    from adaptive_apex.research import intraday_session as isn
    from adaptive_apex.testing.t1_paper import FillDelay
    from adaptive_apex.runtime import execution_delay as _ed
    rec = _ed.reading(DELAY_RECORD.parent, as_of=READING_DAY)   # memoised on the journal
    secs, basis, bounded = fc.decision_delay_s(symbol, interval, rec)
    clock = isn.SessionClock(symbol)
    close_at = {d: isn.close_instant(symbol, interval, d, clock) for d, _ in series}
    priced = fc.pricing_delay_s(interval, secs)                   # R-CL568-1
    return FillDelay(seconds=secs, basis=basis, bounded=bounded, close_at=close_at,
                     closure=session_closures(clock, close_at),
                     price_seconds=priced if priced != secs else None)


def session_closures(clock, close_at, *, reach_days=14):
    """R-CL521-3's closures. The owner is `fill_convention.session_closures`
    since CL-521's judge half, which reads the same function."""
    from adaptive_apex.research import fill_convention as fc
    return fc.session_closures(clock, close_at, reach_days=reach_days)


#: F309 / CL-1358: the snapshot field, and the value a label takes when its read failed.
LABEL_ERRORS_FIELD = "label_errors"
LABEL_UNREAD = "unread"


def label_read(errors: dict, name: str, read, absent):
    """F309 / CL-1358 (audit R06 depth, W11.06): a LABEL or LEARNING read, isolated.

    Only for inputs and wires no paper decision stands on: the bucket cut (T-R20's
    telemetry label, prospecting's store), bg_passes (creation scores, the creation
    loop's store), the F25 ledger, the exchange-rate field and the composition
    verdict. Ablating them changed 0 of 43 decisions; torn, two of them stopped all
    43 legs. On a raise: the error is put in `errors[name]`, printed, and `absent`
    is returned, so the legs step and the label reads absent. It is NOT for
    PROTECTIVE inputs (the screening register, the T0 pins, the registry): those
    stay outside it and halt the book when torn, as designed."""
    try:
        return read()
    except Exception as exc:                                # noqa: BLE001
        errors[name] = f"{type(exc).__name__}: {str(exc)[:160]}"
        print(f"LABEL READ FAILED {name}: {errors[name][:120]} "
              f"(legs step; the label reads absent)")
        return absent


def label_absent(errors: dict, name: str) -> dict:
    """The field a failed learning wire leaves on the period row: absent, and why."""
    return {LABEL_UNREAD: errors.get(name) or "not computed"}


def _record_consumed(inst, interval, spec, fs, start_after, on) -> None:
    """F16 / CL-480: the forward stage's FIRST-CONSUMED record. Each forward
    bar's value as this step first saw it, the previous bar of the same
    vintage, and whether R-TB-4's trusted prefix covered it. Read by
    `holder_restatement.measure` each tester cycle. The store index is read
    once per run. Never raises: the record must not stop a paper step.

    ~~RECORDED, not enforced (enforcing it is CL-482)~~ — CL-482 (F43,
    2026-11-03) enforces it: `fs` is `forward_series.consumable`'s view, and
    the record is fed the KEPT bars the step consumes, with their own trusted
    count, through `forward_series.record_consumed` (the one call the gate
    `scripts/mc_cl482_forward_trusted_prefix.py` makes too)."""
    global _CONSUMED_INDEX
    try:
        from adaptive_apex.testing import holder_restatement as _hr
        path = REPO / _hr.STORE_CONSUMED
        if _CONSUMED_INDEX is None:
            _CONSUMED_INDEX = _hr.consumed_index(path)
        symbol = (spec or {}).get("symbol") or inst
        _fsx_record_consumed(path, _CONSUMED_INDEX,
                             _hr.series_key(symbol, interval), fs,
                             start_after=start_after, consumed_on=on)
    except Exception as exc:                                # noqa: BLE001
        print(f"consumed record skipped for {inst}: "
              f"{type(exc).__name__}: {str(exc)[:100]}")


#: CL-663: the consumed-inputs record's indexes, read once per run.
_CI_INDEX = None
_CI_REWRITES = None


def _record_inputs(family, params, fs, start_after, on, key) -> None:
    """CL-663 (R-CL486-2 as RULED): the forward stage's FIRST-CONSUMED record
    of the aux inputs a leg reads (`consumed_inputs`), the twin of
    `_record_consumed` for prices, and the rewrites of a consumed date named
    once. Never raises: the record must not stop a paper step."""
    global _CI_INDEX, _CI_REWRITES
    try:
        from adaptive_apex.testing import consumed_inputs as _ci
        from adaptive_apex.testing.t0_parity import forward_inputs
        inputs = forward_inputs(family, params)
        if not inputs:
            return
        if _CI_INDEX is None:
            _CI_INDEX = _ci.consumed_index(REPO / _ci.STORE_CONSUMED)
            _CI_REWRITES = _ci.rewrites_index(REPO / _ci.STORE_REWRITES)
        last = str(fs.kept[-1][0]) if fs.kept else ""
        found = _ci.rewrites(_CI_INDEX, inputs, start_after=start_after,
                             last_bar=last)
        if found:
            _ci.record_rewrites(REPO / _ci.STORE_REWRITES, _CI_REWRITES, found,
                                seen_on=on, strategy_id=key)
            print(f"{key:<14} INPUT REWRITE: {_ci.summary(found)[:120]}")
        _ci.record(REPO / _ci.STORE_CONSUMED, _CI_INDEX, inputs,
                   start_after=start_after, last_bar=last, consumed_on=on,
                   strategy_id=key)
    except Exception as exc:                                # noqa: BLE001
        print(f"consumed inputs record skipped for {key}: "
              f"{type(exc).__name__}: {str(exc)[:100]}")


from adaptive_apex.research import basket_hold as _bh                # noqa: E402

#: `hold_route.FAMILY`: a multi-leg row of this family is a bucket-verdict
#: basket (the only multi-member hold route, CL-401).
_HOLD_FAMILY = "buy_and_hold"


def _hourly_day_returns(symbol: str) -> dict:
    """F18 / CL-1112 (R-CL1112-1): the instrument's 1h day returns from its CACHED 1h file only, read
    as one pair (CL-359); {} where there is no file or it cannot be read. Never fetched: a second
    opinion must not spend a vendor request."""
    from adaptive_apex.data_vendors.market_data import cache_path, read_pair
    from adaptive_apex.series.print_repair import day_returns
    p = cache_path(symbol, "1h")
    if not p.exists():
        return {}
    try:
        text = read_pair(p).text
    except Exception:                                   # noqa: BLE001
        return {}
    rows = []
    for line in text.splitlines()[1:]:
        a = line.strip().split(",")
        if len(a) >= 2:
            rows.append((a[0], a[1]))
    return day_returns(rows)


def forward_print_guard(symbol: str, kept, after: str):
    """F18 / CL-1112, R-CL1112-1 (BUILT PROVISIONALLY under ledger note 0766b79b, Hussain reviews
    after): (series the step consumes, reading). A daily bar after the leg's admission that the
    forward rule (`series/print_repair.quarantine_forward`) quarantines is marked at the previous
    accepted close; the stores keep what the vendor SERVED (the inputs are recorded before this).
    A failure leaves the series as served and says why: the guard never stops a step."""
    try:
        from adaptive_apex.research.outlier_policy import load_policy
        from adaptive_apex.series.print_repair import quarantine_forward
        return quarantine_forward(list(kept), load_policy(str(REPO)),
                                  _hourly_day_returns(symbol), after)
    except Exception as exc:                            # noqa: BLE001
        return list(kept), {"rule": "forward_quarantine", "state": "NOT_JUDGED",
                            "why": f"{type(exc).__name__}: {str(exc)[:160]}"}


def is_basket_hold(row) -> bool:
    """F115 / CL-401: a registry row the basket conventions govern."""
    return row.get("family") == _HOLD_FAMILY and len(legs_of(row)) > 1


def basket_score_record(eq_rows, sid, legs) -> dict:
    """F115 / CL-401 (R-CL401-1, addendum 1588): the running score of a basket
    hold on `basket_hold.paper_path`, the judge's own convention, scored by
    the same `score_from_path` every strategy's is. A rebalance's turnover is
    charged at each leg's registry rate a side on that date
    (`paper_rate.registry_side_rate`); a date the registry cannot price is
    charged the leg's class figure and counted in `basket.unpriced_fees`,
    never zero. Fewer than the minimum legs with points: no score, with why."""
    from adaptive_apex.testing.forward_exposure import leg_bar_points, score_from_path
    from adaptive_apex.testing.t1_paper import PAPER_WEIGHT
    inst_of = {leg_key(sid, i, legs): i for i in legs}
    # Read per LEG KEY: `leg_bar_points(rows, sid)` matches `sid|...` only, and a
    # leg is keyed `sid::inst` (`asset_access.leg_key`), so the strategy-level
    # read returns no legs (logged through the door, found by this build).
    # [F16 / CL-1058, 2026-12-04: `_belongs` now reads `sid::inst` through
    # `testing/leg_keys`, so the strategy-level read finds the legs too; the
    # per-key read stays, and returns the same points.]
    pts = {k: leg_bar_points(eq_rows, k).get(k) or {} for k in inst_of}
    pts = {k: v for k, v in pts.items() if v}
    if len(pts) < _bh.MIN_MEMBERS:
        return {"score": None, "reason": (f"basket: {len(pts)} leg(s) with points, "
                                          f"below {_bh.MIN_MEMBERS}"),
                "n_points": 0, "n_returns": 0, "returns_per_year": None,
                "se": None, "rho1": None}
    rate_fn = {k: registry_side_rate(i) for k, i in inst_of.items()}
    unpriced = []

    def _fee(k, d):
        got = rate_fn[k](d, None)
        if got.rate is not None:
            return float(got.rate)
        unpriced.append((k, d))
        return float(SIDE_COST_BY_CLASS.get(asset_class_of(inst_of[k]) or "", 0.0))

    path, info = _bh.paper_path(pts, _fee)
    rec = dict(score_from_path(path, weight=PAPER_WEIGHT))
    rec["basket"] = {"convention": _bh.VERSION, "ruling": _bh.RULING,
                     "every": _bh.EVERY, "phase": _bh.PHASE,
                     "turnover_cost": info.turnover_cost, "events": info.events,
                     "retired_at": info.retired_at,
                     "unpriced_fees": len(unpriced)}
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    # F16 / CL-1116: when this run stepped. Read ONCE, here (S8: never inside a
    # step); every state row this run writes carries it. Overridable for tests.
    ap.add_argument("--stepped-at", default=None)
    args = ap.parse_args()
    global READING_DAY
    READING_DAY = args.fetched_on
    import datetime as _dt
    stepped_at = args.stepped_at or _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")

    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row

    def _store_rows(p):
        # The old read raised on a missing file; so does this.
        got = _jr.read_rows(p)
        if not got.exists:
            raise FileNotFoundError(2, "No such file or directory", str(p))
        _jr.tell(got)
        return list(got.rows)

    strategies = _store_rows(REG)
    # F03 (CL-40's MXNZAR ruling, addendum 665, "void them"): a ruled-void
    # strategy is out of the forward book — `config/void_evidence.yaml`.
    from adaptive_apex.testing.forward_holds import voided as _voided
    _void = _voided(str(REPO))
    strategies = [s for s in strategies
                  if s.get("strategy_id") not in _void]
    # F309 / CL-1358: what a label or learning read could not do this run. Each
    # one is printed, written to the snapshot, and carried by the tester onto its
    # progress row as `t1_label_errors`, where alerts.rules.loop_recorded_error
    # pages it; the legs step regardless.
    label_errors: dict = {}
    # T-R20: bucket id + membership version ride per-instrument telemetry.
    # ~~cut = json.loads(cut_path.read_text(...)) unguarded~~ (CL-1358: a torn cut,
    # prospecting's store, raised out of main and no leg stepped): a LABEL read.
    cut_path = REPO / "data" / "prospecting" / "bucket_cut_v1.json"

    def _read_cut():
        if not cut_path.exists():
            return {}, "none"
        cut = json.loads(cut_path.read_text(encoding="utf-8"))
        return dict(cut.get("bucket_of") or {}), str(cut.get("version", "none"))

    bucket_of, bucket_version = label_read(label_errors, "bucket_cut", _read_cut,
                                           ({}, LABEL_UNREAD))
    blocked: dict = {}
    interval_basis: dict = {}     # CL-1130: every interval NOT declared by its row
    from adaptive_apex.testing.intake import (UndeclaredInterval, declared_interval,
                                             spawn_bar_sizes)
    _spawn_bar = spawn_bar_sizes(REPO / "data" / "trials" / "kc4_pool.jsonl")
    # Learning wires (item 14 S2, 2026-09-18): the F25 ledger gate, the
    # exchange rate the score is weighted by (T-R8, read from T2's
    # measurement), and the composition verdict (T-R19). The ledger is
    # per-process by design; the durable record is the period row.
    # CL-1358: both are LEARNING reads (0 of 43 decisions changed with the wires
    # removed, the row's ablation); a failure leaves the F25 gate unread, never the book.
    ledger = label_read(label_errors, "running_score_ledger", RunningScoreLedger, None)
    # bg_passes is the creation loop's store, read here only for creation scores.
    creation_of = label_read(
        label_errors, "bg_passes",
        lambda: {_r.get("strategy_id"): (_r.get("g2_creation_score"), _r.get("run_on"))
                 for _r in _jr.rows(PASSES)}, {})
    t2_status = load_t2_status(T2_STATUS)
    previous_on = previous_tick_on(LOOP_PROGRESS, before=args.fetched_on,
                                   require=None)
    # R-CL521-1 (viii), per-bar writes: read once, so a run compares against the
    # store as it stood, and a run with nothing new appends nothing.
    from adaptive_apex.testing import per_bar_writes as pbw
    written = pbw.last_written(TELEMETRY)
    # CL-663: the T0 pins, read once; a leg is held on a drift from its pin.
    from adaptive_apex.testing.t0_parity import frozen_index as _frozen_index
    _frozen = _frozen_index(REPO / "data" / "tester" / "t0_frozen.jsonl")
    # F03 / CL-847: sub-ruling 2's testing column (addendum 665) reaches a
    # strategy ALREADY admitted. One whose instrument (or basket member) reads
    # a screening status that does not allow testing is held BY NAME, every
    # cycle, and steps again the cycle the register reads PASS. Read once.
    from adaptive_apex.testing.forward_holds import screening_held as _screening_held
    _scr_held = _screening_held(strategies, root=str(SCREENING_ROOT))
    for s in strategies:
        sid, family = s["strategy_id"], s["family"]
        # CL-1130: the bar size from its one owner. A row with none, dated on or
        # after the day the estate first stepped another size, is held BY NAME,
        # never stepped as daily; a pre-2026-09-01 row resolves to 1d and its
        # basis is written to this station's snapshot.
        try:
            interval, _iv_basis = declared_interval(
                s, dated_by="verified_on", spawn_bar=_spawn_bar.get(sid))
        except UndeclaredInterval as exc:
            blocked[f"{sid}|*|?"] = str(exc)[:300]
            print(f"{sid:<14} HELD: {str(exc)[:120]}")
            continue
        if _iv_basis != "declared":
            interval_basis[sid] = _iv_basis
        # F115 / CL-401 (R-CL401-1 (3'') strict, RULED, addendum 1588): in a
        # BASKET hold a member whose screening no longer allows testing LEAVES
        # (its leg is not stepped, so its bars stop and the basket path exits
        # it at the next bar's close); the basket is held whole only when
        # fewer than its minimum would remain.
        _basket = is_basket_hold(s)
        _left = {}
        if sid in _scr_held and _basket:
            _left = _screening_held([{"strategy_id": m, "instrument": m}
                                     for m in legs_of(s)], root=str(SCREENING_ROOT))
            if len(legs_of(s)) - len(_left) >= _bh.MIN_MEMBERS:
                _scr_held = {k: v for k, v in _scr_held.items() if k != sid}
        if sid in _scr_held:
            blocked[f"{sid}|*|{interval}"] = _scr_held[sid][:300]
            print(f"{sid:<14} BLOCKED: {_scr_held[sid][:100]}")
            continue
        legs = legs_of(s)
        # F102 (CL-348): a station pass trades its judged object — the
        # averaged position, by `t1_paper.step_paper_averaged` — and every
        # other strategy the cited grid point on `step_paper`, exactly as
        # before (`averaged_position.forward_params` is the one answer). A
        # member set the grid no longer reproduces is refused by name; T0
        # records the same refusal as a defect.
        try:
            params = forward_params(s)
        except StationUnreproducible as exc:
            blocked[f"{sid}|*|{interval}"] = f"station unreproducible: {exc}"[:300]
            print(f"{sid:<14} BLOCKED: station unreproducible: {str(exc)[:90]}")
            continue
        _step = step_paper_averaged if is_station(params) else step_paper
        leg_results = []
        #: `L12 CR-FORWARD-EXPOSURE` (2026-10-07, CL-63): per leg, whether
        #: the engine saw the market this run — so "no trades" downstream can
        #: be told apart from a leg that was blocked or never got a bar.
        leg_status = []
        #: CL-482: per leg, what R-TB-4 held back this run — rides on the
        #: period row's `running_score_basis`, the record of what bars the
        #: score stands on, so the exclusion is visible rather than silent.
        tail_exclusion = {}
        for inst in legs:
            if inst in _left:
                blocked[f"{sid}|{inst}|{interval}"] = (
                    f"left the basket: {_left[inst]} (R-CL401-1 (3''))")[:300]
                leg_status.append((leg_key(sid, inst, legs), BLOCKED,
                                   "left the basket (R-CL401-1 (3''))"))
                continue
            # F57 / CL-813, R-F57-1 option (H), PROVISIONAL: a daily leg SCORES
            # on its declared scoring series (ISUS: the trade route ISUS.LSE),
            # tagged so a changed series re-bases the leg from admission
            # (`testing/series_seam`). Undeclared: `series_spec`, as before.
            _route, series_tag = (scoring_spec(inst) if interval == "1d"
                                  else (None, None))
            spec = _route if series_tag is not None else series_spec(inst)  # F47 / CL-186
            if interval == "1d" and spec:
                # `G13 CP-ASSET-CLASS` (2026-09-26, addendum 438). This read
                #     cls = "crypto" if inst.endswith(".CC") else "equity"
                # a TWO-way ternary that called everything non-crypto equity, so
                # the three registered fx crosses were charged 5.51 bps/side
                # instead of 29.45 — 5.34x under, across four strategy slots.
                # `asset_class_of` now asks the instrument's own SCHEDULE first,
                # so ISUS and BTC-USD resolve although neither carries a vendor
                # suffix, and an unclassifiable instrument BLOCKS rather than
                # defaulting to equity.
                cls = asset_class_of(inst)
                side_cost = SIDE_COST_BY_CLASS.get(cls or "")
                if cls is None or side_cost is None:
                    access = Blocked(
                        f"class unresolved or cost absent for {inst!r} "
                        f"(class={cls!r}) — a guessed class is a guessed fee")
                else:
                    access = (cls, side_cost, get_daily(
                        dict(spec, source="eodhd"),
                        fetched_on=args.fetched_on))
            else:
                access = resolve_access(inst, interval,
                                        fetched_on=args.fetched_on)
            if isinstance(access, Blocked):
                blocked[f"{sid}|{inst}|{interval}"] = access.reason
                print(f"{sid:<14} {inst} BLOCKED: {access.reason[:100]}")
                leg_status.append((leg_key(sid, inst, legs), BLOCKED,
                                   access.reason[:200]))
                continue
            _cls, cost_side, series = access
            key = leg_key(sid, inst, legs)
            # CL-482 (F43, 2026-11-03): R-TB-4 at the forward stage. The step
            # consumes only the bars the record declares complete; a still-
            # forming newest bar is held back and stepped on its FINAL value
            # next cycle. The fill bar does not move (a decision on bar d
            # fills at the next bar's close either way) — measured, the gate
            # `scripts/mc_cl482_forward_trusted_prefix.py`. Never raises.
            fs = consumable(series, (spec or {}).get("symbol") or inst, interval)
            tail_exclusion[key] = fs.record()
            # F14 / CL-984 (r1), R-CL984-1 provisional: the leg's record names
            # the daily price field it stepped on, and whether its entry named
            # it or the declaration supplied it, so the day the non-US legs
            # move from `close` to `adjusted_close` is a dated seam on the
            # record itself; past rows are never rewritten.
            if interval == "1d" and spec:
                from adaptive_apex.data_vendors.market_data import field_of
                _fld, _how = field_of(spec)
                tail_exclusion[key].update(field=_fld, field_from=_how)
            # CL-486 (F125, R-CL486-3): an aux-fed rule whose input is absent
            # or stale would step as held or flat — a QUIET leg that is really
            # a missing input. Blocked by name before anything is consumed.
            from adaptive_apex.testing.t0_parity import forward_input_block
            _why = forward_input_block(family, params, fs.kept)
            if _why:
                blocked[f"{sid}|{inst}|{interval}"] = _why
                print(f"{sid:<14} {inst} BLOCKED: {_why[:100]}")
                leg_status.append((key, BLOCKED, _why[:200]))
                continue
            # CL-663 (R-CL486-1 as RULED): a leg whose runtime params differ
            # from its T0 pin, or whose stored judged params the estate no
            # longer re-derives, is HELD by name before anything is consumed.
            # Before this, T0 refused the drift and T1 kept stepping on it.
            _hold = params_hold(s, frozen=_frozen.get(key))
            if _hold:
                _hold = f"params hold: {_hold}"
                blocked[f"{sid}|{inst}|{interval}"] = _hold[:300]
                print(f"{sid:<14} {inst} BLOCKED: {_hold[:100]}")
                leg_status.append((key, BLOCKED, _hold[:200]))
                continue
            # CL-663 (R-CL486-2 as RULED): the input values this step consumes,
            # first write wins, and any consumed date rewritten since — shadow,
            # guarded, never stops the step.
            _record_inputs(family, params, fs, s["verified_on"],
                           args.fetched_on, key)
            # F16 / CL-480: record what this step consumes BEFORE it steps
            # (`_record_consumed` above; guarded, never stops the step).
            _record_consumed(inst, interval, spec, fs, s["verified_on"],
                             args.fetched_on)
            # F18 / CL-1112, R-CL1112-1 (PROVISIONAL, ledger note 0766b79b): a daily
            # print the forward rule quarantines is stepped at the previous close;
            # the reading rides on the period row beside the tail exclusion. It
            # judges the SERVED closes, so it runs before the CL-1111 withholding
            # below, which then nets the guarded series (ratios only).
            kept = fs.kept
            if interval == "1d":
                kept, _pg = forward_print_guard((spec or {}).get("symbol") or inst,
                                                fs.kept, s["verified_on"])
                tail_exclusion[key]["print_guard"] = _pg
            # paper life begins at ADMISSION (verified_on) — history is
            # the backtest, already judged; replaying it here would write
            # reconstructed trades into a decision-time store (addendum
            # 146).
            # F16 / CL-523 (2026-11-04): a SUB-DAY leg fills at the first
            # close at or after its decision's close plus the judge's own
            # delay (measured, else R-CL517-2's bound), never the next 15m
            # close a live order an hour late could not get. Daily: None.
            try:
                delay = sub_day_delay((spec or {}).get("symbol") or inst,
                                      interval, kept)
            except Exception as exc:                    # noqa: BLE001
                blocked[f"{sid}|{inst}|{interval}"] = (
                    f"sub-day fill delay unreadable: {type(exc).__name__}: {exc}"[:300])
                print(f"{sid:<14} {inst} BLOCKED: sub-day fill delay unreadable")
                leg_status.append((key, BLOCKED, "sub-day fill delay unreadable"))
                continue
            # F95 / CL-801 (R-CL801-1 option T-prime, RULED by Hussain,
            # "approved", ledger addendum 1538; ruling 737's condition 2): each
            # fill is charged the instrument's registry RATE a side on its own
            # bar date, never the class figure; a bar with no schedule known on
            # its date fills UNPRICED, never zero (`testing/paper_rate`). The
            # class figure still gates admission above (a guessed class is a
            # guessed fee) and is no longer what a fill is charged.
            # F14 / CL-1111 (R-CL1111-1 W15, PROVISIONAL): a `.US` daily leg on
            # adjusted_close is stepped on its series with each dividend NET of
            # the 15% US-UK treaty withholding (`testing/withholding`). Only
            # the series the step books moves: T0 and the F16 consumed record
            # above keep the vendor's gross bytes. Never raises; the reading
            # goes on the leg's record.
            from adaptive_apex.testing import withholding as _wht
            from adaptive_apex.data_vendors.market_data import field_of as _field_of
            _fld_w = _field_of(spec or {"symbol": inst})[0]
            step_series, _w_reading = _wht.for_step(
                kept, (spec or {}).get("symbol") or inst, interval, _fld_w)
            tail_exclusion[key]["withholding"] = _w_reading
            r = _step(STATE, TELEMETRY, strategy_id=key,
                           family=family, instrument=inst, params=params,
                           series=step_series, cost_side=cost_side,
                           side_rate=registry_side_rate(inst),
                           series_tag=series_tag,
                           # F16 / CL-1116: the row says when it was stepped and
                           # what the tail guard read (`t1_paper.step_reading`)
                           step_record={"stepped_on": args.fetched_on,
                                        "stepped_at": stepped_at,
                                        "tail": tail_exclusion[key]},
                           start_after=s["verified_on"], delay=delay)
            leg_results.append((key, r))
            leg_status.append((key,) + classify_leg_step(
                r, as_of=args.fetched_on, asset_class=_cls))
            bucket_row = {
                "shape": "bucket_fields", "strategy_id": key,
                "instrument": inst,
                "bucket_id": bucket_of.get(inst),
                "membership_version": bucket_version,
                "as_of": args.fetched_on,
                "basis": "T-R20: documentation contract",
            }
            if not pbw.repeats_last(written.get((pbw.BUCKET, key)), bucket_row, pbw.BUCKET):
                from adaptive_apex.governance.locked_append import open_append
                with open_append(TELEMETRY, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(bucket_row) + "\n")
        exposure = period_exposure(leg_status, as_of=args.fetched_on)
        if not leg_results:
            # every leg blocked: held in the snapshot, not lost — and, from
            # L12, ON THE RECORD: the blocked snapshot is overwritten each
            # run, so without this row a week of blocking left no trace.
            write_exposure(TELEMETRY, strategy_id=sid,
                           as_of=args.fetched_on, exposure=exposure)
            continue
        # R-CL-26: per-leg rows stand on their own keys; the strategy's
        # AGGREGATE is the equal-weight mean of leg equities (a priori),
        # scored beside them so a dead leg cannot hide in the average.
        r = leg_results[-1][1]
        # CL-244, addendum 717 ruling 3: the window starts at its newest restart
        from adaptive_apex.testing.window_restart import windowed as _windowed
        eq_rows = _windowed(REPO, _store_rows(STATE))
        leg_keys = {k for k, _ in leg_results}
        # `L12 CR-FORWARD-EXPOSURE` (2026-10-07, fault CL-08). This fed EVERY
        # state row — a snapshot per loop cycle, ~46 a data day — to
        # `paper_running_score`, so the 20-point floor was met by repeats
        # and the Sharpe was taken over the zeros between copies (S-BG-0238:
        # 917 rows on 20 bar dates). The score now stands on one point per
        # bar, and the row says how many and with what standard error.
        # F115 / CL-401 (R-CL401-1 (b-M21), RULED, addendum 1588): a basket
        # hold scores the object its judge scored, 1/N rebalanced every 21
        # bars with leavers exited (`basket_hold.paper_path`), never R-CL-26's
        # equal-weight mean of leg equities (a basket held and never rebalanced).
        score_rec = (basket_score_record(eq_rows, sid, legs) if _basket
                     else running_score_record(eq_rows, sid))
        score = score_rec["score"]
        period_end = r["last_date"] or args.fetched_on
        # `G13`: the second copy of the same two-way ternary.
        cls0 = asset_class_of(legs[0])
        # CL-1358: the three learning wires are LABEL work: one that raises marks
        # its own field absent (with why) on this period row, and the next
        # strategy is still stepped.
        rate, ruling_ref, replaced = label_read(
            label_errors, f"exchange_rate:{sid}",
            lambda: rate_for(t2_status, family=family,
                             venue=VENUE_BY_CLASS.get(cls0, "?")),
            (None, LABEL_UNREAD, False))
        c_score, judged_on = creation_of.get(sid, (None, None))
        gate = (label_absent(label_errors, "running_score_ledger") if ledger is None
                else label_read(
                    label_errors, f"f25_ledger:{sid}",
                    lambda: ledger_update(
                        ledger, strategy_id=sid, creation_score=c_score,
                        judged_on=judged_on, new_score=score, effective_at=period_end,
                        trade_evidence_ref=("data/tester/telemetry.jsonl period "
                                            + sid + " " + period_end),
                        exchange_rate_ruling=ruling_ref),
                    None))
        if gate is None:
            gate = label_absent(label_errors, f"f25_ledger:{sid}")
        composition = label_read(
            label_errors, f"composition:{sid}",
            lambda: composition_for(
                strategy_id=sid, n_legs=len(legs),
                singles_paper_returns=[x for _, x in paper_daily_returns(eq_rows, sid)],
                m_paper_returns=None,
                distinct_periods=len({row.get("last_date") for row in eq_rows
                                      if row["strategy_id"] in leg_keys}),
                on=args.fetched_on, previous_on=previous_on),
            None)
        if composition is None:
            composition = label_absent(label_errors, f"composition:{sid}")
        write_period(TELEMETRY, strategy_id=sid,
                     period_end=period_end,
                     stage="T1",
                     running_score=running_score_field(
                         score, score_rec["reason"]),
                     cusum_state={"shortfall_vs_dial": {
                         "not_applicable": "T1: the dial channels "
                         "activate with the live twin at T2"}},
                     dials_vs_f28={"cost": "paper charge inside the "
                                           "declared interim by "
                                           "construction"},
                     capacity_signal="paper size: none",
                     learning={
                         "exchange_rate": {"rate": rate, "replaced": replaced,
                                           "ruling": ruling_ref,
                                           "note": ("the score above was "
                                                    "weighted by t1_paper."
                                                    "PAPER_WEIGHT at scoring "
                                                    "time; this field records "
                                                    "which rate that was")},
                         "f25_ledger": gate,
                         "composition": composition},
                     exposure=exposure,
                     running_score_basis=dict({
                         k: score_rec[k] for k in
                         ("n_points", "n_returns", "returns_per_year", "se",
                          "rho1", "reason")}, tail_exclusion=tail_exclusion),
                     prior=written.get((pbw.PERIOD, sid)))
        # The RunningScoreLedger is per-process by design (in-memory); the
        # durable forward record is this period row, whose `learning`
        # block now carries the gate's result and the rate (item 14 S2).
        # ~~grey = {...}; write_grey(BOOK, sid, grey)~~ — RETIRED 2026-10-19
        # (F97 / CL-334, RULED by Hussain in ledger addendum 810: the workbook
        # is retired from the tester; nothing writes it and nothing reads it).
        # Everything the grey write carried is already on the records: the
        # running score with its basis on the period row written just above,
        # the status in registry.jsonl, and the status reason's parts
        # (verified_on, equity, trades_this_step, exposure) in registry.jsonl,
        # t1_state.jsonl and the period row. The write was also the fault: on
        # 2026-10-14 a restart tree-killed T1 mid-save, the torn book raised
        # BadZipFile (not a GreyBoundary) at the FIRST strategy holding a row,
        # and every strategy after it stopped being stepped.
        running = round(score, 4) if score is not None else None
        print(f"{sid:<14} {r['last_date']}  held={r['held']}  "
              f"equity={r['equity']:.4f}  trades+={r['trades_this_step']}"
              f"  score={running}"
              f"  exposure={exposure['status']}"
              + (f"  legs={len(leg_results)}" if len(legs) > 1 else ""))

    # ~~write_text(json.dumps(...))~~ in place — R-F97-3, RULED by Hussain (ledger addendum
    # 816): temp-then-replace, so a restart's tree-kill leaves the old store or the new
    # one, never a torn one. The sorted round-trip keeps the bytes identical.
    from adaptive_apex.runtime.durable_replace import write_json as _write_json
    _write_json(str(REPO / "data" / "tester" / "blocked_snapshot_t1.json"),
                json.loads(json.dumps({"as_of": args.fetched_on, "station": "T1",
                                       "blocked": blocked, "interval_basis": interval_basis,
                                       LABEL_ERRORS_FIELD: label_errors}, sort_keys=True)), indent=2)


if __name__ == "__main__":
    main()
