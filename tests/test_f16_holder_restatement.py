"""F16 / CL-480 — the forward stage can SEE a restatement under a holder.

`adaptive_apex/testing/holder_restatement.py`; research note
`research/R-F16-holder-restatement.md`; gate `scripts/mc_f16_holder_restatement.py`.

The RED plants are the faults the row names (a forward bar restated under a
holder; a whole-history re-scale; a recorded signal flipped outside T0's 30);
each has a GREEN twin on the same path. On the pre-fold HEAD the module does
not exist and every plant fails at import — the gap, not a regression.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.series import fingerprint as fp                  # noqa: E402
from adaptive_apex.testing import holder_restatement as hr          # noqa: E402

D = ["2026-10-0%d" % i for i in range(1, 10)] + ["2026-10-%d" % i for i in range(10, 31)]


def _series(vals):
    return list(zip(D[:len(vals)], vals))


def _consumed(vals, start_after=D[1], trusted=None):
    s = _series(vals)
    return hr.new_consumed_rows(hr.series_key("X.US", "1d"), s, start_after=start_after,
                                trusted=trusted, consumed_on=s[-1][0], known_dates=())


# ------------------------------------------------------------- precision

def test_decimals_read_the_print_not_the_float():
    assert hr.decimals(70.1234) == 4
    assert hr.decimals(504.8) == 1
    assert hr.decimals(1196000.0) == 1
    assert hr.decimals(1e-05) == 5
    assert hr.series_decimals([70.12, 70.1, 70.1234]) == 4


def test_the_bound_is_the_rounding_of_four_prints():
    b = hr.return_tolerance((100.0, 100.0, 100.0, 100.0), 2)
    assert math.isclose(b, 4 * 0.005 / 100.0)


# ------------------------------------------------------------- plant / twin: the forward record

def test_PLANT_a_forward_bar_restated_after_consumption_is_seen():
    vals = [10.0012, 10.1034, 10.2056, 10.3078, 10.4091, 10.5023]
    rows = _consumed(vals)
    later = list(vals)
    later[3] = 10.6011                     # the vendor corrects a consumed forward bar
    out = hr.compare_consumed(rows, _series(later))
    assert [d["date"] for d in out["differs"]] == [D[3], D[4]]
    assert {d["cause"] for d in out["differs"]} == {hr.CAUSE_UNKNOWN}


def test_TWIN_a_whole_history_rescale_is_reproduced_not_diverged():
    vals = [10.0, 10.1, 10.2, 10.3, 10.4, 10.5]
    rows = _consumed(vals)
    rescaled = [round(v * 0.97, 4) for v in vals]   # a dividend re-scales the history
    out = hr.compare_consumed(rows, _series(rescaled))
    assert out["differs"] == [] and out["compared"] == len(rows)


def test_PLANT_a_dividend_applied_late_is_seen_as_a_forward_divergence():
    raw = [10.0, 10.1, 10.2, 10.1, 10.2, 10.3]      # bar 3 dropped by the dividend, unadjusted
    rows = _consumed(raw)
    adj = [v * 0.99 for v in raw[:3]] + raw[3:]     # the vendor applies it a fetch later
    out = hr.compare_consumed(rows, _series(adj))
    assert [d["date"] for d in out["differs"]] == [D[3]]


def test_a_vanished_bar_is_named_not_skipped():
    vals = [10.0, 10.1, 10.2, 10.3, 10.4]
    rows = _consumed(vals)
    gone = [p for p in _series(vals) if p[0] != D[3]]
    out = hr.compare_consumed(rows, gone)
    assert D[3] in out["vanished"] and D[4] in out["vanished"]


def test_the_cause_comes_from_the_trusted_flag_recorded_at_consumption():
    # printed at 4 decimals: at 1 decimal the rounding bound (0.02) honestly
    # swallows a 2% move, which is the bound working, not a miss
    vals = [10.0012, 10.1034, 10.2056, 10.3078]
    s = _series(vals)
    rows = hr.new_consumed_rows("k", s, start_after=D[1], trusted=len(s) - 1,
                                consumed_on=D[3], known_dates=())
    assert [r["trusted"] for r in rows] == [True, False]
    final = _series([10.0012, 10.1034, 10.2056, 10.5091])   # the provisional bar settled elsewhere
    out = hr.compare_consumed(rows, final)
    assert [(d["date"], d["cause"]) for d in out["differs"]] == [(D[3], hr.INCOMPLETE)]


def test_a_known_date_is_never_recorded_twice():
    s = _series([10.0, 10.1, 10.2, 10.3])
    idx = {}
    path = REPO / "nonexistent-never-written"
    first = hr.new_consumed_rows("k", s, start_after=D[0], trusted=None,
                                 consumed_on=D[3], known_dates=idx.get("k", ()))
    again = hr.new_consumed_rows("k", s, start_after=D[0], trusted=None,
                                 consumed_on=D[3],
                                 known_dates={r["date"] for r in first})
    assert len(first) == 3 and again == [] and not path.exists()


def test_record_consumed_appends_once_and_updates_the_index(tmp_path):
    path = tmp_path / "consumed.jsonl"
    idx = hr.consumed_index(path)
    s = _series([10.0, 10.1, 10.2])
    assert hr.record_consumed(path, idx, "k", s, start_after=D[0], trusted=3,
                              consumed_on=D[2]) == 2
    assert hr.record_consumed(path, idx, "k", s, start_after=D[0], trusted=3,
                              consumed_on=D[2]) == 0
    assert hr.consumed_index(path) == {"k": {D[1], D[2]}}


# ------------------------------------------------------------- plant / twin: recorded signals

def test_PLANT_a_flip_outside_the_last_30_recorded_is_seen():
    prior = {D[i]: 1 for i in range(30)}
    prior["2026-09-11"] = 0                          # recorded long ago
    sig = dict(prior)
    sig["2026-09-11"] = 1                            # today's bytes say otherwise
    window = sorted(prior)[-30:]
    assert hr.recorded_flips(prior, sig, window) == []          # what T0 sees
    assert [f["date"] for f in hr.recorded_flips(prior, sig)] == ["2026-09-11"]


def test_TWIN_unchanged_signals_read_no_flip():
    prior = {d: i % 2 for i, d in enumerate(D)}
    assert hr.recorded_flips(prior, dict(prior)) == []


# ------------------------------------------------------------- the anchor

def _vint(fetched, observed, last, vendor="EODHD", file="X_US_daily.csv", digest="aa"):
    rec = fp.fingerprint_text("date,value\n2026-01-02,1.0").as_record()
    return {**rec, "digest": digest, "file": file, "vendor": vendor,
            "fetched_on": fetched, "observed_at": observed, "last": last}


def test_anchor_bases_in_order_and_the_judged_identity_stays_unrecorded():
    v = [_vint("2026-10-16", "2026-10-16T19:00:00+00:00", "2026-10-15", digest="a1"),
         _vint("2026-10-29", "2026-10-29T03:00:00+00:00", "2026-10-28", digest="a2")]
    kw = dict(vendor="EODHD", file="X_US_daily.csv", run_on="2026-11-02")
    a = hr.anchor_for(None, v, judged_on="2026-09-18", admitted_on="2026-09-18", **kw)
    assert a["basis"] == "EARLIEST_RECORDED" and a["digest"] == "a1"
    a = hr.anchor_for(None, v, judged_on="2026-10-29", admitted_on="2026-10-29", **kw)
    assert a["basis"] == "VINTAGE_AT_JUDGEMENT" and a["digest"] == "a2"
    judged = {"data": {"source": {"digest": "a2", "fetched_on": "2026-10-29"}}}
    a = hr.anchor_for(judged, v, judged_on="2026-10-29", **kw)
    assert a["basis"] == "JUDGED" and a["record"]["digest"] == "a2"
    rd = hr.reading(holder="H", instrument="X.US", admitted_on="2026-09-18",
                    anchor=hr.anchor_for(None, v, judged_on=None, admitted_on="2026-09-18", **kw),
                    change=None, flips=[], forward={"compared": 0}, run_on="2026-11-02")
    assert rd["judged_identity"] == "UNRECORDED"


def test_PLANT_planted_and_presample_rows_never_anchor():
    kw = dict(vendor="EODHD", file="X_US_daily.csv", run_on="2026-11-02",
              judged_on=None, admitted_on="2026-09-18")
    future = _vint("2026-12-01", "2026-12-01T00:00:00+00:00", "2026-07-02", digest="p1")
    other_vendor = _vint("2026-10-16", "2026-10-16T01:00:00+00:00", "2026-10-15",
                         vendor="eodhd-intraday-1m", digest="p2")
    presample = _vint("2026-10-16", None, "1989-12-29", digest="p3")
    early_block = _vint("2026-10-16", "2026-10-16T02:00:00+00:00", "1989-12-29", digest="p4")
    real = _vint("2026-10-16", "2026-10-16T19:00:00+00:00", "2026-10-15", digest="r1")
    a = hr.anchor_for(None, [future, other_vendor, presample, early_block, real], **kw)
    assert a["digest"] == "r1"
    assert hr.anchor_for(None, [future, other_vendor, presample, early_block], **kw) is None


def test_a_history_change_is_located_from_the_anchor_alone():
    old = "date,value\n2024-01-02,1.0\n2025-01-02,2.0\n2026-01-02,3.0"
    new = "date,value\n2024-01-02,0.9\n2025-01-02,1.8\n2026-01-02,3.0\n2026-01-03,3.1"
    anchor = {"basis": "EARLIEST_RECORDED", "record": fp.fingerprint_text(old).as_record()}
    ch = hr.history_change(anchor, fp.csv_body_lines(new))
    assert ch["kind"] == "BACK_ADJUSTED" and ch["changed_years"] == ["2024", "2025"]


# ------------------------------------------------------------- the reading

def test_the_reading_says_what_its_forward_half_stood_on():
    rd = hr.reading(holder="H", instrument="X", admitted_on="2026-09-18",
                    anchor={"basis": "EARLIEST_RECORDED", "on": "2026-10-16",
                            "digest": "a1", "record": {"digest": "a1"}},
                    change={"kind": "BACK_ADJUSTED", "changed_years": ["2001"]},
                    flips=[], forward={"compared": 0}, run_on="2026-11-02")
    assert rd["verdict"] == hr.REPRODUCED
    assert "UNMEASURED" in rd["forward"]["basis"] and "UNMEASURED" in rd["why"]
    assert rd["history"]["reaches_before_admission"] is True
    assert rd["decides"].startswith("nothing")


def test_verdicts_and_the_key_ignore_only_the_run_day():
    common = dict(holder="H", instrument="X", admitted_on="2026-09-18", anchor=None,
                  change=None, flips=[{"date": "2026-10-01", "recorded": 1, "recomputed": 0}],
                  forward={"compared": 0})
    a = hr.reading(run_on="2026-11-02", **common)
    b = hr.reading(run_on="2026-11-03", **common)
    assert a["verdict"] == hr.DIVERGED and a["reading_key"] == b["reading_key"]
    assert hr.fold([a, b])[hr.DIVERGED] == 2


# ------------------------------------------------------------- wiring, pinned by source

def test_the_t1_runner_records_what_it_consumes_and_never_lets_it_stop_a_step():
    src = (REPO / "scripts" / "t1_paper_run.py").read_text(encoding="utf-8")
    # CL-482 (2026-11-03): the record is now fed `fs`, forward_series'
    # consumable view (the kept bars), still before the step and guarded.
    call = src.index("_record_consumed(inst, interval, spec, fs")
    assert call < src.index("r = _step(STATE, TELEMETRY")
    helper = src[src.index("def _record_consumed"):]
    assert "except Exception" in helper[:2500]


def test_the_tester_cycle_takes_the_reading_guarded():
    src = (REPO / "scripts" / "loop_tester.py").read_text(encoding="utf-8")
    i = src.index("holder_restatement import measure")
    assert 'row["holder_restatement"]' in src[i:i + 600]
    assert "except Exception" in src[i:i + 600]


def test_t0s_verdict_window_is_untouched_by_this_fold():
    # F16 left the window at 30; R-CL490-2 (addendum 1052) moved the VERDICT
    # to every recorded signal and kept the value, in force for the revert.
    from adaptive_apex.testing import t0_parity
    assert t0_parity.REVISION_WINDOW == 30
    assert t0_parity.VERDICT_SCOPE == "every_recorded"


# ------------------------------------------------------------- the gate

def test_the_gate_declares_r24():
    sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    decl = r24.read_r24(str(REPO / "scripts" / "mc_f16_holder_restatement.py"))
    assert r24.conforms(decl) == []


def test_the_gate_reads_green_on_a_small_run(tmp_path):
    import scripts.mc_f16_holder_restatement as g
    res = g.run_seed(16, 3)
    inv = g.invariants(res)
    assert inv["I2"] and inv["I4"], res["rates"]
    assert res["rates"]["a3_fpr"] == 0.0
