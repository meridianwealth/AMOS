"""F03 `DATA-GATE-GATES-NOTHING` (CL-39, CL-40, CL-41, CL-54) — station 1
gates, through checks whose authority carries the ruled evidence.

Unit tests on planted inputs; the estate-wide measurement is
`scripts/mc_f03_data_gate.py`, artifact `artifacts/f03_data_gate_2026-10-12/`.
"""

from __future__ import annotations

import json
import math
import os

import pytest

from adaptive_apex.research import creation_gate as cg
from adaptive_apex.research import data_defects as dd
from adaptive_apex.research import data_gaps as gaps
from adaptive_apex.research import data_gate as dg
from adaptive_apex.research import gate_authority as ga
from adaptive_apex.research import remedy_routes as rr
from adaptive_apex.research import required_depth as rdp
from adaptive_apex.research import screening_stage as ss
from adaptive_apex.series import seam_repair as sr

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _series(n=1200, seed=3):
    import random
    rng = random.Random(seed)
    p, out = 100.0, []
    from datetime import date, timedelta
    d0 = date(2018, 1, 1)
    for i in range(n):
        p *= math.exp(rng.gauss(0.0, 0.01))
        out.append(((d0 + timedelta(days=i)).isoformat(), p))
    return out


def _registry():
    return ga.load(REPO)


# --------------------------------------------------------------- authority
def test_the_shipped_registry_loads_and_names_every_check_the_gate_asks():
    reg = _registry()
    for name in ("splice_seam", "identity", "stale_age_days", "stale_missing_bars",
                 "frozen_feed", "quantised", "interior_gap", "phase", "bad_print",
                 "history_floor", "fields_required", "variant_cap", "depth_park"):
        assert reg.spec(name).basis.strip()


def test_a_gating_check_without_its_evidence_reads_shadow():
    text = """registered_on: "2026-10-12"
checks:
  x:
    kind: DEFECT
    line: 1
    state: GATING
    basis: a
    evidence: {plants: p, clean_false_alarms: 0, registered: r}
"""
    reg = ga.load(text=text)
    state, why = reg.spec("x").state_at("1d")
    assert state == ga.SHADOW and "passes_adjudicated" in why


def test_a_nonzero_clean_false_alarm_count_cannot_gate():
    text = """registered_on: "2026-10-12"
checks:
  x:
    kind: DEFECT
    line: 1
    state: GATING
    basis: a
    evidence: {plants: p, clean_false_alarms: 2, passes_adjudicated: q, registered: r}
"""
    assert ga.load(text=text).spec("x").state_at("1d")[0] == ga.SHADOW


def test_an_unregistered_check_is_a_misuse_never_a_default():
    with pytest.raises(ga.GateAuthorityMisuse):
        _registry().spec("not_a_check")


def test_daily_evidence_does_not_gate_a_fifteen_minute_series():
    state, why = _registry().spec("frozen_feed").state_at("15m")
    assert state == ga.SHADOW and "15m" in why


def test_the_bad_print_rule_stays_shadow_by_ruling():
    assert _registry().spec("bad_print").state_at("1d")[0] == ga.SHADOW


# ---------------------------------------------------------------- defects
def test_the_sentinel_reads_the_shared_seam_and_identity_bounds():
    from adaptive_apex.prospecting import sentinel
    assert sentinel.SPLICE_LOG_RETURN is dd.SEAM_LOG_RETURN or \
        sentinel.SPLICE_LOG_RETURN == dd.SEAM_LOG_RETURN == 3.0
    assert sentinel.IDENTITY_MAX_RATIO == dd.IDENTITY_MAX_RATIO == 3.0


def test_a_x1000_seam_refuses_and_its_clean_twin_passes():
    s = _series()
    seamed = [(d, p * 1000 if i < 400 else p) for i, (d, p) in enumerate(s)]
    reg = _registry()
    kw = dict(instrument="X", symbol="X", interval="1d", window_bars=504,
              interval_seconds=86400, registry=reg)
    assert dg.decide(dated_closes=seamed, **kw).refused_by.check == "splice_seam"
    assert not dg.decide(dated_closes=s, **kw).refused


