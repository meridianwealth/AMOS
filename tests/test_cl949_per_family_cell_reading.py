"""F258 / CL-949: the data gate's per-cell can-test reading, PER FAMILY.

The row's defect (vault CL-949; research/R-CL949-gate-cell-planning-value.md
step 1 F2): `prepare_instrument` handed `data_gate.evaluate` ONE cross-family
minimum (`GATE_TRIPS_PER_BAR`, log_corridor's flips halved), so on daily
records every cell under ~25,000 bars read CANNOT-TEST whatever the families
could do: a check that cannot answer its own question. The families split on
144 of 150 measured cells (F1), so no single figure can carry the reading.

Built PROVISIONAL on R-CL949-1 (the note's section 3.2, PF-S in PF-D's form,
with its four parts):
  * each family read on its OWN prior, by the one conversion
    (`completed_trips_prior`), and its bars needed written;
  * a can-test mark only at the bar size the family's prior was MEASURED on
    (S4: a planning value comes from evidence about the design planned);
  * the six Phase-1 run-start entries (R-CL955 F2) get NO reading while their
    unit is in dispute (CL-965), never a quiet second halving;
  * `untestable_cells` keeps a meaning a reader can act on: the cells NO read
    family can test, and None where no family has a reading.

Plants are RED on the pre-build head; the twins hold the arithmetic R-CL-22
rules (bars x a-priori turnover >= minimum) unchanged.
"""
from __future__ import annotations

import ast
import math
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]

#: R-CL955 F2's table, read from the note (Phase 1 run starts on the ETFs,
#: reproduced to four decimals): the six entries whose unit is in dispute.
RUN_START_SIX = ("breakout", "ma_cross", "rsi_reversion", "seasonality",
                 "stretch_reversion", "ts_momentum")


def _lb():
    import scripts.loop_background as lb
    return lb


def _labels(counts):
    """FILTERED labels, `counts` = {label: bars}, on consecutive days."""
    import datetime as _dt
    out, d = {}, _dt.date(2020, 1, 1)
    for label, n in counts.items():
        for _ in range(n):
            out[d.isoformat()] = (label, "FILTERED")
            d += _dt.timedelta(days=1)
    return out


def _read(counts, *, bar_size="1d", turnover, measured_on=None, withheld=None,
          minimum=30):
    from adaptive_apex.research import data_gate as dg
    return dg.family_cell_reading(
        _labels(counts), bar_size=bar_size, family_turnover=turnover,
        measured_on=measured_on or {f: "1d" for f in turnover},
        withheld=withheld or {}, minimum_trades_per_cell=minimum)


