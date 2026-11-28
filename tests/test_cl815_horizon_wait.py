"""CL-815 (F131): the ratified declared-horizon rule makes a sub-hour cell WAIT.

Ledger addendum 665, 2026-10-09, Hussain, ratified: *"keep 60 minutes
provisionally, applied only at bar sizes of an hour or less and only once the
measured bar-close-to-fill delay is under about 5 minutes; at 15 minutes or more
such a cell waits on faster execution"*. `runtime/execution_delay.py`
`horizon_rule_state` computes the verdict; before CL-815 nothing read it except
for reason text (`fill_convention.measured_latency_s`), so a cell on a venue
measured SLOW was judged at its measured delay and passed T2's (f).

RED plants: a 15m row on a venue whose record says WAITS_ON_EXECUTION while its
delay IS measured (so R-CL517-2's (f) is met) must be held at T2; a FAST venue's
15m row must wait on finer data. GREEN twins: the same rows on 4h, 1d, or under
JUDGED_AT_MEASURED_DELAY, are not held. research/R-CL815-horizon-wait.md.
"""
import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.runtime import execution_delay as ed
from adaptive_apex.testing.promotion_judge import t2_promotion_gate


def _record(verdict, *, measured=True, venue="ibkr", p90_upper=1200.0):
    summ = {}
    if measured:
        for leg in ("ENTRY", "EXIT"):
            summ[f"{venue}/{leg}"] = {"p90_upper_s": p90_upper}
    return {"as_of": "2026-11-19", "summaries": summ,
            "horizon_rule": {venue: {"venue": venue, "verdict": verdict,
                                     "legs": {"ENTRY": "SLOW", "EXIT": "SLOW"}}}}


def _row(interval, instrument="EURUSD.FOREX"):
    r = {"strategy_id": "S-T", "instrument": instrument}
    if interval is not None:
        r["interval"] = interval
    return r


def _gate(**kw):
    base = dict(parity_streak_unbroken=True, paper_trade_count=40,
                expected_trade_range=(1, 10 ** 6), paper_shortfall_mean_bps=1.0,
                cost_dial_bps=50.0, pooled_shortfalls_bps=[1.0] * 40)
    base.update(kw)
    return t2_promotion_gate(**base)


# ---- RED plants ---------------------------------------------------------------

def test_plant_measured_slow_venue_holds_a_15m_cell_at_t2():
    rec = _record(ed.WAITS_ON_EXECUTION, measured=True)
    row = _row("15m")
    # the precondition that made this a hole: R-CL517-2's wait is MET
    assert fc.delay_wait_reason(row, rec) is None
    why = fc.horizon_wait_reason(row, rec)
    assert why and why.startswith("WAITS ON FASTER EXECUTION")
    g = _gate(horizon_wait_reason=why)
    assert not g.passed
    assert g.conditions["g_declared_horizon_rule"] is False
    assert "WAITS ON FASTER EXECUTION" in g.reason


def test_plant_fast_venue_sub_hour_bar_waits_on_finer_data():
    rec = _record(ed.HORIZON_RULE_APPLIES, p90_upper=120.0)
    why = fc.horizon_wait_reason(_row("15m"), rec)
    assert why and why.startswith("WAITING ON FINER DATA")


# ---- GREEN twins --------------------------------------------------------------

@pytest.mark.parametrize("interval", ["4h", "8h", "1d", None])
def test_twin_bars_over_an_hour_are_outside_the_rule(interval):
    rec = _record(ed.WAITS_ON_EXECUTION)
    assert fc.horizon_wait_reason(_row(interval), rec) is None


def test_twin_between_five_and_fifteen_minutes_is_judged_at_the_delay():
    rec = _record(ed.JUDGED_AT_MEASURED_DELAY, p90_upper=600.0)
    assert fc.horizon_wait_reason(_row("15m"), rec) is None
    assert fc.horizon_wait_reason(_row("1h"), rec) is None


def test_twin_fast_venue_hour_bar_is_not_sub_hour():
    rec = _record(ed.HORIZON_RULE_APPLIES, p90_upper=120.0)
    assert fc.horizon_wait_reason(_row("1h"), rec) is None


def test_gate_default_leaves_the_new_condition_met():
    g = _gate()
    assert g.passed and g.conditions["g_declared_horizon_rule"] is True


# ---- fail closed: an unread state is not a fast one ---------------------------

def test_no_record_or_no_venue_state_waits():
    assert fc.horizon_wait_reason(_row("15m"), None).startswith("WAITS ON FASTER EXECUTION")
    rec = _record(ed.WAITS_ON_EXECUTION, venue="kraken")
    assert fc.horizon_wait_reason(_row("1h"), rec).startswith("WAITS ON FASTER EXECUTION")


def test_unknown_verdict_word_waits():
    rec = _record("SOMETHING_NEW")
    assert fc.horizon_wait_reason(_row("15m"), rec).startswith("WAITS ON FASTER EXECUTION")


def test_unreadable_interval_waits():
    rec = _record(ed.JUDGED_AT_MEASURED_DELAY)
    assert "unreadable" in fc.horizon_wait_reason(_row("weekly"), rec)


def test_the_live_record_today_holds_every_sub_hour_cell():
    """The stored reading (0 orders, both venues UNMEASURED) as it stands."""
    rec = {"horizon_rule": {v: {"verdict": ed.WAITS_ON_EXECUTION} for v in ("ibkr", "kraken")},
           "summaries": {}}
    for sym in ("EURUSD.FOREX", "BTC-USD.CC", "SPY.US"):
        assert fc.horizon_wait_reason(_row("15m", sym), rec)
        assert fc.horizon_wait_reason(_row("1d", sym), rec) is None


# ---- the T2 runner passes it --------------------------------------------------

def test_t2_runner_reads_the_horizon_wait(tmp_path, monkeypatch):
    repo = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(repo / "scripts"))
    import t2_live_run as t2
    passes = tmp_path / "bg_passes.jsonl"
    passes.write_text(json.dumps({"strategy_id": "S-X", "instrument": "EURUSD.FOREX",
                                  "interval": "15m"}) + "\n", encoding="utf-8")
    (tmp_path / "data" / "live").mkdir(parents=True)
    (tmp_path / "data" / "live" / "execution_delay.json").write_text(
        json.dumps(_record(ed.WAITS_ON_EXECUTION)), encoding="utf-8")
    monkeypatch.setattr(t2, "PASSES", passes)
    monkeypatch.setattr(t2, "REPO", tmp_path)
    assert t2._horizon_wait_reason("S-X").startswith("WAITS ON FASTER EXECUTION")
    src = (repo / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "horizon_wait_reason=_horizon_wait_reason(sid)" in src
