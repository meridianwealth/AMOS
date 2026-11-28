"""F149 / CL-616: the SZZ challenge set (research/R-CL616-szz-challenges.md). Every challenge and combination is
planted once by the gate's own planter; version 2 of `role_cases.szz_robust` must make no wrong automatic
attribution on any of them (C7 is pre-registered as indistinguishable and is held, not guessed)."""
from __future__ import annotations

import importlib.util
import random
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import role_cases as RC          # noqa: E402


def _gate():
    spec = importlib.util.spec_from_file_location("_mc_szz_ch", REPO / "scripts" / "mc_cl616_szz_challenges.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def read():
    g = _gate()
    tmp = Path(tempfile.mkdtemp(prefix="szz_cht_"))
    w = g.World(tmp / "r")
    rng = random.Random(616)
    cases = []
    for i, kind in enumerate(g.SINGLES + g.COMBOS):
        cases += g.plant(w, kind, i, rng)
    out = {}
    for c in cases:
        for v in (1, 2):
            r = RC.szz_robust(c["cl"], c["fix"], c["loci"], w.git, logged_at=c["logged_at"],
                              row_text=c["row_text"], where=c["where"], version=v)
            out.setdefault(c["kind"], {}).setdefault(v, []).append((c["truth"], r))
    yield out
    shutil.rmtree(tmp, ignore_errors=True)


def _wrong(pairs):
    return [(t, r.attributed, r.status) for t, r in pairs if r.attributed and r.attributed != t]


def test_version_2_makes_no_wrong_automatic_attribution_on_any_challenge(read):
    bad = {k: _wrong(v[2]) for k, v in read.items() if _wrong(v[2])}
    assert not bad, bad


def test_plant_version_1_is_wrong_on_the_rename_and_the_incidental_line(read):
    assert _wrong(read["C6"][1]) and _wrong(read["C13"][1])
    assert not _wrong(read["C6"][2]) and not _wrong(read["C13"][2])


@pytest.mark.parametrize("kind", ["C1", "C2", "C3", "C4", "C5", "C6", "C6W", "C10", "C11", "C15", "C16", "C18",
                                  "C20", "C2+C11", "C5+C2", "C10+C2", "C6+C5", "C4+C5"])
def test_the_planted_introducer_is_named(read, kind):
    for truth, r in read[kind][2]:
        assert r.attributed == truth, (kind, r.status, r.why)


@pytest.mark.parametrize("kind", ["C7", "C8", "C9", "C12", "C13", "C14", "C17", "C19", "C3+C11+C14", "C9+C11"])
def test_where_the_data_cannot_tell_the_case_is_held(read, kind):
    for truth, r in read[kind][2]:
        assert r.attributed is None, (kind, r.status)


def test_two_faults_in_one_fix_are_each_named_by_their_own_module(read):
    got = [(t, r.attributed) for t, r in read["C21"][2]]
    assert len(got) == 2 and all(t == a for t, a in got)


def test_cl245_shape_a_late_copy_of_one_line_is_held_and_names_no_one_elsewhere(read):
    for truth, r in read["C3+C11+C14"][2]:
        assert r.attributed is None and not r.candidates or r.status != "SINGLE"


def test_the_move_needs_a_block_not_one_matching_line():
    assert RC.MOVE_BLOCK == 3 and RC.MIN_EVIDENCE_LINES == 2 and RC.ROBUST_VERSION == 2
