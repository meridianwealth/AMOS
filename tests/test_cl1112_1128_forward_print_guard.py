"""F18 / CL-1112, CL-1128, R-CL1112-1 (session A14, 2026-12-14): the forward print guard on the paper
step and the S1-1 screen. Plants (the fault) and twins (same path, healthy). Research:
research/R-CL1112-1128-forward-print-guard.md; gate scripts/mc_cl1112_forward_print_guard.py."""
from __future__ import annotations

import importlib.util
import json
import math
import os
import shutil
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research.outlier_policy import load_policy  # noqa: E402
from adaptive_apex.series import print_repair as PR  # noqa: E402

POLICY = load_policy(str(ROOT))


def _series(n=80, start="2026-01-01"):
    """A calm daily series, dated consecutively, with dispersion (no flat MAD)."""
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out, lp = [], math.log(100.0)
    for i in range(n):
        lp += 0.004 * math.sin(i * 1.7) + 0.002 * math.cos(i * 0.9)
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), round(math.exp(lp), 6)))
    return out


def _with(series, i, factor):
    s = list(series)
    s[i] = (s[i][0], s[i][1] * factor)
    return s


def _load_gate():
    spec = importlib.util.spec_from_file_location(
        "mc_cl1112_gate", ROOT / "scripts" / "mc_cl1112_forward_print_guard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- figures are the owners'

def test_gate_figures_equal_the_owners():
    g = _load_gate()
    rule = POLICY["data_errors"]["rule"]
    assert (g.K, g.HW, g.MS, g.GT) == (float(rule["k"]), int(rule["half_window"]),
                                       int(rule["min_side"]), float(rule["granularity_ticks"]))
    assert g.REFUTE == PR.REFUTE
    from adaptive_apex.runtime import data_integrity as DI
    sysy = yaml.safe_load((ROOT / "config" / "system.yaml").read_text(encoding="utf-8"))
    assert g.SIG == float(sysy["gates"]["data_integrity"]["outlier_sigma"])
    assert (g.LWIN, g.LMIN) == (DI.WINDOW, DI.MIN_OBSERVATIONS)


# ---------------------------------------------------------------- the forward rule (CL-1112)

def test_plant_a_refuted_print_on_the_newest_bar_is_stepped_at_the_previous_close():
    s = _with(_series(), 79, 1.30)
    h1 = {s[79][0]: 0.001}                                   # the 1h record: no such move
    out, rd = PR.quarantine_forward(s, POLICY, h1, after="2026-02-01")
    assert out[79][1] == s[78][1]
    assert rd["state"] == PR.QUARANTINED
    q = rd["quarantined"][0]
    assert q["original"] == s[79][1] and q["why"] == "the 1h record refutes the move"


def test_plant_an_unread_print_is_quarantined_not_booked():
    s = _with(_series(), 79, 0.80)
    out, rd = PR.quarantine_forward(s, POLICY, {}, after="2026-02-01")
    assert out[79][1] == s[78][1]
    assert rd["quarantined"][0]["why"] == "no 1h reading that day"


def test_twin_a_real_move_the_1h_record_confirms_is_stepped_as_served():
    s = _with(_series(), 79, 1.30)
    h1 = {s[79][0]: math.log(1.29)}
    out, rd = PR.quarantine_forward(s, POLICY, h1, after="2026-02-01")
    assert out == s
    assert rd["state"] == PR.WATCHED and rd["passed"][0]["why"] == "the 1h record shows the move"


def test_twin_a_clean_series_is_untouched():
    s = _series()
    out, rd = PR.quarantine_forward(s, POLICY, {}, after="2026-02-01")
    assert out == s and rd["state"] == PR.CLEAN


def test_one_bar_cap_a_level_shift_is_booked_from_its_second_bar():
    s = _series()
    s = s[:70] + [(d, p * 1.4) for d, p in s[70:]]          # a persisting level, 1h unread
    out, rd = PR.quarantine_forward(s, POLICY, {}, after="2026-02-01")
    assert out[70][1] == s[69][1]                           # day one: quarantined
    assert out[71:] == s[71:]                               # never again
    assert len(rd["quarantined"]) == 1


def test_bars_on_or_before_admission_are_never_touched():
    s = _with(_series(), 40, 1.30)
    out, rd = PR.quarantine_forward(s, POLICY, {}, after=s[40][0])
    assert out == s and not rd.get("quarantined")


def test_paper_runner_steps_the_guarded_series():
    spec = importlib.util.spec_from_file_location("t1_paper_run_mod", ROOT / "scripts" / "t1_paper_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    s = _with(_series(), 79, 1.30)
    out, rd = mod.forward_print_guard("NO-SUCH-SYMBOL.ZZ", s, "2026-02-01")
    assert out[79][1] == s[78][1] and rd["state"] == PR.QUARANTINED
    src = (ROOT / "scripts" / "t1_paper_run.py").read_text(encoding="utf-8")
    # Re-ported 2026-12-18 onto CL-1111 (41fe3db2): the step books `step_series`, the
    # withholding of the GUARDED series, so the guard feeds `for_step`, never `fs.kept`.
    assert "_wht.for_step(\n                kept," in src
    assert "series=step_series, cost_side=cost_side" in src
    assert "for_step(\n                fs.kept," not in src
    assert 'tail_exclusion[key]["print_guard"] = _pg' in src


# ---------------------------------------------------------------- the S1-1 screen (CL-1128)

def test_screen_leg_drops_the_bar_and_the_next_date_from_both_sides():
    from adaptive_apex.health.s42_instruments import screen_leg
    rets = [("d1", 0.01), ("d2", 0.30), ("d3", -0.23), ("d4", 0.0)]
    comp = {"d1": 0.0, "d2": 0.29, "d3": -0.22, "d4": 0.01}
    r, c, dropped = screen_leg(rets, comp, {"d2"})
    assert [d for d, _ in r] == ["d1", "d4"] and sorted(c) == ["d1", "d4"]
    assert dropped == ["d2", "d3"]


def test_twin_screen_leg_with_nothing_screened_is_identity():
    from adaptive_apex.health.s42_instruments import screen_leg
    rets = [("d1", 0.01), ("d2", 0.02)]
    comp = {"d1": 0.0, "d2": 0.01}
    assert screen_leg(rets, comp, set()) == (rets, comp, [])


def _consumed(series, i, value):
    return [{"date": series[i][0], "value": value, "prev_date": series[i - 1][0],
             "prev_value": series[i - 1][1], "series": "ZZTEST.US|1d", "trusted": True}]


def test_plant_screened_dates_finds_a_print_the_paper_stage_consumed():
    s = _series()
    rows = _consumed(s, 75, s[75][1] * 1.30)                # the vendor served a print, since corrected
    got = PR.screened_dates(rows, s, POLICY, {})
    assert s[75][0] in got


def test_twin_screened_dates_keeps_a_confirmed_move():
    s = _series()
    rows = _consumed(s, 75, s[75][1] * 1.30)
    got = PR.screened_dates(rows, s, POLICY, {s[75][0]: math.log(1.3 * s[75][1] / s[74][1])})
    assert got == {}


def test_s1_1_reader_names_the_screened_leg_dates(tmp_path):
    """Through `milestone_score.s1_1_windows` on a built root: one leg whose first-consumed bar was a
    print is screened on both sides and named; a twin leg on a clean consumed record is not."""
    from adaptive_apex.data_vendors.market_data import cache_path
    from adaptive_apex.health import milestone_score as M
    root = tmp_path
    (root / "config").mkdir()
    shutil.copy(ROOT / "config" / "outlier_policy.yaml", root / "config" / "outlier_policy.yaml")
    (root / "data" / "cache").mkdir(parents=True)
    (root / "data" / "tester").mkdir(parents=True)
    s = [(d, p) for d, p in _series(n=120, start="2026-09-01")]
    for sym in ("ZZA.US", "ZZB.US"):
        (root / "data" / "cache" / cache_path(sym, "1d").name).write_text(
            "date,value\n" + "".join(f"{d},{p}\n" for d, p in s), encoding="utf-8")
    after = [x for x in s if x[0] > "2026-11-16"]
    i0 = s.index(after[0])
    path_a = [[d, p / s[i0 - 1][1]] for d, p in s[i0 - 1:]]
    bad_i = i0 + 5
    path_a_bad = [list(x) for x in path_a]
    path_a_bad[6][1] *= 1.30                                # the booked print on leg A
    rows = [{"strategy_id": "S-ZZA", "bar_equity": path_a_bad, "last_date": s[-1][0]},
            {"strategy_id": "S-ZZB", "bar_equity": path_a, "last_date": s[-1][0]}]
    (root / "data" / "tester" / "t1_state.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (root / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-ZZA", "instrument": "ZZA.US", "instruments": []}) + "\n" +
        json.dumps({"strategy_id": "S-ZZB", "instrument": "ZZB.US", "instruments": []}) + "\n",
        encoding="utf-8")
    cons = []
    for sym in ("ZZA.US", "ZZB.US"):
        for j in range(i0, len(s)):
            v = s[j][1] * (1.30 if (sym == "ZZA.US" and j == bad_i) else 1.0)
            cons.append({"date": s[j][0], "value": v, "prev_date": s[j - 1][0],
                         "prev_value": s[j - 1][1], "series": f"{sym}|1d", "trusted": True})
    (root / "data" / "tester" / "consumed_bars.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in cons), encoding="utf-8")
    ws, n, left = M.s1_1_windows(str(root), s[-1][0])
    named = [x for x in left if "R-CL1112-1" in x]
    assert len(named) == 1 and named[0].startswith("S-ZZA")
    assert s[bad_i][0] in named[0]
