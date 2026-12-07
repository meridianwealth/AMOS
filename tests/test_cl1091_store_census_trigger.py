"""CL-1091 (F140, session A12, 2026-12-05): the builder's focused set adds every estate-wide store-write census
whose OWN file walk reads a changed path. Before this, `tools/suite_time.py focused` added only the loop
censuses (CL-706), and those read `scripts/daemon_manager.py` LOOPS alone, so nothing selected the append census
`tests/test_f200_append_census.py` for a change to a file outside the loops: 867cf91e put a bare
`open(_blog, "a", ...)` into `scripts/run_health_checker.py`, its focused set ran green without test_f200, and
HEAD went red (repaired at 69502641). Evidence: research/R-CL1091-focused-store-census.md."""
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
F200 = "tests/test_f200_append_census.py"


def _st():
    spec = importlib.util.spec_from_file_location("_st_cl1091", REPO / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plant_a_change_to_the_nightly_checker_runs_the_append_census():
    """RED on 667fad23: the 867cf91e slip's own path, outside every standing loop's reach."""
    st = _st()
    r = st.focused(["scripts/run_health_checker.py"], reach=set())
    assert F200 in r["tests"], r["tests"]
    assert r["store_census"] == {F200: ["scripts/run_health_checker.py"]}


def test_twin_a_path_the_census_does_not_walk_adds_nothing():
    """Same verb, healthy: a research note and an mc_ harness (which the append census skips by its own rule)
    are not read by the census, so it is not added for them."""
    st = _st()
    r = st.focused(["research/R-anything.md", "scripts/mc_anything.py"], reach=set())
    assert F200 not in r["tests"] and r["store_census"] == {}


def test_the_trigger_is_the_census_own_walk_not_a_folder_list():
    """A library module and a tool are walked by the census too; a test file is not."""
    st = _st()
    hits = st.store_census_hits(["adaptive_apex/governance/dispatcher.py", "tools/suite_time.py",
                                 "tests/test_cl706_loop_census_trigger.py"])
    assert hits == {F200: ["adaptive_apex/governance/dispatcher.py", "tools/suite_time.py"]}


def test_scanners_stay_off_and_the_loop_census_rule_is_unchanged():
    st = _st()
    r = st.focused(["scripts/run_health_checker.py"], reach=set())
    assert r["scanners"] == [] and r["loop_census"] == []
    assert not (set(st.LOOP_CENSUS) & set(r["tests"]))


def test_every_registered_census_names_a_test_that_exists_and_a_walker_that_resolves():
    st = _st()
    assert st.STORE_CENSUS
    for test, walker in st.STORE_CENSUS.items():
        assert (REPO / test).is_file(), test
        assert callable(st._walker(walker)), walker