def _prepare_instrument_source():
    src = (REPO / "scripts/loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "prepare_instrument")
    return ast.get_source_segment(src, fn)


# ---- plants (RED before the build) ---------------------------------------

def test_red_plant_a_cell_one_family_can_test_is_not_read_untestable():
    """SQ's defect: 400 daily bars, a fast family (0.30 flips, 0.15 trips/bar,
    60 trips) and log_corridor (0.0024 flips, ~0.5 trips). Under the minimum
    the cell read CANNOT-TEST; per family it is testable for the fast one."""
    r = _read({"A": 400}, turnover={"fast": 0.30, "slow": 0.0024})
    cell = r["cells"]["A"]
    assert cell["can_test"] == ["fast"]
    assert cell["cannot_test"] == ["slow"]
    assert r["untestable_cells"] == []


def test_red_plant_a_cell_no_family_can_test_is_untestable():
    r = _read({"A": 400, "B": 20}, turnover={"fast": 0.30, "slow": 0.0024})
    assert r["untestable_cells"] == ["B"]


def test_red_plant_a_run_start_entry_is_withheld_not_halved():
    """P-UNIT: a run-start figure halved again understates the family by 2x
    (missed 31% to 38% in the gate, R-CL949 4b). It gets no reading, with the
    reason, and appears in no cell's list."""
    reason = "turnover unit in dispute (CL-965)"
    r = _read({"A": 400}, turnover={"fast": 0.30, "runs": 0.20},
              withheld={"runs": reason})
    fam = r["families"]["runs"]
    assert fam["reading"] == reason
    assert fam["bars_needed"] is None and fam["trips_per_bar"] is None
    assert "runs" not in r["cells"]["A"]["can_test"]
    assert "runs" not in r["cells"]["A"]["cannot_test"]


def test_red_plant_a_daily_prior_gives_no_mark_at_1h():
    """F5: per-family priors read off daily bars are false-testable on 58% of
    untestable 1h rows. At 1h a daily prior writes its estimate, never a mark,
    and with no family read the record says None, not 'all testable'."""
    r = _read({"A": 4000}, bar_size="1h", turnover={"fast": 0.30})
    fam = r["families"]["fast"]
    assert fam["reading"].startswith("measured on 1d bars: not a can-test "
                                     "reading at this bar size")
    assert fam["bars_needed"] == math.ceil(30 / 0.15)
    assert r["cells"]["A"]["can_test"] == [] == r["cells"]["A"]["cannot_test"]
    assert r["untestable_cells"] is None


def test_red_plant_a_family_is_read_at_its_own_measured_bar_size():
    """intraday_momentum's prior is PER 15m BAR (CL-517's comment): it is read
    on a 15m record and not on a daily one."""
    turnover = {"intraday": 0.04, "daily": 0.30}
    measured = {"intraday": "15m", "daily": "1d"}
    at15 = _read({"A": 2000}, bar_size="15m", turnover=turnover,
                 measured_on=measured)
    assert at15["cells"]["A"]["can_test"] == ["intraday"]
    assert at15["families"]["daily"]["reading"].startswith("measured on 1d")
    at1d = _read({"A": 2000}, bar_size="1d", turnover=turnover,
                 measured_on=measured)
    assert at1d["cells"]["A"]["can_test"] == ["daily"]
    assert at1d["families"]["intraday"]["reading"].startswith("measured on 15m")


def test_red_plant_the_loop_tables_name_each_prior_basis():
    lb = _lb()
    on = getattr(lb, "TURNOVER_MEASURED_ON", None)
    held = getattr(lb, "TURNOVER_UNIT_IN_DISPUTE", None)
    assert on is not None and held is not None
    assert set(on) == set(lb.TURNOVER)
    assert on["intraday_momentum"] == "15m"
    assert on["abnormal_day_momentum"] == "8h"
    assert {f for f, b in on.items() if b != "1d"} == {
        "intraday_momentum", "abnormal_day_momentum"}
    # ~~`assert tuple(sorted(held)) == RUN_START_SIX`~~ and ~~`assert all(
    # "CL-965" in why for why in held.values())`~~ *(F260 / CL-965, 2026-12-04,
    # session A5: R-CL955-1 RULED, ledger addendum 1609, re-measured the six
    # in flips, which addendum 1571 named as this set's lift. The set is now
    # READ from each entry's stated unit, so it is asserted against that.)*
    from adaptive_apex.research.turnover_basis import withheld
    assert held == withheld(lb.TURNOVER_BASIS)
    assert all(lb.TURNOVER_BASIS[f].unit == "flips" for f in RUN_START_SIX)
    assert all("CL-965" in why for why in held.values())


def test_red_plant_the_loop_record_carries_the_per_family_reading():
    body = _prepare_instrument_source()
    assert "family_cell_reading(" in body
    assert "TURNOVER_MEASURED_ON" in body and "TURNOVER_UNIT_IN_DISPUTE" in body


def test_red_plant_the_record_no_longer_claims_a_conservative_reading():
    """Part 4: the record says what it is. The daily basis claimed 'can_test
    is the conservative reading across families', which is no longer the
    reading; the 1h basis keeps its NOT-conservative limit."""
    from adaptive_apex.research import data_gate as dg
    daily = dg.turnover_basis("1d")
    assert "conservative reading across families" not in daily
    assert "per family" in daily and "completed round trips" in daily
    assert "a-priori" in daily and "gates nothing" in daily
    assert "NOT conservative" in dg.turnover_basis("1h")


def test_red_plant_the_drill_exercises_the_per_family_reading():
    """Part 3: drill_real must exercise the reading the loop writes, with the
    loop's own tables, or it tests a figure the loop no longer uses."""
    from adaptive_apex.health import drill_real as dr
    lb = _lb()
    args = dr.family_reading_args()
    assert args["family_turnover"] is lb.TURNOVER
    assert args["measured_on"] is lb.TURNOVER_MEASURED_ON
    assert args["withheld"] is lb.TURNOVER_UNIT_IN_DISPUTE
    rec = dr.real_drill_receipt("2026-12-03", 949)
    assert "per-family reading" in rec.detail


# ---- twin (GREEN before and after) ----------------------------------------

def test_green_twin_evaluate_reads_one_family_as_before():
    """The healthy path the plants share: evaluate, handed ONE family's own
    prior, marks 200 daily bars of a 0.15-trip family testable and 199 not.
    The build leaves evaluate's arithmetic and signature alone."""
    from adaptive_apex.research import data_gate as dg
    counts = {"A": 1000, "B": 199, "C": 200}
    v = dg.evaluate(
        instrument="X", dated_closes={d: 100.0 for d in _labels(counts)},
        fields_present=("close",), bar_size="1d", provenance="declared",
        tradeable=True, regime_labels=_labels(counts),
        family_trips_per_bar=dg.completed_trips_prior(0.30),
        minimum_trades_per_cell=30, minimum_trades_provenance="a priori")
    assert [c.label for c in v.untestable_cells] == ["B"]


# ---- the reading's contract (new function: absent before the build) -------

def test_contract_one_family_agrees_with_evaluate():
    """With one family the per-family reading IS evaluate's reading for that
    family: same estimate, same mark (R-CL-22's arithmetic unchanged)."""
    from adaptive_apex.research import data_gate as dg
    counts = {"A": 1000, "B": 199, "C": 200}
    r = _read(counts, turnover={"f": 0.30})
    v = dg.evaluate(
        instrument="X", dated_closes={d: 100.0 for d in _labels(counts)},
        fields_present=("close",), bar_size="1d", provenance="declared",
        tradeable=True, regime_labels=_labels(counts),
        family_trips_per_bar=dg.completed_trips_prior(0.30),
        minimum_trades_per_cell=30, minimum_trades_provenance="a priori")
    assert r["untestable_cells"] == [c.label for c in v.untestable_cells] == ["B"]
    assert r["families"]["f"]["bars_needed"] == 200
    assert r["families"]["f"]["trips_per_bar"] == pytest.approx(0.15)


def test_contract_the_reading_states_its_basis():
    r = _read({"A": 10}, turnover={"f": 0.30})
    assert "per family" in r["basis"] and "gates nothing" in r["basis"]
    assert r["families"]["f"]["reading"] == "can-test reading"


def test_contract_a_negative_turnover_is_refused():
    from adaptive_apex.research import data_gate as dg
    with pytest.raises(dg.DataGateMisuse):
        _read({"A": 10}, turnover={"f": -0.1})


def test_contract_unfiltered_labels_are_refused():
    from adaptive_apex.research import data_gate as dg
    with pytest.raises(dg.DataGateMisuse):
        dg.family_cell_reading({"2020-01-01": "A"}, bar_size="1d",
                               family_turnover={"f": 0.3},
                               measured_on={"f": "1d"}, withheld={},
                               minimum_trades_per_cell=30)
