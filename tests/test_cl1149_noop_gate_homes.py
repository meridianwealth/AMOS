"""CL-1149 (F118): the loop no-op gate's two RED causes that are not a stage difference.

THE FAULT. `scripts/mc_loop_stage_noop.py` has read RED on every recorded run since
2026-11-06, for two reasons that have nothing to do with the stage under test:

  1. its BASELINE (HEAD vs working tree, the same code) DIFFERS at a call argument,
     because `_stable` names a callable by `__qualname__` and the sweep's `_fold_select`
     now reaches the trace wrapped in a `functools.partial`, which has none, so it
     renders as `str(o)`, a memory address that differs between the two processes;
  2. in a tree that holds the live stores, I5 HERMETIC reads BROKEN, because two
     library readers resolve their stores from THEIR OWN tree, not the loop module's
     (which the drive re-points): `research/hold_selection` (`_HOME`, the dated
     universe snapshots) and `data_vendors/aux_feeds.resolve` (the live `data/aux`
     copy of each aux feed). Untracked since the stores left git, so each is an
     estate read.

Each plant loads a stand-in through the gate's own `load_module` and runs it through
the gate's own `drive`, so the isolation under test is the one the gate ships. No test
writes into the repository: the world is under `tmp_path`.
"""
from __future__ import annotations

import functools
import json
import os
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_loop_stage_noop as G  # noqa: E402

SEED = 1149

#: a stage that asks both library readers where their stores are, as the sweep does
HOMES_STAGE = '''
import pathlib
REPO = pathlib.Path(__file__).resolve().parents[1]
RESULT = {}


def main():
    from adaptive_apex.research import hold_selection as hs
    from adaptive_apex.data_vendors import aux_feeds as af
    RESULT["hold_root"] = hs._root(None)
    RESULT["aux"] = {n: af.resolve(r"%s", n) for n in sorted(af.FILES)}
''' % str(REPO)


def _drive(tmp_path, source, name):
    root = tmp_path / "w"
    G.build_world(root, SEED)
    # the world holds its own live copy of one aux feed, as the live estate does
    from adaptive_apex.data_vendors import aux_feeds as af
    live = root / af.FILES["onchain"][0]
    live.parent.mkdir(parents=True, exist_ok=True)
    live.write_text("date,hash_rate\n2026-09-01,1\n", encoding="utf-8")
    mod = G.load_module(source, name, root)
    try:
        return root, mod, G.drive(mod, root, SEED)
    finally:
        sys.modules.pop(name, None)


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p)))


def test_plant_the_library_readers_resolve_their_stores_in_the_world(tmp_path):
    """RED on HEAD: both readers answered from the repository's own tree."""
    root, mod, _ = _drive(tmp_path, HOMES_STAGE, "cl1149_homes_stage")
    from adaptive_apex.data_vendors import aux_feeds as af
    assert _norm(mod.RESULT["hold_root"]) == _norm(root)
    assert _norm(mod.RESULT["aux"]["onchain"]) == _norm(root / af.FILES["onchain"][0])
    # a feed the world holds no live copy of falls to its TRACKED original, a versioned
    # input I5 names and allows: never to a live copy outside the world
    for n in ("breadth", "etf_volume", "leader_prices"):
        assert _norm(mod.RESULT["aux"][n]) == _norm(REPO / af.FILES[n][1]), n


def test_twin_the_drive_hands_both_readers_back(tmp_path):
    """GREEN before and after: outside a drive, both readers answer as they always did."""
    from adaptive_apex.research import hold_selection as hs
    from adaptive_apex.data_vendors import aux_feeds as af
    home, resolve = hs._HOME, af.resolve
    _drive(tmp_path, HOMES_STAGE, "cl1149_homes_twin")
    assert hs._HOME == home and af.resolve is resolve
    assert _norm(hs._root(None)) == _norm(REPO)


def _closure():
    def _fold_select(x):
        return x
    return _fold_select


def test_plant_a_partial_renders_the_same_in_two_processes():
    """RED on HEAD: two partials over equal closures at two addresses rendered differently."""
    a, b = functools.partial(_closure(), k=1), functools.partial(_closure(), k=1)
    assert G._repr({"select": a}) == G._repr({"select": b})
    assert "0x" not in G._repr({"select": a})


def test_twin_a_partial_still_shows_what_it_binds():
    """GREEN before and after: a different bound argument or function still differs."""
    f = _closure()
    assert G._repr({"s": functools.partial(f, k=1)}) != G._repr({"s": functools.partial(f, k=2)})
    assert G._repr({"s": functools.partial(f, k=1)}) != G._repr({"s": functools.partial(json.dumps, k=1)})


def test_plant_an_object_known_only_by_its_address_renders_stably():
    """RED on HEAD: an object whose only rendering is its default repr carried its address."""
    class Opaque:
        pass
    assert G._repr({"o": Opaque()}) == G._repr({"o": Opaque()})
