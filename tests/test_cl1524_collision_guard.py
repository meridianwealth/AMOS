"""F236 / CL-1524 (PROVISIONAL R-CL1524-1, A13's four-step note research/R-CL1524-fresh-collapsed-four-steps.md,
READY; gate scripts/mc_cl1524_collision_guard.py, results 47795060): a NEW or CHANGED gate R24 declaration whose
fresh seed collapses into a fixed one on a day on or after the commit day is refused at landing. The run-time
`fresh_collapsed` record (CL-1004) stays for what this cannot see. Each RED plant failed on e1d07393 (before the
build); each GREEN twin is the same path, healthy.
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import r24_conformance as R  # noqa: E402

FRESH = '"the run day as YYYYMMDD"'


def gate(fixed, fresh=FRESH, body=""):
    return ('R24 = {"red": ["--plant-x: P must fail"], "green": ["no plant: P holds"], "same_path": "same", '
            f'"seeds": {{"fixed": {fixed}, "fresh": {fresh}}}}}\n' + body)


def refuse(head, text, day, path="scripts/mc_x.py"):
    return R.seed_landing_reasons({path: head}, {path: text}, day)


def test_p1_plant_the_f67_gate_as_written_on_2026_12_21_is_refused_naming_its_collision_days():
    src = subprocess.run(["git", "-C", REPO, "show", "a6f10c97:scripts/mc_f67_rule_forms.py"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    prev = subprocess.run(["git", "-C", REPO, "show", "a6f10c97~1:scripts/mc_f67_rule_forms.py"],
                          capture_output=True, text=True, encoding="utf-8").stdout or None
    got = refuse(prev, src, "2026-12-21", "scripts/mc_f67_rule_forms.py")
    assert len(got) == 1 and "2026-12-21" in got[0] and "2026-12-31" in got[0], got


def test_p2_plant_a_new_gate_whose_fixed_seed_is_a_future_run_day_is_refused():
    got = refuse(None, gate([20270105]), "2027-01-01")
    assert len(got) == 1 and "2027-01-05" in got[0] and "mc_x.py" in got[0], got


def test_t1_twin_seeds_that_are_no_run_day_are_admitted_on_any_day():
    assert refuse(None, gate([1459, 14591]), "2026-12-23") == []
    assert refuse(None, gate([1459, 14591]), "2099-01-01") == []


def test_t2_twin_a_collision_day_before_the_commit_day_is_a_replay_and_admitted():
    assert refuse(None, gate([20261001]), "2026-12-23") == []


def test_plant_a_changed_declaration_is_read_like_a_new_one():
    assert refuse(gate([1459]), gate([1459, 20261224]), "2026-12-23") != []


def test_twin_an_unchanged_declaration_is_grandfathered_whatever_else_the_commit_changes():
    old = gate([20261230])                      # one of the declarations at the cutover, colliding later
    assert refuse(old, gate([20261230], body="x = 1\n"), "2026-12-23") == []


def test_twin_only_gate_scripts_are_read():
    assert R.seed_landing_reasons({"tools/x.py": None}, {"tools/x.py": gate([20270105])}, "2027-01-01") == []
    assert R.seed_landing_reasons({"scripts/mc_x.py": None}, {"scripts/mc_x.py": None}, "2027-01-01") == []
