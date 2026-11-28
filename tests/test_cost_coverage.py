r"""The `G09 CP-FABRIC-COST` finding: 0 of 120 targeted rows are priceable.

Built INSTEAD of `G09`, on R3's clause *"Where a build does not move the verdict,
that is the finding — the gap was misidentified or is larger than the build.
Record it rather than building again on the same reading."*

Addendum 363 step 8's pin is *"a row without a cost block is not passed to
creation"*. Measured against the live estate that drops **120 of 120**, which is
an outage and not a gate. These tests hold the measurement, so the day coverage
becomes non-zero the estate sees it rather than discovering it.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import pytest

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.prospecting import cost_coverage as cc

AS_OF = dt.date(2026, 9, 26)
TABLE = (pathlib.Path(__file__).resolve().parents[1]
         / "data" / "prospecting" / "targeting_table.json")


def _targeting_rows():
    if not TABLE.is_file():
        pytest.skip("no targeting table on this machine")
    return json.loads(TABLE.read_text(encoding="utf-8"))["rows"]


# ───────────────────────────────── the finding

def test_the_targeted_and_registered_universes_are_DISJOINT():
    """**THE FINDING THAT STOPPED THE ROW.**

    Not a namespace mismatch — the identities are the same shape
    (`PAXG-USD`/`kraken` against `BTC-USD`/`kraken`). The two sets simply do not
    meet: the registry holds BTC-USD, XRP-USD, ISUS, three fx crosses and four US
    equities; the fabric targets 109 other Kraken pairs and 11 European
    equities.
    """
    rows = _targeting_rows()
    targeted = {(r["instrument"], r["venue"]) for r in rows}
    registered = {(s.instrument_id, s.venue)
                  for s in build_default_registry().schedules}
    # *Dated 2026-10-16 (F12, addendum 772): THE FINDING HAS MOVED, and this is
    # where it shows.* Hussain's option (D) (addendum 767) registered three
    # instruments the fabric also targets — SPY.US, EURUSD.FOREX and
    # XAUUSD.FOREX at ibkr — so the two universes now MEET on exactly those
    # three pairs, by ruling and not by drift. Ten -> thirteen registered. The
    # next test's instruction applies ("update the numbers with the reason; do
    # not delete the test"): the intersection is pinned by name, so a fourth
    # meeting point cannot appear unnoticed.
    # *Dated 2026-11-04 (F128 / CL-504, R-CL504-1):* thirteen -> eighteen. Five
    # creation passes T2 refused for want of a schedule. The meeting set below
    # still reads by name, so this count moving tells nothing about it.
    # *Dated 2026-11-17 (F128 / CL-823, session A4):* eighteen -> fifty. CL-694
    # (d6118f40, R-CL694-1 as ruled) registered the 32 hold-route instruments
    # T2 refused. Measured on the live targeting table the same day: none of
    # the 32 is a targeted row (the meeting set is read by name below and is
    # unchanged), and 0 of 120 targeted rows is priceable. This pin is in the
    # live-state lane, so a worktree's focused set deselects it; that is how
    # d6118f40 landed it red.
    assert len(registered) == 50
    meet = {("SPY.US", "ibkr"), ("EURUSD.FOREX", "ibkr"), ("XAUUSD.FOREX", "ibkr")}
    assert targeted & registered == (meet & targeted), sorted(targeted & registered)
    assert (registered - meet) & targeted == set()


def test_zero_of_the_targeted_rows_is_priceable_and_the_line_says_so():
    """When this stops being zero, `G09` becomes buildable. Update the numbers
    with the reason; do not delete the test."""
    cov = cc.coverage_for(_targeting_rows(), as_of=AS_OF)
    t = cc.tally(cov)
    assert t["targeted"] == len(cov), "every row must come back"
    assert t[cc.PRICED] == 0
    assert t[cc.ABSENT] == t["targeted"]
    line = cc.report_line(cov)
    assert "ZERO" in line
    assert "flat constant" in line


def test_the_gap_is_reported_by_asset_class_so_it_can_be_ordered():
    by_class = cc.unpriceable_by_class(cc.coverage_for(_targeting_rows(),
                                                       as_of=AS_OF))
    assert set(by_class) == {"crypto", "equity"}
    assert by_class["crypto"] > by_class["equity"]


def test_the_crypto_flat_constant_is_the_registrys_own_figure_not_an_invention():
    """**Why the flat constant is a SYMPTOM and not an independent defect.**

    `CLASS_COST["crypto"]` is `2 x 80.0 / 1e4` — exactly twice the registry's
    Kraken commission, re-confirmed against the venue on 2026-09-26. The forex
    constant is the wrong one, and that is `G20 CP-FX-JUDGE`.
    """
    import re
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    m = re.search(r'CLASS_COST = \{"crypto": 2 \* ([\d.]+) / 1e4, '
                  r'"forex": 2 \* ([\d.]+) / 1e4\}', src)
    assert m, "CLASS_COST's shape changed; re-read this claim"
    crypto_per_side, forex_per_side = float(m.group(1)), float(m.group(2))
    btc = next(s for s in build_default_registry().schedules
               if s.instrument_id == "BTC-USD" and s.version == "2")
    assert crypto_per_side == btc.commission_bps == 80.0
    fx = next(s for s in build_default_registry().schedules
              if s.instrument_id.endswith(".FOREX"))
    assert forex_per_side < fx.commission_bps + fx.spread_bps, (
        "the forex constant understates the registry — G20's row")


# ───────────────────────────────── nothing is dropped, nothing is zeroed

def test_every_row_returns_a_verdict_in_order_including_the_unpriceable():
    rows = [{"instrument": "BTC-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "NOPE-USD", "venue": "kraken", "asset_class": "crypto"},
            {"instrument": "XRP-USD", "venue": "kraken", "asset_class": "crypto"}]
    cov = cc.coverage_for(rows, as_of=AS_OF)
    assert [c.instrument for c in cov] == ["BTC-USD", "NOPE-USD", "XRP-USD"]
    assert [c.status for c in cov] == [cc.PRICED, cc.ABSENT, cc.PRICED]


def test_an_absent_row_carries_the_registrys_own_reason_and_no_numbers():
    cov = cc.coverage_for(
        [{"instrument": "NOPE-USD", "venue": "kraken", "asset_class": "crypto"}],
        as_of=AS_OF)
    c = cov[0]
    assert c.status == cc.ABSENT
    assert "NOPE-USD" in c.reason and "no nearest match" in c.reason
    assert not c.points_bps and not c.floors_bps, "an absence carries no figure"


def test_a_missing_share_price_is_an_INPUT_gap_and_not_a_missing_schedule():
    """Conflating them would send someone to register what is already
    registered."""
    rows = [{"instrument": "AMD.US", "venue": "ibkr", "asset_class": "equity"}]
    cov = cc.coverage_for(rows, as_of=AS_OF)
    assert cov[0].status == cc.NEEDS_SHARE_PRICE
    assert "share price" in cov[0].reason
    with_price = cc.coverage_for(rows, as_of=AS_OF,
                                 share_prices={"AMD.US": 160.0})
    assert with_price[0].status == cc.PRICED


def test_a_priced_row_carries_a_point_and_a_floor_at_every_grid_size():
    cov = cc.coverage_for(
        [{"instrument": "BTC-USD", "venue": "kraken", "asset_class": "crypto"}],
        as_of=AS_OF)
    c = cov[0]
    assert set(c.points_bps) == set(cc.SIZE_GRID_USD)
    assert set(c.floors_bps) == set(cc.SIZE_GRID_USD)
    assert all(v == 80.0 for v in c.points_bps.values()), (
        "a pure percentage schedule is flat in size; a flat fee would not be")
    # **UPDATED 2026-09-26 (addendum 440).** This read "every registered band is
    # unresolved (G08)", true until `G15 CP-BAND` registered the measured crypto
    # band. BTC-USD now RESOLVES; the ten other schedules still do not.
    assert c.band_resolved is True, "G15 registered this one's band"


def test_a_flat_fee_schedule_is_NOT_flat_in_size():
    """The counter-case to the one above, so the grid is shown to do work: ISUS
    v2 carries a USD 1.30 flat add, which dominates at small notional."""
    cov = cc.coverage_for(
        [{"instrument": "ISUS", "venue": "ibkr", "asset_class": "equity"}],
        as_of=AS_OF)
    pts = cov[0].points_bps
    assert pts[100.0] > pts[100_000.0], pts
    assert pts[100.0] > 100.0, "the flat fee dominates at USD 100 of notional"


def test_an_empty_table_is_not_coverage():
    assert "nothing to price" in cc.report_line([])


# ───────────────────────────────── the size grid states its own basis

def test_the_size_grid_is_declared_a_priori_with_its_reasoning():
    """R1. The grid is a CHOICE, and the module says so rather than implying it
    was derived."""
    import inspect
    src = inspect.getsource(cc)
    assert "chosen a priori" in src
    assert "Not derived from data, and said so" in src
    assert cc.SIZE_GRID_USD == (100.0, 1_000.0, 10_000.0, 100_000.0)


# ───────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-drop-unpriceable"], True),
    (["--plant-absent-as-zero"], True),
    (["--plant-conflate-share-price"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    """`--plant-drop-unpriceable` is what step 8's pin literally asks for, and
    it must go RED. That is the standing record of why the row is not built."""
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cost_coverage.py",
         "--worlds", "200", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
