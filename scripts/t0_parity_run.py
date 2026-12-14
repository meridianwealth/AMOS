"""Run T0 shadow parity over every admitted tester strategy — the daily
incubation pass (build order P2; R-CL-19: no capital, no learning
weight).

Cadence note (operational, traced): run once per data day — manually,
by scheduler, or appended to the creation daemon's sweep cycle. Re-runs
on the same data are harmless: a bar already recorded is not
re-appended, and the streak counts PARITY_OK days once each.

Params provenance at first freeze: the family convention candidate the
daemon spawned with (rs.GRIDS[family][1]); buy-and-hold has none; a station
pass, its judged object (F102, CL-348 — `averaged_position.forward_params`). The
freeze is what the strategy IS from then on — a later convention edit
becomes a refusal here, not a silent re-parameterisation.

Usage:
    python scripts/t0_parity_run.py --fetched-on 2026-08-30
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
    Blocked, leg_key, legs_of, resolve_access)
from adaptive_apex.testing.t0_parity import (                 # noqa: E402
    ParityDefect, run_parity, series_spec)
from adaptive_apex.testing.averaged_position import (         # noqa: E402
    StationUnreproducible, forward_params)
from adaptive_apex.testing.forward_series import consumable  # noqa: E402

REG = REPO / "data" / "tester" / "registry.jsonl"
PARITY = REPO / "data" / "tester" / "t0_parity.jsonl"
FROZEN = REPO / "data" / "tester" / "t0_frozen.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"
BLOCKED = REPO / "data" / "tester" / "blocked_snapshot.json"


#: CL-663: the consumed-inputs index, read once per run.
_CI_INDEX = None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetched-on", required=True)
    args = ap.parse_args()

    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    _got = _jr.read_rows(REG)
    if not _got.exists:
        raise FileNotFoundError(2, "No such file or directory", str(REG))
    _jr.tell(_got)
    strategies = list(_got.rows)
    # F03 (CL-40's MXNZAR ruling, addendum 665, "void them"): a ruled-void
    # strategy is out of the forward book — `config/void_evidence.yaml`.
    from adaptive_apex.testing.forward_holds import voided as _voided
    _void = _voided(str(REPO))
    strategies = [s for s in strategies
                  if s.get("strategy_id") not in _void]
    blocked: dict = {}
    interval_basis: dict = {}     # CL-1130: every interval NOT declared by its row
    from adaptive_apex.testing.intake import (UndeclaredInterval, declared_interval,
                                             spawn_bar_sizes)
    _spawn_bar = spawn_bar_sizes(REPO / "data" / "trials" / "kc4_pool.jsonl")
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
        # F102 (CL-348): a station pass runs its judged object — the member
        # set, bets and weighting creation judged — and every other strategy
        # the cited grid point it always ran (`averaged_position.forward_params`).
        # A member set the grid no longer reproduces is refused by name.
        try:
            params = forward_params(s)
        except StationUnreproducible as exc:
            print(f"{sid:<14} DEFECT: {str(exc)[:120]}")
            continue
        # CL-663 (R-CL486-1 as RULED): a stored row whose derivation moved
        # since admission is named here; T1 HOLDS it (`params_hold`). T0 keeps
        # checking the stored params, which are still what was judged.
        from adaptive_apex.testing.averaged_position import params_hold
        _moved = params_hold(s)
        if _moved:
            print(f"{sid:<14} PARAMS: {_moved[:120]}")
        for inst in legs_of(s):
            # SERIES_SPEC carries per-instrument field overrides for the
            # daily path — kept for 1d so the running book's series is
            # byte-identical to every prior run. Read through its accessor
            # (F47 / CL-186), which returns the same dict.
            spec = series_spec(inst)
            if interval == "1d" and spec:
                access = ("known", None, get_daily(
                    dict(spec, source="eodhd"),
                    fetched_on=args.fetched_on))
            else:
                access = resolve_access(inst, interval,
                                        fetched_on=args.fetched_on)
            if isinstance(access, Blocked):
                blocked[f"{sid}|{inst}|{interval}"] = access.reason
                print(f"{sid:<14} {inst} BLOCKED: {access.reason[:100]}")
                continue
            _cls, _cost, series = access
            key = leg_key(sid, inst, legs_of(s))
            # CL-482 (F43, 2026-11-03): R-TB-4 at the forward stage. T0 records
            # a signal only on a bar the record declares complete; a still-
            # forming newest bar is held back, NAMED on the row, and checked
            # once it completes (`forward_series.consumable`; never raises).
            fs = consumable(series, (spec or {}).get("symbol") or inst, interval)
            # CL-486 (F125, R-CL486-3): an aux-fed rule whose input is absent
            # or stale would record a held or flat signal it never decided.
            # Blocked by name, as an unreachable series is.
            from adaptive_apex.testing.t0_parity import forward_input_block
            _why = forward_input_block(family, params, fs.kept)
            if _why:
                blocked[f"{sid}|{inst}|{interval}"] = _why
                print(f"{sid:<14} {inst} BLOCKED: {_why[:100]}")
                continue
            # CL-663 (R-CL486-2 as RULED): the consumed inputs' rewrites, read
            # only (T1 writes the record), so a revision is read against the
            # input that moved. Never stops the check.
            _rewrites = []
            try:
                from adaptive_apex.testing import consumed_inputs as _ci
                from adaptive_apex.testing.t0_parity import forward_inputs
                global _CI_INDEX
                if _CI_INDEX is None:
                    _CI_INDEX = _ci.consumed_index(REPO / _ci.STORE_CONSUMED)
                _rewrites = _ci.rewrites(_CI_INDEX, forward_inputs(family, params),
                                         start_after=s["verified_on"],
                                         last_bar=str(fs.kept[-1][0]) if fs.kept else "")
            except Exception as exc:                    # noqa: BLE001
                print(f"{key:<14} input rewrites unread: {type(exc).__name__}: "
                      f"{str(exc)[:80]}")
            try:
                r = run_parity(PARITY, FROZEN, strategy_id=key,
                               family=family, instrument=inst,
                               params=params, spec_hash=s["spec_hash"],
                               series=fs.kept, lessons_path=LESSONS,
                               run_on=args.fetched_on,
                               tail_exclusion=fs.record(),
                               input_rewrites=_rewrites)
                print(f"{key:<14} {r['data_date']}  signal={r['signal']}  "
                      f"{r['verdict']}  streak={r['parity_streak']}"
                      + (f"  held back {fs.bars_excluded} incomplete bar(s)"
                         if fs.bars_excluded else "")
                      # R-CL490-2 (addendum 1052): a leg outside the declared
                      # print domain is named, never scored silently.
                      + ("  OUTSIDE the declared print domain "
                         f"(tick {r['domain']['tick_bp']} bp > "
                         f"{r['domain']['max_tick_bp']} bp)"
                         if r.get("domain", {}).get("in_domain") is False else ""))
            except ParityDefect as exc:
                print(f"{key:<14} DEFECT: {str(exc)[:120]}")
    # ~~write_text(json.dumps(...))~~ in place — R-F97-3, RULED by Hussain (ledger addendum
    # 816): temp-then-replace, so a restart's tree-kill leaves the old store or the new
    # one, never a torn one. The sorted round-trip keeps the bytes identical.
    from adaptive_apex.runtime.durable_replace import write_json as _write_json
    _write_json(str(BLOCKED), json.loads(json.dumps(
        {"as_of": args.fetched_on, "station": "T0", "blocked": blocked, "interval_basis": interval_basis}, sort_keys=True)),
        indent=2)


if __name__ == "__main__":
    main()