def test_a_frozen_tail_refuses_at_daily_and_only_records_intraday():
    s = _series()
    frozen = s[:-12] + [(d, s[-13][1]) for d, _ in s[-12:]]
    reg = _registry()
    kw = dict(instrument="X", symbol="X", window_bars=504, registry=reg,
              dated_closes=frozen)
    assert dg.decide(interval="1d", interval_seconds=86400, **kw
                     ).refused_by.check == "frozen_feed"
    d15 = dg.decide(interval="15m", interval_seconds=900, **kw)
    assert not d15.refused and any(f.check == "frozen_feed" for f in d15.would_refuse)


def test_an_unmeasured_identity_is_named_never_a_pass():
    r = dd.identity(10.0, None)
    assert r.value is None and "no venue reference" in r.why


def test_a_fail_screened_instrument_is_refused_at_creation():
    reg = _registry()
    scr = ss.Screening("X", ss.FAIL, "register", "riba")
    d = dg.decide(instrument="X", symbol="X", interval="1d", dated_closes=_series(),
                  window_bars=504, interval_seconds=86400, registry=reg,
                  screening=scr)
    assert d.refused_by.check == "screening"


# --------------------------------------------------------------- screening
@pytest.mark.parametrize("text,status", [
    ("PASS-ratified-spot-conditions", ss.PASS),
    ("FAIL-as-fund", ss.FAIL),
    ("screening board: NEEDS_LOOKTHROUGH (fund)", ss.NEEDS_LOOKTHROUGH),
    ("admitted pending review — NO FUNCTION SCREEN HAS RUN", ss.UNREVIEWED_ADMITTED),
    ("", ss.NO_RECORD),
])
def test_the_universe_screening_string_classifies_per_the_ruled_table(text, status):
    assert ss.classify_string(text) == status


def test_the_register_wins_over_the_universe_string_and_is_never_written(tmp_path):
    reg = tmp_path / "r.jsonl"
    reg.write_text(json.dumps({"instrument": "ABC", "verdict": "FAIL",
                               "basis": "riba"}) + "\n", encoding="utf-8")
    before = reg.read_bytes()
    got = ss.resolve("ABC.US", {"screening": "PASS-business+index"},
                     register=ss.read_register(str(reg)))
    assert got.status == ss.FAIL and got.source == "register"
    assert reg.read_bytes() == before


def test_unscreened_creates_but_waits_on_screening_at_testing():
    s = ss.Screening("X", ss.UNREVIEWED_ADMITTED, "universe", "")
    assert s.creation_allowed and s.testing_held and not s.testing_allowed
    assert s.as_dict()["testing"] == ss.WAITING_ON_SCREENING
    assert "compliance claim" in s.as_dict()["wording"]


# ------------------------------------------------------------------ routes
@pytest.mark.parametrize("gap", [rr.HISTORY, rr.DEPTH, rr.VARIANT_CAP])
def test_the_bar_size_route_is_never_offered_for_a_calendar_gap(gap):
    steps = {s.route: s.state for s in rr.walk(gap).steps}
    assert steps[rr.ROUTE_REBAR] == rr.NOT_APPLICABLE


@pytest.mark.parametrize("gap", [rr.DEFECT_REPAIRABLE, rr.DEFECT_REFETCH])
def test_a_defect_is_never_pooled_or_rebarred_and_routes_to_repair(gap):
    w = rr.walk(gap)
    steps = {s.route: s.state for s in w.steps}
    assert steps[rr.ROUTE_POOL] == steps[rr.ROUTE_REBAR] == rr.NOT_APPLICABLE
    assert w.steps[0].route == rr.ROUTE_REPAIR
    assert "sidecar" in w.knock_again


def test_every_walk_ends_at_an_executable_route():
    for g in rr.GAP_CLASSES:
        assert rr.walk(g).taken.state == rr.EXECUTABLE


# ------------------------------------------------------------------ repair
def test_a_record_the_data_confirm_repairs_exactly():
    s = _series()
    planted = [(d, p * 100 if i < 500 else p) for i, (d, p) in enumerate(s)]
    rec = sr.Record("X", s[500][0], "2026-10-12", 0.01, "swap", "plant", "E")
    res = sr.repair("X", planted, records=[rec])
    assert res.verdict == sr.REPAIRED
    assert max(abs(a[1] / b[1] - 1) for a, b in zip(res.series, s)) < 1e-9


def test_a_record_five_bars_off_is_refused_never_applied_at_its_date():
    s = _series()
    planted = [(d, p * 100 if i < 500 else p) for i, (d, p) in enumerate(s)]
    rec = sr.Record("X", s[505][0], "2026-10-12", 0.01, "swap", "plant", "E")
    res = sr.repair("X", planted, records=[rec])
    assert res.verdict == sr.REFUSED_UNEXPLAINED
    assert any("disagrees with data" in n for n in res.notes)


