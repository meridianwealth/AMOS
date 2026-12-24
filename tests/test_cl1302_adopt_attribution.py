"""F119 / CL-1302 (session A15, 2026-12-23; R-CL1302-1 RULED by Hussain 2026-12-22, ledger addendum 1863, "ys":
O5'' with its wording, adopt unchanged; note research/R-CL1302-1-staged-adoption.md sections 4, 7 and 9).

THE GAP. An adoption fault (M5: r20261207-0ba5bb7 adopted 2026-12-08, the fabric's error run opening at row 2403,
its second cycle on the new release) was paged by CL-1248 as a loop recording its own failure, with nothing saying
the run was the loop's first error episode on a release adopted that day, and nothing pointing at the rollback.
O5'': an open error run is attributed to an adoption when its onset row is on release R, R is the release of the
loop's newest row, and the loop had no earlier error run whose onset row is on R. The release named is always the
onset row's; the wording is "first error episode on release X (adopted D)", never "caused by X" (B5g's cost).

Plants (RED before the build): M5's shape, a first episode after many clean cycles, the two consumers' wording,
and creation's rows carrying `release`. Twins (same path, healthy): a fault crossing an adopt, a second episode on
one release, rows with no release field, a run still on an older release than the loop's newest row.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.health import loop_error as LE
from adaptive_apex.health import loop_stages as LS

REPO = pathlib.Path(__file__).resolve().parents[1]
FABRIC = LS.LOOPS["fabric"]["progress"]
OLD, NEW = "r20261118-9af1181", "r20261207-0ba5bb7"
STATE = {"current": NEW, "previous": OLD,
         "history": [{"act": "adopt", "release_id": OLD, "on": "2026-11-19"},
                     {"act": "adopt", "release_id": NEW, "on": "2026-12-08"}]}


def _root(tmp_path, rows, state=STATE):
    for spec in LS.LOOPS.values():
        p = tmp_path / spec["progress"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    with open(tmp_path / FABRIC, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    if state is not None:
        s = tmp_path / "data" / "governance" / "releases.json"
        s.parent.mkdir(parents=True, exist_ok=True)
        s.write_text(json.dumps(state), encoding="utf-8")
    return tmp_path


def _clean(day, rel):
    return {"cycle_on": day, "release": rel}


def _err(day, rel):
    return {"cycle_on": day, "release": rel, "presence_refresh_error": "SeedingMisuse: unrecognised outcome"}


def _runs(root):
    return {r.loop: r for r in LE.loop_error_runs(str(root))}


# M5's shape (M9): clean on OLD, ONE clean cycle on NEW, then the run
M5 = ([_clean("2026-12-07", OLD), _clean("2026-12-07", OLD), _clean("2026-12-08", NEW)]
      + [_err("2026-12-08", NEW)] + [_err("2026-12-09", NEW)] * 3)


def test_plant_m5_first_episode_on_the_new_release_is_attributed(tmp_path):
    run = _runs(_root(tmp_path, M5))["fabric"]
    assert run.onset_release == NEW
    assert run.adoption is not None
    assert run.adoption.release == NEW and run.adoption.adopted_on == "2026-12-08"


def test_plant_first_episode_many_clean_cycles_after_the_adopt_is_attributed(tmp_path):
    rows = [_clean("2026-12-07", OLD)] + [_clean("2026-12-10", NEW)] * 40 + [_err("2026-12-11", NEW)] * 3
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.adoption is not None and run.adoption.release == NEW


def test_twin_a_fault_crossing_an_adopt_is_not_attributed(tmp_path):
    rows = [_clean("2026-12-06", OLD), _err("2026-12-07", OLD), _err("2026-12-07", OLD),
            _err("2026-12-08", NEW), _err("2026-12-08", NEW)]
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.onset_release == OLD and run.adoption is None


def test_twin_a_second_episode_on_one_release_is_not_attributed(tmp_path):
    rows = ([_clean("2026-12-08", NEW)] + [_err("2026-12-09", NEW)] * 3 + [_clean("2026-12-10", NEW)] * 5
            + [_err("2026-12-11", NEW)] * 3)
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.length == 3 and run.adoption is None


def test_twin_an_earlier_episode_at_the_start_of_the_file_counts(tmp_path):
    rows = [_err("2026-12-08", NEW)] * 3 + [_clean("2026-12-10", NEW)] + [_err("2026-12-11", NEW)] * 3
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.adoption is None


def test_twin_an_earlier_crossing_episode_does_not_take_the_first_place(tmp_path):
    # the earlier run began on OLD and crossed into NEW: its onset is not on NEW
    rows = ([_clean("2026-12-06", OLD), _err("2026-12-07", OLD), _err("2026-12-08", NEW), _clean("2026-12-08", NEW)]
            + [_err("2026-12-09", NEW)] * 3)
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.adoption is not None and run.adoption.release == NEW


def test_twin_rows_without_a_release_are_never_attributed(tmp_path):
    rows = [{"cycle_on": "2026-12-08"}] + [{"cycle_on": "2026-12-09", "presence_refresh_error": "x"}] * 3
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.onset_release is None and run.adoption is None


def test_twin_a_run_on_an_older_release_than_the_newest_row_is_not_attributed(tmp_path):
    # a run whose onset is on OLD and whose newest row is on NEW is the crossing case; here the onset release
    # differs from the newest row's by a row the run itself carries, so no release is named
    rows = [_clean("2026-12-08", OLD)] + [_err("2026-12-09", OLD)] * 2 + [_err("2026-12-09", NEW)]
    run = _runs(_root(tmp_path, rows))["fabric"]
    assert run.newest_release == NEW and run.adoption is None


def test_adopt_day_unread_is_said_never_guessed(tmp_path):
    run = _runs(_root(tmp_path, M5, state=None))["fabric"]
    assert run.adoption is not None and run.adoption.adopted_on is None
    line = LE.adoption_line(run)
    assert NEW in line and "not on the release record" in line


def test_plant_the_page_names_the_first_episode_and_the_rollback_readiness(tmp_path):
    cands, _ = rules.loop_recorded_error(str(_root(tmp_path, M5)))
    (c,) = [c for c in cands if c.source_id == "fabric"] or [None]
    assert c is not None
    text = " ".join(c.lines)
    assert f"first error episode on release {NEW} (adopted 2026-12-08)" in text
    assert "HC.release.rollback" in text
    assert "caused by" not in text


def test_twin_the_page_of_a_second_episode_names_no_adoption(tmp_path):
    rows = ([_clean("2026-12-08", NEW)] + [_err("2026-12-09", NEW)] * 3 + [_clean("2026-12-10", NEW)]
            + [_err("2026-12-11", NEW)] * 3)
    cands, _ = rules.loop_recorded_error(str(_root(tmp_path, rows)))
    text = " ".join(" ".join(c.lines) for c in cands)
    assert "first error episode" not in text and "HC.release.rollback" not in text


def test_plant_the_census_cap_names_the_first_episode(tmp_path):
    root = _root(tmp_path, M5)
    run = LE.attribute(str(root / FABRIC), LE.open_error_run(str(root / FABRIC), loop="fabric", ledger=FABRIC),
                       root=str(root))
    out, detail = LS.cap_for_recorded_failure("GREEN", "before", run)
    assert out == "AMBER"
    assert f"first error episode on release {NEW} (adopted 2026-12-08)" in detail
    assert "HC.release.rollback" in detail and "caused by" not in detail


def test_twin_the_census_cap_of_an_unattributed_run_is_as_before(tmp_path):
    rows = [{"cycle_on": "2026-12-08"}] + [{"cycle_on": "2026-12-09", "presence_refresh_error": "x"}] * 3
    root = _root(tmp_path, rows)
    run = LE.attribute(str(root / FABRIC), LE.open_error_run(str(root / FABRIC), loop="fabric", ledger=FABRIC),
                       root=str(root))
    out, detail = LS.cap_for_recorded_failure("GREEN", "before", run)
    assert out == "AMBER" and "first error episode" not in detail


def test_attribute_leaves_the_tail_reading_unchanged(tmp_path):
    root = _root(tmp_path, M5)
    plain = LE.open_error_run(str(root / FABRIC), loop="fabric", ledger=FABRIC)
    full = LE.attribute(str(root / FABRIC), plain, root=str(root))
    for f in ("loop", "ledger", "length", "onset_day", "onset_offset", "fields", "newest_error"):
        assert getattr(full, f) == getattr(plain, f)


def _script(name):
    p = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name[:-3], p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_plant_creation_progress_rows_carry_the_release(tmp_path, monkeypatch):
    bg = _script("loop_background.py")
    monkeypatch.setattr(bg, "STATE", tmp_path)
    monkeypatch.setattr(bg, "PROGRESS", tmp_path / "bg_progress.jsonl")
    monkeypatch.setattr(bg, "_PRED_SEAM", None)
    bg.mark("X.CC", "gate: stale")
    (row,) = [json.loads(l) for l in (tmp_path / "bg_progress.jsonl").read_text(encoding="utf-8").splitlines()]
    assert "release" in row            # None in the working tree, the release id under a release


def _writes_release(fn: ast.FunctionDef) -> bool:
    src = ast.unparse(fn)
    return "stamp_row(" in src or "'release'" in src or '"release"' in src


#: each standing loop's ONE progress-row writer, by (entry script, function): the pin below fails when a loop in
#: loop_stages.LOOPS has no writer listed, or its writer does not stamp `release` (O5'' joins on that field)
PROGRESS_WRITERS = {
    "creation": ("scripts/loop_background.py", "mark"),
    "tester": ("scripts/loop_tester.py", "_progress"),
    "fabric": ("scripts/loop_fabric.py", "one_cycle"),
}


@pytest.mark.parametrize("loop", sorted(LS.LOOPS))
def test_pin_every_standing_loop_progress_writer_stamps_the_release(loop):
    assert loop in PROGRESS_WRITERS, f"{loop} is a standing loop with no progress writer listed here"
    script, name = PROGRESS_WRITERS[loop]
    tree = ast.parse((REPO / script).read_text(encoding="utf-8"))
    fns = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
    assert fns, f"{script}::{name} not found"
    assert all(_writes_release(f) for f in fns), f"{script}::{name} writes a progress row without `release`"


def test_plant_the_shadow_pair_says_what_it_does_not_read():
    """O3 kept as WORDING (B3a): the shadow's verdict line and its record carry the scope words."""
    from adaptive_apex.governance import rollback_drill as D
    assert D.SHADOW_SCOPE == ("exit codes of one pass on a copy; recorded errors and "
                              "cross-loop vocabulary are not read")
    tree = ast.parse((REPO / "tools" / "rollback_drill.py").read_text(encoding="utf-8"))
    shadow = [ast.unparse(n) for n in ast.walk(tree)
              if isinstance(n, ast.Call) and ast.unparse(n.func) == "print" and "SHADOW:" in ast.unparse(n)]
    assert shadow and all("D.SHADOW_SCOPE" in s for s in shadow)
    records = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Dict) and "'shadow_pair'" in ast.unparse(n)]
    assert records and all("'scope': D.SHADOW_SCOPE" in r for r in records)
