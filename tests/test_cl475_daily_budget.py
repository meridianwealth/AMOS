"""R-CL475-1 (ledger addendum 1024; CL-475, CL-488): the daily budget and the
removal of the preparation waste. Gate: scripts/mc_cl475_daily_budget.py."""

import json
import re
from pathlib import Path

from adaptive_apex.prospecting.handoff import gate_finding
from adaptive_apex.research import hunt_allocation as ha
from adaptive_apex.research import sweep_preparation as swp

REPO = Path(__file__).resolve().parents[1]
TABLE = {"equity@1d": 563, "crypto@1d": 556, "forex@1d": 157, "crypto@15m": 556}


def test_day_budget_is_the_daily_arms_capacity_from_the_arm_table():
    b, basis = ha.day_budget(TABLE, n_effects=22)
    assert b == round((563 + 556 + 157) * 22 / 21)
    assert "crypto@15m" not in basis and "R-CL475-1" in basis and "/ 21" in basis


def test_day_budget_reads_zero_with_no_daily_arm_and_says_so():
    b, basis = ha.day_budget({"crypto@1h": 10}, n_effects=22)
    assert b == 0 and "no daily arm" in basis


def test_day_budget_ignores_throughput():
    rows = [{"cell": f"S{i}.US|trend|2026-11-01", "outcome": "x"} for i in range(900)]
    p1 = ha.build_plan(progress_rows=[], cells_by_arm=TABLE, n_effects=22, tick_ordinal=0,
                       on="2026-11-02", phase="2026-Q4", density_gate=(True, ""),
                       quota=([], {}), day={"budget": ha.day_budget(TABLE, n_effects=22)[0],
                                            "spent": {}})
    p2 = ha.build_plan(progress_rows=rows, cells_by_arm=TABLE, n_effects=22, tick_ordinal=0,
                       on="2026-11-02", phase="2026-Q4", density_gate=(True, ""),
                       quota=([], {}), day={"budget": ha.day_budget(TABLE, n_effects=22)[0],
                                            "spent": {}})
    assert p1["budget_day"]["budget"] == p2["budget_day"]["budget"] == 1337


def test_a_sweep_spends_only_what_the_day_has_left():
    p = ha.build_plan(progress_rows=[], cells_by_arm=TABLE, n_effects=22, tick_ordinal=0,
                      on="2026-11-02", phase="2026-Q4", density_gate=(True, ""),
                      quota=([], {}), day={"budget": 1337, "spent": {"equity@1d": 500,
                                                                    "crypto@15m": 800}})
    assert p["budget_per_sweep"] == 37
    assert sum(v["cells"] for v in p["arms"].values()) <= 37 + len(p["arms"])
    assert p["budget_day"]["spent_before"] == 1300 and p["budget_day"]["remaining"] == 37


def test_an_arm_never_exceeds_its_capacity_left_today():
    cap = ha.capacity_per_arm(TABLE, n_effects=22)["forex@1d"]
    p = ha.build_plan(progress_rows=[], cells_by_arm=TABLE, n_effects=22, tick_ordinal=0,
                      on="2026-11-02", phase="2026-Q4", density_gate=(True, ""),
                      quota=([], {}), day={"budget": 1337,
                                           "spent": {"forex@1d": int(cap) - 3}})
    assert p["arms"]["forex@1d"]["cells"] <= 4


def test_spent_on_day_counts_charged_rows_from_the_first_plan_of_the_day():
    rows = [{"cell": "OLD.US|trend|2026-10-31", "outcome": "x"}]
    plans = [{"kind": "plan", "run_on": "2026-11-01", "progress_rows_at_start": 0},
             {"kind": "plan", "run_on": "2026-11-02", "progress_rows_at_start": 1}]
    rows += [{"cell": "A.US|trend|2026-11-01", "outcome": "toll gate"},
             {"cell": "A.US|carry|2026-11-01", "outcome": "seeded: legacy"},
             {"cell": "B.CC|trend|@1h|2026-11-01", "outcome": "toll gate"},
             {"cell": "C.US@1d@eodhd", "outcome": "gate: stale"}]
    spent, basis = ha.spent_on_day(rows, plans, on="2026-11-02")
    assert spent == {"equity@1d": 1, "crypto@1h": 1} and "row 1" in basis


