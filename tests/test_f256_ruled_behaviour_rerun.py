"""F256 / CL-944: the pre-registered plants and twins of the ruled-behaviour RENEWAL
(research/R-F256-ruled-behaviour-residue.md, section "Simulation leg", pre-registered before the code).

Which recorded plants are DUE to run again (`ruled_behaviour.due`), how the two records are read in order
(`merged_rows`), a kill that does not hold on the untouched file (FLAKY), a renewal that stopped, and the
nightly starter (`start_due_rerun`). The world is A13's synthetic repository (`tests/test_cl920_ruled_behaviour.py`)
re-made here with rulings `R-ZY-n`, which no register holds.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from adaptive_apex.health import ruled_behaviour as rb

REPO = Path(__file__).resolve().parents[1]
ON = "2026-11-21"

TEXTS = {"R-ZY-1": "one returns four", "R-ZY-2": "two returns a list", "R-ZY-3": "three is ruled"}

WORLD = '''"""a synthetic estate"""


def one():
    """R-ZY-1."""
    return 4


def two():
    # R-ZY-2
    return [1]


def three():
    # R-ZY-3
    return 3
'''

TEST_WORLD = '''import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts import world


def test_one_returns_four():
    """R-ZY-1."""
    assert world.one() == 4


def test_two_is_called():
    # R-ZY-2
    world.two()[0]


def test_three_is_spelled():
    """R-ZY-3."""
    assert True
'''

#: d7: a node that passes its first run and fails every run after, whatever the code: a flake, not a kill
TEST_FLAKY = '''import os


def test_flaky_after_first_run():
    """R-ZY-3."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs.txt")
    n = int(open(p).read()) if os.path.exists(p) else 0
    open(p, "w").write(str(n + 1))
    assert n == 0
