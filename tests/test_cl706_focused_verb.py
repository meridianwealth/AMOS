"""CL-706 (F140-CLOSE-COST, session A9, 2026-11-13): `tools/suite_time.py focused`, the builder's set.

Hussain ruled (ledger note under addendum 1184, "RECOMMENDATION TAKEN") that a builder runs a FOCUSED set
before landing: its changed tests and the tests one step from each changed file. FIX_DRILL.md's dated rule
carried a one-liner until the verb existed. The plant: the verb must give exactly the one-liner's set, so
the rule and the tool cannot drift; the twin: `select`, the close's closure set, is untouched."""
import importlib.util
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _tool():
    spec = importlib.util.spec_from_file_location("suite_time_cl706", REPO / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PATHS = ["adaptive_apex/governance/close_queue.py", "tests/test_cl689_close_line_room.py"]


def _one_liner(paths):
    """FIX_DRILL.md's dated rule of 2026-11-13, its line verbatim apart from the print."""
    from adaptive_apex.governance import test_select as TS
    return sorted(set(TS.direct(paths, TS.index_for(str(REPO)))) | {a for a in paths if a.startswith("tests/")})


def test_plant_focused_is_the_ruled_one_liner():
    # 2026-11-16, CL-706 follow-up RULED (ledger 24e394f9): outside every loop's reach the set is exactly the
    # one-liner's; inside it, the one-liner's plus the loop census and nothing else.
    m = _tool()
    # F140 / CL-1091 (session A12, 2026-12-05; PROVISIONAL R-CL1091-1, research/R-CL1091-focused-store-census.md):
    # the verb also adds each estate-wide store-write census whose own file walk reads a changed path
    # (`STORE_CENSUS`), and nothing else. The two equalities this test asserted until then, kept struck:
    #   ~~assert r["tests"] == _one_liner(PATHS)~~
    #   ~~assert set(inside["tests"]) == set(_one_liner(PATHS)) | set(m.LOOP_CENSUS)~~
    r = m.focused(PATHS, reach=set())
    store = set(m.store_census_hits(PATHS))
    assert r["label"] == "focused"
    assert r["tests"] == sorted(set(_one_liner(PATHS)) | store)
    assert "tests/test_cl689_close_line_room.py" in r["tests"]
    inside = m.focused(PATHS, reach={PATHS[0]})
    assert set(inside["tests"]) == set(_one_liner(PATHS)) | set(m.LOOP_CENSUS) | store


def test_twin_select_still_gives_the_closure_set():
    from adaptive_apex.governance import test_select as TS
    m = _tool()
    closure = TS.select(PATHS, REPO)["tests"]
    # the loop census (24e394f9) is the one ruled addition the closure need not hold
    # F140 / CL-1091 (2026-12-05, PROVISIONAL R-CL1091-1): so is the store-write census (`STORE_CENSUS`), which
    # no import edge selects, the closure's included. Asserted until then, kept struck:
    #   ~~assert set(m.focused(PATHS, reach=set())["tests"]) <= set(closure)~~
    assert set(m.focused(PATHS, reach=set())["tests"]) <= set(closure) | set(m.STORE_CENSUS)


def test_scanners_add_the_folder_scanners_and_say_which():
    m = _tool()
    plain = m.focused(["scripts/mc_cl689_line_room.py"], reach=set())
    with_scan = m.focused(["scripts/mc_cl689_line_room.py"], scanners=True, reach=set())
    assert set(plain["tests"]) < set(with_scan["tests"])
    assert set(with_scan["scanners"]) == set(with_scan["tests"]) - set(plain["tests"])


def test_the_verb_prints_its_label():
    out = subprocess.run([sys.executable, str(REPO / "tools" / "suite_time.py"), "focused", "--paths", *PATHS],
                         cwd=str(REPO), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert out.stdout.startswith("focused (")