def test_spent_on_day_falls_back_to_sweep_end_rows_and_says_so():
    plans = [{"kind": "plan", "run_on": "2026-11-02"},
             {"kind": "sweep_end", "run_on": "2026-11-02", "run_by_arm": {"equity@1d": 7}}]
    spent, basis = ha.spent_on_day([], plans, on="2026-11-02")
    assert spent == {"equity@1d": 7} and "died is not counted" in basis


def test_should_prepare_cases():
    cap, run = {"crypto@1h": 1, "equity@1d": 0}, {"crypto@1h": 1, "equity@1d": 5}
    assert swp.should_prepare(interval="1d", arm="equity@1d", run_by_arm=run,
                              cap_by_arm=cap, quota_ok=False)[0]
    assert not swp.should_prepare(interval="1h", arm="crypto@1h", run_by_arm=run,
                                  cap_by_arm=cap, quota_ok=False)[0]
    assert swp.should_prepare(interval="1h", arm="crypto@1h", run_by_arm=run,
                              cap_by_arm=cap, quota_ok=True)[0]
    assert swp.should_prepare(interval="1h", arm="crypto@1h", run_by_arm={},
                              cap_by_arm=cap, quota_ok=False)[0]
    assert swp.should_prepare(interval="1h", arm="crypto@1h", run_by_arm=run,
                              cap_by_arm={}, quota_ok=False)[0]


def test_quota_candidate_follows_the_pipelines_member_rule():
    pend = {("trend", "b1")}
    assert swp.quota_candidate("A", bucket_of={"A": "b1"}, quota_pending=pend, quota_member={})
    assert not swp.quota_candidate("A", bucket_of={"A": "b1"}, quota_pending=pend,
                                   quota_member={("trend", "b1"): "B"})
    assert not swp.quota_candidate("A", bucket_of={"A": "b2"}, quota_pending=pend, quota_member={})


def test_the_hand_off_reads_a_carried_record_after_a_restart():
    """The first plant's unit form: a record measured before a restart and not
    re-measured is still read by the hand-off, with its own day."""
    prev = {"run_on": "2026-11-01", "records": {"X.CC@1h@binance": {"ready": True}}}
    records = {}                                   # a new process
    swp.carry_in(records, prev)
    records["Y.CC@1d@eodhd"] = {"ready": False, "hard_fails": ["stale"]}
    swp.stamp_out(records, "2026-11-02")
    out = json.loads(json.dumps({"run_on": "2026-11-02", "records": records}))["records"]
    assert gate_finding(out, "X.CC", "1h") == "gate: ready"
    assert out["X.CC@1h@binance"]["gated_on"] == "2026-11-01"
    assert out["Y.CC@1d@eodhd"]["gated_on"] == "2026-11-02"
    assert gate_finding(out, "Y.CC", "1d").startswith("gate: not-ready")


def test_a_remeasured_record_loses_its_carried_flag():
    records = {"X@1h@v": {"ready": True}}
    swp.carry_in(records, None)
    assert records["X@1h@v"]["carried"]
    records["X@1h@v"] = {"ready": False}          # prepare_instrument writes a new dict
    swp.stamp_out(records, "2026-11-03")
    assert "carried" not in records["X@1h@v"] and records["X@1h@v"]["gated_on"] == "2026-11-03"


def test_the_loop_asks_the_skip_before_preparing_and_carries_the_gate_file():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    main = src[src.index("def main()"):src.index("def prepare_instrument(")]
    assert main.index("_swp.should_prepare(") < main.index("cell_ctx = prepare_instrument(")
    assert "_swp.carry_in(_GATE_RECORDS" in main
    assert re.search(r"_swp\.stamp_out\(_GATE_RECORDS, run_on\)", main)
    assert "not_prepared_by_arm" in main
    assert "day=_day" in src[src.index("def hunt_plan("):src.index("def _fade_report(")]


def test_budget_mode_is_daily():
    assert ha.BUDGET_MODE == "daily"
