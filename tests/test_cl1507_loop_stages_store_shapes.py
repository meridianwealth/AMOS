"""F117 / CL-1507: two store-path shapes the stage census could not place.

The live shapes (vault open-items CL-1507, measured 2026-12-22 by A11):
* `adaptive_apex/health/decision_quality.py:289` (fixed at the seam, as CL-855 did)
  `TELEMETRY = ("data", "tester", "telemetry.jsonl")`, joined later with
  `os.path.join(repo_root, *TELEMETRY)`: a tuple of path parts.
* `adaptive_apex/governance/register_shape.py` and `shared_watch.py`: a
  directory constant (`os.path.join("data", "governance",
  "register_snapshots")`) plus a RUNTIME component (`d = store / name`) plus
  a bare `d / "index.jsonl"`: one store per runtime name, all under the named
  directory.

Each plant is RED on HEAD before the fix (the name reads ambiguous); each
twin holds the line CL-472 drew: a duplicate basename is never matched to
every store of that name without a directory that picks them out.
"""

from __future__ import annotations

from pathlib import Path

from adaptive_apex.health import loop_stages as ls

REPO = Path(__file__).resolve().parents[1]

_TEL = {"telemetry.jsonl": ["data/forward/telemetry.jsonl", "data/tester/telemetry.jsonl"]}

_IDX = {"index.jsonl": ["data/governance/register_snapshots/open-items/index.jsonl",
                        "data/governance/register_snapshots/fault-build-order/index.jsonl",
                        "data/governance/shared_watch/MILESTONE_LEDGER.md/index.jsonl",
                        "data/governance/shared_watch/fold_clusters.py/index.jsonl"]}


# ------------------------------------------- shape 1: a tuple of parts

def test_plant_cl1507_decision_quality_names_the_tester_telemetry_only(tmp_path):
    """The REAL module: RED on HEAD, whose `TELEMETRY` tuple the parser reads
    as a bare `telemetry.jsonl`, ambiguous between forward and tester. Fixed
    at the seam, as CL-855 fixed forward_expectation: the parser stays
    tuple-blind, which `tests/test_cl855_gate_seams.py`'s plant pins."""
    named, ambiguous = ls.stores_named_by([str(REPO / "adaptive_apex" / "health" / "decision_quality.py")],
                                          str(REPO), _TEL)
    assert not [a for a in ambiguous if "telemetry.jsonl" in a]
    assert "data/tester/telemetry.jsonl" in named and "data/forward/telemetry.jsonl" not in named


def test_twin_cl1507_a_lone_store_name_is_not_runtime_joined(tmp_path):
    """Only a name joined onto a runtime part is a family's name: a lone
    constant (`Z = "twin.jsonl"`, the CL-472 receipt test's shape) and a
    name joined onto a constant are not."""
    f = tmp_path / "m.py"
    f.write_text('import os\nZ = "index.jsonl"\nP = os.path.join("data", "x.jsonl")\n'
                 'def q(d):\n    return d / "index.jsonl"\n'
                 'def r(d):\n    return os.path.join(d, "telemetry.jsonl")\n', encoding="utf-8")
    assert ls.runtime_joined(str(f)) == {"index.jsonl", "telemetry.jsonl"}
    g = tmp_path / "n.py"
    g.write_text('Z = "index.jsonl"\n', encoding="utf-8")
    assert ls.runtime_joined(str(g)) == set()


# ------------------------------- shape 2: a directory plus a runtime name

def test_plant_cl1507_a_store_directory_with_a_runtime_name_names_its_family(tmp_path):
    """register_shape's shape: RED on HEAD (`index.jsonl` read bare,
    ambiguous across both directories)."""
    f = tmp_path / "rs.py"
    f.write_text('import os, pathlib\n'
                 'DEFAULT_STORE = os.path.join("data", "governance", "register_snapshots")\n'
                 'def snap(root, register):\n'
                 '    d = pathlib.Path(root) / DEFAULT_STORE / register\n'
                 '    return d / "index.jsonl"\n', encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f)], str(tmp_path), _IDX)
    assert ambiguous == []
    assert set(named) == {r for r in _IDX["index.jsonl"] if "/register_snapshots/" in r}


def test_plant_cl1507_shared_watch_shape_names_only_its_own_family(tmp_path):
    f = tmp_path / "sw.py"
    f.write_text('import os\nSTORE_REL = os.path.join("data", "governance", "shared_watch")\n'
                 'def idx(store, name):\n    return store / str(name) / "index.jsonl"\n',
                 encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f)], str(tmp_path), _IDX)
    assert ambiguous == []
    assert set(named) == {r for r in _IDX["index.jsonl"] if "/shared_watch/" in r}


def test_twin_cl1507_a_directory_that_holds_no_store_of_the_name_stays_ambiguous(tmp_path):
    """A directory chain is read as a family only where stores of that name
    lie ONE runtime level under it; a chain naming some other directory
    resolves nothing, and the bare name stays ambiguous, never guessed."""
    f = tmp_path / "other.py"
    f.write_text('import os\nD = os.path.join("data", "governance", "elsewhere")\n'
                 'def p(d):\n    return d / "index.jsonl"\n', encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f)], str(tmp_path), _IDX)
    assert named == {} and len(ambiguous) == 1


def test_twin_cl1507_the_family_is_one_runtime_level_never_any_depth(tmp_path):
    """`data/governance` is a directory chain too, but every store lies TWO
    levels under it: that is not this shape, and naming the lot would be
    CL-472's every-store-of-that-name reading again."""
    f = tmp_path / "wide.py"
    f.write_text('import os\nD = os.path.join("data", "governance")\n'
                 'def p(d, a, b):\n    return d / a / b / "index.jsonl"\n', encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f)], str(tmp_path), _IDX)
    assert named == {} and len(ambiguous) == 1


def test_twin_cl1507_one_store_named_by_its_chain_is_unchanged(tmp_path):
    """The exact reading still wins: a full chain to one store names that
    store alone, whatever directory constants the file also carries."""
    f = tmp_path / "exact.py"
    f.write_text('import os\nD = os.path.join("data", "governance", "shared_watch")\n'
                 'P = os.path.join("register_snapshots", "open-items", "index.jsonl")\n',
                 encoding="utf-8")
    named, ambiguous = ls.stores_named_by([str(f)], str(tmp_path), _IDX)
    assert ambiguous == []
    assert set(named) == {"data/governance/register_snapshots/open-items/index.jsonl"}


def test_plant_cl1507_the_real_register_shape_and_shared_watch_name_their_families():
    """The REAL modules: RED on HEAD (each read `index.jsonl` as ambiguous
    across both directories)."""
    for mod, fam in (("register_shape.py", "/register_snapshots/"), ("shared_watch.py", "/shared_watch/")):
        named, ambiguous = ls.stores_named_by([str(REPO / "adaptive_apex" / "governance" / mod)],
                                              str(REPO), _IDX)
        assert not [a for a in ambiguous if "index.jsonl" in a], mod
        assert set(named) == {r for r in _IDX["index.jsonl"] if fam in r}, mod