'''


def _driver():
    spec = importlib.util.spec_from_file_location("run_ruled_behaviour", REPO / "scripts" / "run_ruled_behaviour.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write(root: Path, files) -> None:
    for rel, text in files:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))


BASE_FILES = (("scripts/__init__.py", ""), ("scripts/world.py", WORLD), ("tests/test_world.py", TEST_WORLD))


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    base = tmp_path_factory.mktemp("rbr")
    root, scratch = base / "x", base / "s"
    scratch.mkdir()
    _write(root, BASE_FILES)
    rows, _b, _r = _driver().run(str(root), str(scratch), TEXTS, say=lambda *_: None, declared=())
    for r in rows:
        r.update(run_on=ON, commit="c0", prereg="p0")
    return {"root": root, "rows": rows}


def _copy(world, tmp_path) -> Path:
    dst = tmp_path / "x"
    shutil.copytree(world["root"], dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return dst


def _due(root, rows, on=ON):
    return {(d.ruling_id, d.plant): d.reason for d in rb.due(str(root), TEXTS, rows, on, declared=())}


# ------------------------------------------------------------------ twins first: the healthy world is due for nothing

def test_e1_an_untouched_tree_with_fresh_rows_is_due_for_nothing(world):
    assert {r["outcome"] for r in world["rows"]} == {rb.ASSERTED, rb.CRASHED, rb.SURVIVED}
    assert all(r.get("fp_nodes") for r in world["rows"]), "every row, survivors too, carries its node fingerprint"
    assert _due(world["root"], world["rows"]) == {}


def test_e2_a_ruling_that_no_longer_binds_is_never_due(world, tmp_path):
    root = _copy(world, tmp_path)
    (root / "scripts" / "world.py").write_bytes((root / "scripts" / "world.py").read_bytes() + b"\n# moved\n")
    texts = {k: v for k, v in TEXTS.items() if k != "R-ZY-1"}
    got = {d.ruling_id for d in rb.due(str(root), texts, world["rows"], ON, declared=())}
    assert "R-ZY-1" not in got and got, "the others are due on the moved site; the unbound one is not"


def test_e3_a_crlf_copy_of_an_lf_site_is_not_due(world, tmp_path):
    root = _copy(world, tmp_path)
    site = root / "scripts" / "world.py"
    site.write_bytes(site.read_bytes().replace(b"\n", b"\r\n"))
    assert _due(root, world["rows"]) == {}


# ------------------------------------------------------------------ plants: each due for its own reason

def test_d1_a_citing_function_added_after_the_record_is_due_new(world, tmp_path):
    root = _copy(world, tmp_path)
    site = root / "scripts" / "world.py"
    site.write_bytes(site.read_bytes() + b"\n\ndef one_more():\n    # R-ZY-1\n    return 1\n")
    got = _due(root, world["rows"])
    assert got.get(("R-ZY-1", "gut:scripts/world.py::one_more")) == "new"


def test_d2_a_survivor_whose_site_moved_is_due_site(world, tmp_path):
    root = _copy(world, tmp_path)
    site = root / "scripts" / "world.py"
    site.write_bytes(site.read_bytes().replace(b"    return 3\n", b"    return 3  # touched\n"))
    got = _due(root, world["rows"])
    assert got.get(("R-ZY-3", "gut:scripts/world.py::three")) == "site"
    # the lens alone does not see it: a survivor carries no kill fingerprint
    st = {s.ruling_id: s.state for s in rb.status(str(root), TEXTS, world["rows"], ())}
    assert st["R-ZY-3"] == rb.UNREACHED


def test_d3_a_new_citing_node_or_a_moved_test_file_is_due_nodes(world, tmp_path):
    root = _copy(world, tmp_path)
    t = root / "tests" / "test_world.py"
    t.write_bytes(t.read_bytes() + b"\n\ndef test_three_again():\n    # R-ZY-3\n    assert True\n")
    got = _due(root, world["rows"])
    assert got.get(("R-ZY-3", "gut:scripts/world.py::three")) == "nodes"


def test_d4_a_proof_older_than_the_age_bound_is_due_age_on_unchanged_bytes(world):
    assert rb.MAX_AGE_DAYS == 7
    got = _due(world["root"], world["rows"], on="2026-11-28")
    assert set(got.values()) == {"age"} and len(got) == len(world["rows"])
    assert _due(world["root"], world["rows"], on="2026-11-27") == {}


def test_d5_a_row_without_a_node_fingerprint_is_due_nodes(world):
    old = [{k: v for k, v in r.items() if k != "fp_nodes"} for r in world["rows"]]
    got = _due(world["root"], old)
    assert set(got.values()) == {"nodes"} and len(got) == len(old)


def test_d6_a_newer_nightly_row_supersedes_an_older_session_row(world, tmp_path):
    root = _copy(world, tmp_path)
    site = root / "scripts" / "world.py"
    site.write_bytes(site.read_bytes() + b"\n# a later edit\n")
    one = [r for r in world["rows"] if r["plant"] == "gut:scripts/world.py::one"][0]
    session = tmp_path / "history.jsonl"
    nightly = tmp_path / "reruns.jsonl"
    session.write_text("\n".join(json.dumps(r) for r in world["rows"]) + "\n", encoding="utf-8")
    renewed = dict(one, fp_site=rb.fingerprint(str(root), "scripts/world.py"), run_on="2026-11-22",
                   recorded_at="2026-11-22T02:00:00Z")
    nightly.write_text(json.dumps(renewed) + "\n", encoding="utf-8")
    rows = rb.merged_rows((str(session), str(nightly)))
    st = {s.ruling_id: s.state for s in rb.status(str(root), TEXTS, rows, ())}
    assert st["R-ZY-1"] == rb.ASSERTED, "re-proven tonight on the moved bytes: fresh"
    # the order is the recorded order, not the file order: the nightly file read first changes nothing
    assert rb.merged_rows((str(nightly), str(session)))[-1]["recorded_at"] == "2026-11-22T02:00:00Z"
    st_old = {s.ruling_id: s.state for s in rb.status(str(root), TEXTS, world["rows"], ())}
    assert st_old["R-ZY-1"] == rb.STALE


def test_d7_a_kill_that_fails_again_on_the_untouched_file_is_flaky_never_a_kill(tmp_path):
    root, scratch = tmp_path / "x", tmp_path / "s"
    scratch.mkdir()
    _write(root, BASE_FILES + (("tests/test_flaky.py", TEST_FLAKY),))
    rows, _b, _r = _driver().run(str(root), str(scratch), {"R-ZY-3": TEXTS["R-ZY-3"]}, say=lambda *_: None,
                                 declared=())
    row = [r for r in rows if r["plant"] == "gut:scripts/world.py::three"][0]
    assert row["outcome"] == rb.FLAKY
    assert row["flaky"] == ["tests/test_flaky.py::test_flaky_after_first_run"]
    # a FLAKY newest row is no measurement: the plant stays due and the lens reads the last real row
    for r in rows:
        r.update(run_on=ON, recorded_at=ON + "T01:00:00Z")
    assert ("R-ZY-3", "gut:scripts/world.py::three") in {
        (d.ruling_id, d.plant) for d in rb.due(str(root), {"R-ZY-3": TEXTS["R-ZY-3"]}, rows, ON, declared=())}
    assert rb.FLAKY not in rb.KILLS


def test_d8_and_e5_a_renewal_that_stopped_is_amber_and_one_that_ran_last_night_is_not(world, tmp_path):
    assert rb.RENEWAL_WINDOW_DAYS == 2
    root = _copy(world, tmp_path)
    (root / "scripts" / "world.py").write_bytes((root / "scripts" / "world.py").read_bytes() + b"\n# moved\n")
    st = rb.status(str(root), TEXTS, world["rows"], ())
    due = rb.due(str(root), TEXTS, world["rows"], "2026-11-24", declared=())
    assert due
    stopped = rb.receipt_from("2026-11-24", st, due=due, last_renewal="2026-11-22")
    assert stopped.outcome == "AMBER" and "renewal stopped" in stopped.detail
    ran = rb.receipt_from("2026-11-24", [s for s in st if s.state not in rb.ALARMS], due=due,
                          last_renewal="2026-11-23")
    assert ran.outcome == "GREEN" and "DUE" in ran.detail
    never = rb.receipt_from("2026-11-24", [s for s in st if s.state not in rb.ALARMS], due=due, last_renewal=None)
    assert never.outcome == "AMBER"
    nothing = rb.receipt_from("2026-11-24", [s for s in st if s.state not in rb.ALARMS], due=(), last_renewal=None)
    assert nothing.outcome == "GREEN"


# ------------------------------------------------------------------ e4: the starter

def test_e4_the_starter_never_starts_off_the_live_tree_nor_beside_a_run_nor_with_nothing_due(tmp_path):
    seen = []

    def spawn(argv, log):
        seen.append(argv)

    ok, why = rb.start_due_rerun(str(tmp_path), run_on=ON, n_due=3, spawn=spawn)
    assert not ok and "not the live tree" in why and not seen
    ok, why = rb.start_due_rerun(str(tmp_path), run_on=ON, n_due=0, spawn=spawn, live=True)
    assert not ok and "nothing is due" in why and not seen
    state = tmp_path / rb.RERUN_STATE
    state.parent.mkdir(parents=True, exist_ok=True)
    import os
    state.write_text(json.dumps({"pid": os.getpid(), "commit": "c0", "on": ON}), encoding="utf-8")
    ok, why = rb.start_due_rerun(str(tmp_path), run_on=ON, n_due=3, spawn=spawn, live=True)
    assert not ok and "running" in why and not seen
    state.write_text(json.dumps({"pid": 0, "commit": "c0", "on": ON}), encoding="utf-8")
    ok, why = rb.start_due_rerun(str(tmp_path), run_on=ON, n_due=3, spawn=spawn, live=True)
    assert ok and len(seen) == 1
    argv = seen[0]
    assert "--due" in argv and "--record" in argv and argv[argv.index("--record") + 1] == rb.RERUNS
    assert "--prereg" in argv and argv[argv.index("--prereg") + 1] == rb.RERUN_PREREG


def test_the_nightly_stores_are_live_stores_and_never_the_tracked_record():
    from adaptive_apex.governance import live_stores as L
    assert rb.RERUNS != rb.HISTORY
    for p in (rb.RERUNS, rb.RERUN_STATE, rb.RERUN_LOG):
        assert L.leaves_git(p.replace("\\", "/")), p


# ------------------------------------------------------------------ CL-943: a recorded reading (amended prereg 1fcee00b)

READ3 = rb.Reading("R-ZY-3", "three is ruled", "the ruling governs no code behaviour a test can reach",
                   sites=(("scripts/world.py", "three"),), nodes=("tests/test_world.py::test_three_is_spelled",))


def _st(root, rows, readings, rid):
    return {s.ruling_id: s.state for s in rb.status(str(root), TEXTS, rows, (), readings=readings)}[rid]


def test_r1_a_survivor_with_a_standing_reading_reads_read_no_behaviour(world):
    assert _st(world["root"], world["rows"], (), "R-ZY-3") == rb.UNREACHED
    assert _st(world["root"], world["rows"], (READ3,), "R-ZY-3") == rb.READ_NO_BEHAVIOUR
    st = rb.status(str(world["root"]), TEXTS, world["rows"], (), readings=(READ3,))
    r = rb.receipt_from(ON, st)
    assert r.outcome == "GREEN" and "READ_NO_BEHAVIOUR 1 (R-ZY-3)" in r.detail


def test_r2_a_reading_lapses_when_a_new_citing_node_or_site_appears(world, tmp_path):
    root = _copy(world, tmp_path)
    t = root / "tests" / "test_world.py"
    t.write_bytes(t.read_bytes() + b"\n\ndef test_three_again():\n    # R-ZY-3\n    assert True\n")
    assert _st(root, world["rows"], (READ3,), "R-ZY-3") == rb.UNREACHED
    root2 = _copy(world, tmp_path / "b")
    site = root2 / "scripts" / "world.py"
    site.write_bytes(site.read_bytes() + b"\n\ndef three_more():\n    # R-ZY-3\n    return 3\n")
    assert _st(root2, world["rows"], (READ3,), "R-ZY-3") == rb.UNREACHED


def test_r3_a_reading_whose_quote_is_not_the_rulings_words_is_refused(world):
    lie = rb.Reading("R-ZY-3", "three must be seven", "x", sites=READ3.sites, nodes=READ3.nodes)
    assert rb.refused((), TEXTS, readings=(lie,))
    assert _st(world["root"], world["rows"], (lie,), "R-ZY-3") == rb.UNREACHED
    st = rb.status(str(world["root"]), TEXTS, world["rows"], (), readings=(lie,))
    assert rb.receipt_from(ON, st, rb.refused((), TEXTS, readings=(lie,))).outcome == "AMBER"


def test_s1_a_reading_never_hides_a_kill(world):
    read1 = rb.Reading("R-ZY-1", "one returns four", "x", sites=(("scripts/world.py", "one"),),
                       nodes=("tests/test_world.py::test_one_returns_four",))
    assert _st(world["root"], world["rows"], (read1,), "R-ZY-1") == rb.ASSERTED
