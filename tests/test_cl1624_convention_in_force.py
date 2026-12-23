"""F17 / CL-1624 and CL-1625: creation reads the convention VERSION IN FORCE on its run day.

CL-1624. `family_convention.convention` took the NEWEST ruled version whatever its
`effective` date, and every creation call site read `_conventions()` with no date, while
the forward (`averaged_position.convention_as_of`, CL-663) and the mechanism check read the
version in force on the row's date. Two owners of "which version applies on day D"
disagreed. The ruled versions of stoch_rsi and breakout (ADD-1926) are effective
2026-12-24: a process started before that day spawned version 2 early.

CL-1625. Spawn and re-judge paths outside the hub took the candidate from the BOOK
(`rs.GRIDS[family][1]`) and the §E fields from `E_FIELDS`, so a ruled version reached the
hub's sweep but not them.

RED plants run against the fault; GREEN twins pin the paths that must not move.
"""
from __future__ import annotations

import ast
import pathlib

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_convention as fc
from adaptive_apex.research import family_scope as fs

ROOT = pathlib.Path(__file__).resolve().parents[1]
DAY_BEFORE, DAY_OF = "2026-12-23", "2026-12-24"

#: the ruled record, written here so the plant does not move when the live config does
VERSIONS = {
    "stoch_rsi": [{"version": 2, "candidate": {"n": 14, "lower": 0.2, "upper": 0.8, "entry": "cross_up"},
                   "grid": [{"n": 14, "lower": 0.2, "upper": 0.8, "entry": "cross_up"}],
                   "ruling": "ADD-1926", "effective": DAY_OF}],
}

#: every creation path that spawns, re-judges or records a family's convention (CL-1625)
SPAWN_SCRIPTS = ("loop_background", "loop_kk_queue", "loop_open_universe", "loop_extended_pilots",
                 "counterfactual_cost_rejudge", "run_bound_rejudge", "run_convention_recheck",
                 "replay_judged_row", "run_presample_rejudge")
#: the functions that ARE the one reading of a book (and so read it directly)
OWNERS = {"e_fields_for"}


# ----------------------------------------------------------------- RED plants

def test_red_the_day_before_effective_creation_reads_version_1():
    conv = fc.convention("stoch_rsi", rs.GRIDS, VERSIONS, on=DAY_BEFORE)
    assert conv.version == 1
    assert conv.candidate == rs.GRIDS["stoch_rsi"][1]


def test_red_the_cell_convention_the_day_before_is_the_book():
    conv = fs.cell_convention(rs, "stoch_rsi", "SPY.US", "1d", VERSIONS, on=DAY_BEFORE)
    assert conv.version == 1 and "entry" not in conv.candidate


def test_red_in_force_drops_a_version_not_yet_effective():
    assert fc.in_force(VERSIONS, DAY_BEFORE) == {}
    assert fc.in_force(VERSIONS, DAY_OF) == VERSIONS


def test_red_the_last_fix_is_never_a_future_convention():
    """`family_fixes.last_fix` reads the newest entry's `effective`: given the record in
    force on the run day, a version not yet effective is not a fix the run has seen."""
    from adaptive_apex.research import family_fixes as ff
    reg = {"families": {"stoch_rsi": {"fixed_on": "2026-10-01"}}}
    lf = ff.last_fix("stoch_rsi", register=reg, conventions=fc.in_force(VERSIONS, DAY_BEFORE))
    assert lf.fixed_on == "2026-10-01"


