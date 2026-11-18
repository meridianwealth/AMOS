"""CL-439 (F10 LOOP-COST-INPUT): a traded major's own book read is EVIDENCE
until a second read on a LATER day agrees within the record's own band.

RULED by Hussain — ledger addendum 970, option (3), "yes": extend the
measurer to BTC-USD, ETH-USD and SOL-USD, read-only; publish each read as
evidence, never charged until a second read on a later day agrees within the
record's own band; then the charge is the instrument's own touch plus the
ruled walk share; the registry still outranks a measured block.

The band's one-tick floor is R-CL439-1, self-resolved and PROVISIONAL
(`cost_coverage.second_read`). Every row here is synthetic, so the tests are
hermetic.
"""
import importlib.util
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.execution import kappa_estimate as ke
from adaptive_apex.execution import venue_fee_measure as vfm
from adaptive_apex.prospecting import cost_coverage as cc
from adaptive_apex.research import cell_cost as cl

REPO = Path(__file__).resolve().parents[1]
AS_OF = date(2026, 10, 30)


def _read(inst, on, *, all_in=160.03, width=None, tick=0.03, taker=80.0, walk=0.0):
    r = {"instrument": inst, "venue": "kraken", "venue_pair": inst.replace("-", ""),
         "run_on": on, "all_in_round_trip_bps": all_in, "half_spread_bps": 0.015,
         "quoted_spread_bps": 0.03, "quoted_spread_bps_median": 0.03,
         "fee_tier": {"taker_bps": taker, "maker_bps": 40.0},
         "profile": [{"notional_usd": n, "filled": True, "fits_at_touch": walk == 0.0,
                      "impact_beyond_touch_bps": walk} for n in (33.0, 1000.0, 5000.0,
                                                                  25000.0, 100000.0)]}
    if width is not None:
        r["quoted_spread_width_bps"] = width
    if tick is not None:
        r["tick_size_bps"] = tick
    return r


def _cov(rows, inst="ETH-USD"):
    [c] = cc.coverage_for([{"instrument": inst, "venue": "kraken", "asset_class": "crypto"}],
                          as_of=AS_OF, measured_rows=rows)
    return c


def test_the_ruled_majors_and_their_rows():
    assert cc.SECOND_READ_REQUIRED == {("BTC-USD", "kraken"), ("ETH-USD", "kraken"),
                                       ("SOL-USD", "kraken")}
    assert {r["instrument"] for r in cc.TRADED_MAJOR_ROWS} == {"BTC-USD", "ETH-USD", "SOL-USD"}
    # Kraken spells bitcoin XBT; the measurer reads the venue's own pair names.
    assert all(i in vfm.KRAKEN_PAIRS for i, _v in cc.SECOND_READ_REQUIRED)


def test_one_read_is_evidence_and_is_not_charged():
    c = _cov([_read("ETH-USD", "2026-10-29")])
    assert c.status == cc.ABSENT and "EVIDENCE ONLY (CL-439" in c.reason
    assert cc.cost_block(c)["round_trip"] is None


def test_two_reads_on_the_same_day_are_still_one_day():
    c = _cov([_read("ETH-USD", "2026-10-29"), _read("ETH-USD", "2026-10-29")])
    assert c.status == cc.ABSENT and "LATER day" in c.reason


def test_a_later_day_read_inside_one_tick_confirms_and_is_charged():
    rows = [_read("ETH-USD", "2026-10-28", all_in=160.03),
            _read("ETH-USD", "2026-10-29", all_in=160.05)]
    c = _cov(rows)
    assert c.status == cc.MEASURED and c.measured_round_trip_bps == pytest.approx(160.05)
    got, why = cc.second_read(rows, "ETH-USD", "kraken", as_of=AS_OF)
    assert got is rows[1] and "CONFIRMED" in why and "R-CL439-1" in why


def test_a_read_outside_the_band_stays_evidence():
    rows = [_read("ETH-USD", "2026-10-28", all_in=160.03),
            _read("ETH-USD", "2026-10-29", all_in=161.20)]
    c = _cov(rows)
    assert c.status == cc.ABSENT and "outside the band" in c.reason


def test_a_moved_fee_tier_is_a_disagreement():
    rows = [_read("ETH-USD", "2026-10-28", taker=80.0),
            _read("ETH-USD", "2026-10-29", taker=60.0, all_in=120.03)]
    assert "fee tier moved" in _cov(rows).reason


def test_plant_the_literal_band_never_confirms_a_one_tick_book():
    # R-CL439-1's break test: with identical samples (no width) and no tick,
    # the literal band is absent and two identical reads still cannot agree.
    rows = [_read("ETH-USD", "2026-10-28", tick=None),
            _read("ETH-USD", "2026-10-29", tick=None)]
    c = _cov(rows)
    assert c.status == cc.ABSENT and "neither read resolves a band" in c.reason
    # twin: the same reads with the venue's tick recorded do confirm
    rows_t = [_read("ETH-USD", "2026-10-28"), _read("ETH-USD", "2026-10-29")]
    assert _cov(rows_t).status == cc.MEASURED


def test_a_resolved_width_wider_than_the_tick_is_the_band():
    rows = [_read("ETH-USD", "2026-10-28", all_in=160.03, width=0.5),
            _read("ETH-USD", "2026-10-29", all_in=160.40)]
    assert _cov(rows).status == cc.MEASURED


def test_a_read_after_the_date_asked_about_cannot_confirm():
    rows = [_read("ETH-USD", "2026-10-28"), _read("ETH-USD", "2026-10-31")]
    c = _cov(rows)    # as of 2026-10-30: the 31st cannot inform it
    assert c.status == cc.ABSENT and "2026-10-28" in c.reason