def test_a_seam_with_no_record_is_refused_for_a_refetch():
    s = _series()
    planted = [(d, p * 1000 if i < 300 else p) for i, (d, p) in enumerate(s)]
    res = sr.repair("X", planted)
    assert res.verdict == sr.REFUSED_UNEXPLAINED and res.series is None


def test_a_quantised_pre_seam_segment_is_refused_for_resolution():
    s = _series()
    planted = [(d, round(p * 1000, -4) if i < 600 else p) for i, (d, p) in enumerate(s)]
    rec = sr.Record("X", s[600][0], "2026-10-12", 0.001, "x", "plant", "E")
    res = sr.repair("X", planted, records=[rec])
    assert res.verdict == sr.REFUSED_RESOLUTION


def test_step_one_only_watches_and_never_alters_a_print():
    s = _series()
    planted = [(d, p * 1.6 if i == 700 else p) for i, (d, p) in enumerate(s)]
    from adaptive_apex.research.outlier_policy import load_policy
    res = sr.repair("X", planted, policy=load_policy(REPO))
    assert res.verdict == sr.CLEAN
    assert res.series[700][1] == planted[700][1]


def test_the_shipped_records_carry_both_dates_and_a_source():
    recs = sr.load_records(REPO)
    assert recs and all(r.effective_date and r.recorded_at and r.source and r.grade
                        for v in recs.values() for r in v)


# ------------------------------------------------------------------- depth
def test_minbtl_reproduces_the_paper_and_the_ruled_figures():
    assert rdp.minbtl_cap(5.0, 1.0) == 45
    assert (rdp.minbtl_cap(5.0, 0.75), rdp.minbtl_cap(15.0, 0.75)) == (12, 308)
    assert round(rdp.PARK_SPAN_YEARS, 2) == 4.81
    assert round(rdp.FRESH_BLOCK_YEARS, 2) == 2.71


def test_a_reask_is_not_a_new_variant_but_a_new_cell_over_the_cap_parks():
    reg = _registry()
    depth = rdp.assess(span=6.0, spent=10_000)
    new = dg.cell_findings(registry=reg, interval="1d", family="ma_cross",
                           fields_available=("close",), depth=depth)
    old = dg.cell_findings(registry=reg, interval="1d", family="ma_cross",
                           fields_available=("close",), depth=depth,
                           already_tried=True)
    assert next(f for f in new if f.check == "variant_cap").breach
    assert not next(f for f in old if f.check == "variant_cap").breach


def test_a_short_span_parks_on_the_door_power_line():
    d = rdp.assess(span=3.0, spent=0)
    assert d.park_power and not rdp.assess(span=6.0, spent=0).park_power


def test_variants_count_distinct_cells_and_only_allowed_retries():
    prog = [{"cell": "A|x", "outcome": "judged"}, {"cell": "A|x|2026-01-01", "outcome": "judged"},
            {"cell": "A|y|@1h", "outcome": "screen: no"},
            {"cell": "A|z", "outcome": "gate: 10 bars < 504"}]
    fails = [{"instrument": "A", "holdout_discipline": {"decision": "RETRY_ALLOWED"}},
             {"instrument": "A", "holdout_discipline": {"decision": "FAIL_OF_RECORD_STANDS"}}]
    assert rdp.variants_spent(prog, fails)["A"] == 3


def _near_row(doors=None, kc4=True):
    return {"instrument": "N", "family": "stoch_rsi", "interval": "1d",
            "strategy_id": "S-N", "kc4_pass": kc4,
            "g1_doors": doors or {"sample_sufficiency": "FAILED", "cost": "PASSED"},
            "g1_door_values": {"sample_sufficiency": {
                "value": 400, "threshold": 800, "state": "MEASURED",
                "reason": "MinTRL 800"}}}


def test_a_near_miss_is_tier_one_unless_screened_fail():
    assert rdp.tier(_near_row(), "PASS") == rdp.TIER_1
    assert rdp.tier(_near_row(), "FAIL") == rdp.TIER_2


def test_a_door_that_could_not_evaluate_is_not_a_pass_for_the_near_miss():
    row = _near_row({"sample_sufficiency": "FAILED", "cost": "CANNOT_EVALUATE"})
    assert rdp.near_miss(row) is None


