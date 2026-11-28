"""CL-706 follow-up (F140, session A9, 2026-11-16; RULED by Hussain "okay approve as recommended", ledger 24e394f9):
the builder's focused set adds the loop-census tests whenever a changed path is in a standing loop's reach;
folder scanners stay off. Evidence: research/R-CL706-scanners-or-loop-census.md. Three readers reached the
loops past the census in one week (2c408339, 7b5b0979, a993a441); --scanners selected test_cl544 in none."""
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _st():
    spec = importlib.util.spec_from_file_location("_st_cl706b", REPO / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plant_a_change_in_the_loops_reach_runs_the_loop_census_real_reach():
    """RED on ae01ead8: focused for dispatcher.py (2c408339's slip) had no census test. Uses the REAL
    loop reach (store_write_census.loop_reach over every standing loop)."""
    st = _st()
    r = st.focused(["adaptive_apex/governance/dispatcher.py"])
    assert set(st.LOOP_CENSUS) <= set(r["tests"]), r["loop_census"]
    assert r["loop_census"] == ["adaptive_apex/governance/dispatcher.py"]


def test_twin_a_change_outside_every_loop_adds_nothing():
    st = _st()
    r = st.focused(["research/R-anything.md"], reach=set())
    assert not (set(st.LOOP_CENSUS) & set(r["tests"])) and r["loop_census"] == []


def test_scanners_stay_off_by_default():
    st = _st()
    r = st.focused(["adaptive_apex/governance/dispatcher.py"], reach={"adaptive_apex/governance/dispatcher.py"})
    assert r["scanners"] == []


def test_the_census_set_names_files_that_exist():
    st = _st()
    assert all((REPO / t).is_file() for t in st.LOOP_CENSUS)