def test_the_registry_outranks_a_measured_major():
    rows = [_read("BTC-USD", "2026-10-28"), _read("BTC-USD", "2026-10-29")]
    assert _cov(rows, "BTC-USD").status == cc.PRICED


def test_a_minor_is_untouched_by_the_second_read_rule():
    [c] = cc.coverage_for([{"instrument": "ACA-USD", "venue": "kraken", "asset_class": "crypto"}],
                          as_of=AS_OF, measured_rows=[_read("ACA-USD", "2026-10-29")])
    assert c.status == cc.MEASURED


def test_a_confirmed_major_is_charged_its_own_touch_plus_the_ruled_share():
    rows = [_read("ETH-USD", "2026-10-28", walk=4.0), _read("ETH-USD", "2026-10-29", walk=4.0)]
    blk = cc.cost_block(_cov(rows))
    assert blk["source"] == cc.VENUE_MEASUREMENT and blk["round_trip_is_lower_bound"]
    rt, note = cl.block_round_trip(blk, "crypto", as_of=AS_OF)
    want = ke.WALK_DESIGN_FRACTION[ke.walk_decision("ETH-USD")["design"]]
    assert ke.walk_decision("ETH-USD")["design"] == "P3"
    assert rt == pytest.approx((160.03 + want * 4.0) / 1e4, abs=1e-12)


def _measurer():
    spec = importlib.util.spec_from_file_location(
        "measure_pic", REPO / "scripts" / "measure_per_instrument_cost.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_tick_is_bps_of_the_reads_own_mid():
    m = _measurer()
    assert m.tick_size_bps(0.01, [(2999.99, 1.0)], [(3000.01, 1.0)]) == pytest.approx(0.01 / 3000.0 * 1e4)
    assert m.tick_size_bps(None, [(1, 1)], [(1, 1)]) is None
    assert m.tick_size_bps(0.01, [], [(1, 1)]) is None


def test_the_loop_publishes_a_row_for_each_major():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "TRADED_MAJOR_ROWS" in src and "CL-439" in src



def test_a_registry_priced_major_gets_no_second_block_in_the_loop(tmp_path, monkeypatch):
    # BTC-USD is priced by creation's registry step (T2's oracle); a fee-only
    # block for it in the loop's map would be a second figure for one cost.
    # Hermetic: an empty targeting table and no fx rows, under tmp_path.
    spec = importlib.util.spec_from_file_location("lb439", REPO / "scripts" / "loop_background.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    (tmp_path / "data" / "prospecting").mkdir(parents=True)
    (tmp_path / "data" / "prospecting" / "targeting_table.json").write_text('{"rows": []}', encoding="utf-8")
    monkeypatch.setattr(m, "REPO", tmp_path)
    monkeypatch.setattr(m, "_fx_targeting_rows", lambda: [])
    monkeypatch.setattr(m, "_COST_BLOCKS", {})
    blocks = m.cost_blocks_for(date(2026, 10, 2))
    assert "__error__" not in blocks
    assert "BTC-USD" not in blocks
    assert {"ETH-USD", "SOL-USD"} <= set(blocks)
    assert blocks["ETH-USD"]["round_trip"] is None    # no read: ABSENT, never a zero


# -- CL-442: the later-day read is taken by a standing loop -------------------

def test_the_major_read_is_a_registered_daily_standing_loop_in_the_ghost_pattern():
    """Registration IS the alarm (CL-123): without an entry in `LOOPS`, no
    process takes CL-439's second read and nothing notices that none did."""
    import re
    import scripts.daemon_manager as dm
    from adaptive_apex.runtime.process_identity import STANDING_FLAG
    argv, log = dm.LOOPS["major_cost"]
    assert argv[0] == "scripts/measure_per_instrument_cost.py" and STANDING_FLAG in argv
    # Dated correction, 2026-11-18 (F10 / CL-845, session A8): this line pinned
    # `--majors-only` (addendum 978's build choice, never a ruling). The loop
    # now reads every crypto target with the majors FIRST, so the second read
    # this test exists for is still taken; tests/test_cl845_cost_cadence.py
    # pins the order and the kill safety.
    assert "--majors-only" not in argv
    assert int(argv[argv.index("--interval-seconds") + 1]) == 86400
    assert log.startswith("data/")
    src = open(dm.__file__, encoding="utf-8").read()
    m = re.search(r"-match \"\s*\n?\s*\"'([^']+)' \}", src)
    assert m and "measure_per_instrument_cost\\\\.py" in m.group(1)


def test_each_cycle_reads_its_run_day_at_the_boundary_and_a_failure_is_logged(monkeypatch, capsys):
    m = _measurer()
    days = iter(["2026-10-29", "2026-10-30"])
    seen = []
    monkeypatch.setattr(m, "today_utc", lambda: next(days))
    monkeypatch.setattr(m.time, "sleep", lambda s: None)

    def once(a, run_on):
        seen.append(run_on)
        if run_on == "2026-10-29":
            raise RuntimeError("venue unreachable")
        return 0
    monkeypatch.setattr(m, "run_once", once)
    assert m.main(["--continuous", "--majors-only", "--max-cycles", "2"]) == 0
    assert seen == ["2026-10-29", "2026-10-30"]
    assert "cycle on 2026-10-29 failed" in capsys.readouterr().out


def test_a_one_off_still_requires_its_run_day():
    m = _measurer()
    with pytest.raises(SystemExit):
        m.main(["--majors-only"])