# -------------------------------------------------------------------- gaps
def _park(i, kind=gaps.MORE_HISTORY, gap=rr.HISTORY):
    return gaps.Park(cell=f"C{i}", instrument=f"I{i}", interval="1d", family=None,
                     check="history_floor", gap=gap, kind=kind,
                     measured="10 bars < 504", shortfall=494.0,
                     shortfall_unit="bars", route=rr.walk(gap).as_dict(),
                     run_on="2026-10-12")


def test_many_cells_on_one_missing_input_are_one_item(tmp_path):
    L = gaps.Ledger(str(tmp_path / "p.jsonl"))
    for i in range(7):
        L.park(_park(i))
    st = gaps.fold(parks=L.state, items={}, as_of="2026-10-12")
    assert list(st["kinds"]) == [gaps.MORE_HISTORY]
    assert st["kinds"][gaps.MORE_HISTORY]["cells_parked"] == 7
    assert st["owed"] == [gaps.MORE_HISTORY]


def test_a_park_is_appended_once_and_an_unpark_leaves_the_fold(tmp_path):
    p = tmp_path / "p.jsonl"
    L = gaps.Ledger(str(p))
    assert L.park(_park(1)) and not L.park(_park(1))
    assert L.clear(cell="C1", check="history_floor", run_on="2026-10-13")
    assert len(p.read_text(encoding="utf-8").splitlines()) == 2
    st = gaps.fold(parks=gaps.current(str(p)), items={}, as_of="2026-10-13")
    assert st["kinds"] == {}


def test_an_item_with_its_open_item_id_is_not_owed(tmp_path):
    L = gaps.Ledger(str(tmp_path / "p.jsonl"))
    L.park(_park(1))
    st = gaps.fold(parks=L.state, items={gaps.MORE_HISTORY: {"open_item": "CL-999"}},
                   as_of="2026-10-12")
    assert st["owed"] == [] and st["kinds"][gaps.MORE_HISTORY]["open_item"] == "CL-999"


def test_the_fold_states_the_four_things_the_ruling_names(tmp_path):
    L = gaps.Ledger(str(tmp_path / "p.jsonl"))
    L.park(_park(1))
    k = gaps.fold(parks=L.state, failure_rows=[_near_row()], items={},
                  as_of="2026-10-12")["kinds"][gaps.MORE_HISTORY]
    for key in ("missing", "where_from", "unblocks_ranked", "rejudgement"):
        assert k[key]
    assert k["tier_1"] == 1 and "every look is a counted trial" in k["rejudgement"]


def test_a_volume_reading_family_on_a_close_only_series_waits_on_a_field():
    reg = _registry()
    f = dg.cell_findings(registry=reg, interval="1d", family="volume_spike",
                         fields_available=("close",))
    hit = next(x for x in f if x.check == "fields_required")
    assert hit.breach and hit.state == ga.GATING and hit.gap == rr.FIELD
    assert gaps.kind_for(rr.FIELD, field="volume") == gaps.FIELD_VOLUME


# ------------------------------------------------------------ hand-off key
def test_the_handoff_reader_resolves_a_vendor_keyed_record():
    from adaptive_apex.prospecting.handoff import gate_finding
    recs = {"ABC.US@1d@eodhd": {"ready": True, "waivers": []}}
    assert gate_finding(recs, "ABC.US", "1d") == "gate: ready"
    two = {"ABC.US@1d@a": {"ready": True}, "ABC.US@1d@b": {"ready": False}}
    assert dg.record_key("ABC.US", "1d", two) is None


# ------------------------------------------------------- the loop's door
def test_the_loop_entry_points_never_raise():
    bad = cg.gate_instrument(run_on="2026-10-12", iv_key="X", symbol="X", spec=None,
                             research_only=False, interval="1d", series=[],
                             window_bars=504, interval_seconds=86400,
                             reference_price=None, age_days=None, data_file=None,
                             launch_date=None, root="/nonexistent-root-f03")
    assert bad.error
    assert cg.gate_cell(run_on="x", gate=None, cell="c", symbol="s", effect="e",
                        family="f", interval="1d") is None


def test_a_continuous_cell_park_is_keyed_without_its_data_date():
    assert cg._cell_base("AMD.US|trend|@1h|2026-10-12") == "AMD.US|trend|@1h"
    assert cg._cell_base("AMD.US|trend") == "AMD.US|trend"