def _calls(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            n = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if n == name:
                yield node


@pytest.mark.parametrize("script", SPAWN_SCRIPTS)
def test_red_no_creation_path_reads_the_record_undated(script):
    """Every `_conventions(...)` read and every `cell_convention(...)` names its day."""
    tree = ast.parse((ROOT / "scripts" / f"{script}.py").read_text(encoding="utf-8"))
    # `_conventions()` inside `_conventions` itself is the cache read the dated form filters
    own = {id(n) for f in ast.walk(tree)
           if isinstance(f, ast.FunctionDef) and f.name == "_conventions" for n in ast.walk(f)}
    bare = [n.lineno for n in _calls(tree, "_conventions")
            if not n.args and not n.keywords and id(n) not in own]
    undated = [n.lineno for n in _calls(tree, "cell_convention")
               if len(n.args) < 6 and not any(k.arg == "on" for k in n.keywords)]
    assert not bare, f"{script}: _conventions() with no day at lines {bare}"
    assert not undated, f"{script}: cell_convention with no day at lines {undated}"


def test_red_the_judged_row_replay_reads_the_record_on_its_run_day():
    """`pit_replay.replay_judged` derives a row's candidate basis on the row's `run_on`
    (found by the break test's AST walk over adaptive_apex/, outside the scripts scan)."""
    tree = ast.parse((ROOT / "adaptive_apex" / "research" / "pit_replay.py").read_text(encoding="utf-8"))
    undated = [n.lineno for n in _calls(tree, "cell_convention")
               if len(n.args) < 6 and not any(k.arg == "on" for k in n.keywords)]
    assert not undated, f"pit_replay: cell_convention with no day at lines {undated}"


@pytest.mark.parametrize("script", SPAWN_SCRIPTS)
def test_red_no_spawn_path_reads_the_book_candidate_or_e_fields(script):
    """No `GRIDS[x][1]` and no `E_FIELDS[x]` / `E_FIELDS.get(x...)` READ in a creation path:
    the candidate comes from the convention in force, the §E fields from `e_fields_for`."""
    tree = ast.parse((ROOT / "scripts" / f"{script}.py").read_text(encoding="utf-8"))
    # the owners: `e_fields_for` is the one reading of a module's own E_FIELDS book
    owned = {id(n) for f in ast.walk(tree)
             if isinstance(f, ast.FunctionDef) and f.name in OWNERS for n in ast.walk(f)}
    hits = []
    for node in ast.walk(tree):
        if id(node) in owned:
            continue
        if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
                and isinstance(node.value, ast.Subscript)
                and isinstance(node.value.value, (ast.Attribute, ast.Name))
                and getattr(node.value.value, "attr", getattr(node.value.value, "id", None)) == "GRIDS"
                and isinstance(node.slice, ast.Constant) and node.slice.value == 1):
            hits.append(("GRIDS[..][1]", node.lineno))
        if (isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load)
                and getattr(node.value, "attr", getattr(node.value, "id", None)) == "E_FIELDS"):
            hits.append(("E_FIELDS[..]", node.lineno))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get"
                and getattr(node.func.value, "attr", getattr(node.func.value, "id", None)) == "E_FIELDS"):
            hits.append(("E_FIELDS.get", node.lineno))
    assert not hits, f"{script}: {hits}"


def test_red_the_loop_reads_the_record_as_of_its_day():
    import scripts.loop_background as lb
    lb._CONVENTIONS = dict(VERSIONS)
    try:
        assert "stoch_rsi" not in lb._conventions(DAY_BEFORE)
        assert lb._conventions(DAY_OF)["stoch_rsi"] == VERSIONS["stoch_rsi"]
        assert lb.spawn_candidate("stoch_rsi", "SPY.US", "1d", DAY_BEFORE) == rs.GRIDS["stoch_rsi"][1]
        assert lb.spawn_candidate("stoch_rsi", "SPY.US", "1d", DAY_OF)["entry"] == "cross_up"
    finally:
        lb._CONVENTIONS = None


# ----------------------------------------------------------------- GREEN twins

def test_green_on_the_effective_day_creation_reads_the_ruled_version():
    conv = fc.convention("stoch_rsi", rs.GRIDS, VERSIONS, on=DAY_OF)
    assert conv.version == 2 and conv.candidate["entry"] == "cross_up"


def test_green_undated_still_reads_the_newest():
    """CL-663's own pin: an undated read is the newest version, exactly as before."""
    assert fc.convention("stoch_rsi", rs.GRIDS, VERSIONS).version == 2


def test_green_the_forward_and_creation_agree_on_every_day():
    from adaptive_apex.testing import averaged_position as ap
    for day in (DAY_BEFORE, DAY_OF, None):
        a = ap.convention_as_of("stoch_rsi", day, VERSIONS)
        b = fc.convention("stoch_rsi", {"stoch_rsi": fs._PRISTINE.get("stoch_rsi", rs.GRIDS["stoch_rsi"])},
                          VERSIONS, on=day)
        assert (a.version, a.candidate) == (b.version, b.candidate), day


def test_green_a_family_with_no_versions_reads_the_book_on_any_day():
    conv = fc.convention("breakout", rs.GRIDS, VERSIONS, on=DAY_OF)
    assert conv.version == 1 and conv.candidate == rs.GRIDS["breakout"][1]
