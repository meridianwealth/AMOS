"""F300 / CL-1304: combinatorially purged cross-validation recorded BESIDE the door's walk-forward
(`adaptive_apex/research/cpcv.py`, `fold_refit.cpcv_reading`, `validation_shadow.cpcv_reading`;
note `research/R-CL1304-cpcv-path-distribution.md`). Plants first: each `test_plant_*` is RED on
10d039ce4 (no module, no reading, no key, no wiring); each `test_twin_*` is the same path healthy."""

from __future__ import annotations

import itertools
import math
import pathlib

import pytest

from adaptive_apex.research import fold_refit as fr

from tests.test_cl697_fold_refit import _world

REPO = pathlib.Path(__file__).resolve().parents[1]


def _judge_body() -> str:
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    return src[i:src.index("\ndef ", i + 10)]


# ---------------------------------------------------------------- the splits

def test_plant_a_split_never_trains_on_its_tested_groups_or_their_purge_and_embargo():
    """The fault a CPCV exists to avoid: a training row inside a tested group, within `purge` rows
    before it, or within `embargo` rows after it. Every split checked, every row accounted for."""
    from adaptive_apex.research import cpcv
    p = cpcv.plan(600, groups=6, test_groups=2, purge=9, embargo=5)
    assert len(p.splits) == math.comb(6, 2) == 15 and p.paths == 5
    for s in p.splits:
        tr = set(s.train)
        for g in s.test_groups:
            lo, hi = p.bounds[g]
            assert not tr & set(range(lo, hi))
            assert not tr & set(range(max(0, lo - 9), lo))
            assert not tr & set(range(hi, min(600, hi + 5)))
        assert len(s.train) + len(s.test) + s.purged + s.embargoed == 600


def test_plant_every_path_tests_every_group_exactly_once():
    from adaptive_apex.research import cpcv
    p = cpcv.plan(120, groups=6, test_groups=2)
    asg = p.assignment()
    assert len(asg) == 5
    used = set()
    for row in asg:
        assert len(row) == 6
        for g, s in enumerate(row):
            assert g in p.splits[s].test_groups
            assert (g, s) not in used
            used.add((g, s))
    # every (group, split) test pairing sits on exactly one path
    assert used == {(g, s.index) for s in p.splits for g in s.test_groups}


def test_twin_misuse_is_refused_not_resized():
    from adaptive_apex.research import cpcv
    for kw in ({"groups": 2, "test_groups": 1}, {"groups": 6, "test_groups": 1},
               {"groups": 6, "test_groups": 6}, {"purge": -1}):
        with pytest.raises(cpcv.CpcvMisuse):
            cpcv.plan(600, **kw)
    with pytest.raises(cpcv.CpcvMisuse):
        cpcv.plan(4, groups=6, test_groups=2)


def test_twin_a_purge_wider_than_the_span_leaves_thin_splits_reported():
    from adaptive_apex.research import cpcv
    p = cpcv.plan(120, groups=6, test_groups=2, purge=200, embargo=200)
    assert all(s.thin for s in p.splits) and any("THIN SPLITS" in n for n in p.notes)


# ---------------------------------------------------------------- the distribution

def test_plant_one_lucky_path_shows_as_one_of_five_not_as_the_verdict():
    """The row's own case: a single out-of-sample path that passes while most paths fail. The
    record carries every path's figure, and the count of positive paths, never one figure."""
    from adaptive_apex.research import cpcv
    p = cpcv.plan(60, groups=6, test_groups=2)
    lucky = 0                                        # the path that does well
    tested = {}
    for s in p.splits:
        tested[s.index] = {}
    for j, row in enumerate(p.assignment()):
        for g, s in enumerate(row):
            sign = 1.0 if j == lucky else -1.0
            tested[s][g] = [sign * 0.001 * (1 + (i % 3)) for i in range(10)]
    d = cpcv.distribution(cpcv.assemble(p, tested))
    assert d["paths_total"] == d["paths_formed"] == 5
    assert d["positive"] == 1 and d["min"] < 0 < d["max"]
    assert [x["sharpe_per_bar"] > 0 for x in d["paths"]] == [True, False, False, False, False]
    assert d["independent"] is False and "not a sample size" in d["caution"]


def test_plant_a_split_that_does_not_select_leaves_its_groups_unread_on_its_paths():
    from adaptive_apex.research import cpcv
    p = cpcv.plan(60, groups=6, test_groups=2)
    tested = {s.index: ({g: [0.001, -0.0005] * 5 for g in s.test_groups} if s.index else None)
              for s in p.splits}
    paths = cpcv.assemble(p, tested)
    s0 = p.splits[0]
    hit = [pa for pa in paths if pa.groups_unread]
    # each of split 0's tested groups is unread on exactly one path (both may share a path)
    assert sum(len(pa.groups_unread) for pa in hit) == len(s0.test_groups)
    for pa in hit:
        assert set(pa.groups_unread) <= set(s0.test_groups)
        assert len(pa.returns) == 10 * (6 - len(pa.groups_unread))


# ---------------------------------------------------------------- the refit reading

def test_plant_the_cpcv_refit_trains_only_on_its_split_and_never_the_holdout():
    series, sb = _world()
    dates = [d for d, _ in sb.dated]
    seen = []

    def spy(train_dates):
        seen.append(list(train_dates))
        return True, ""

    cr = fr.cpcv_reading(sb, spy, purge=7, embargo=7)
    p = cr.plan
    assert len(seen) == len(p.splits) == 15
    holdout = set(dates[sb.dev_n:])
    for s, train in zip(p.splits, seen):
        assert not holdout & set(train)
        assert [dates.index(d) for d in train] == list(s.train)
    rec = cr.record()
    assert rec["reading"] == "cpcv_refit_paths" and rec["splits_selected"] == 15
    assert rec["distribution"]["paths_formed"] == 5
    assert all(x["bars"] == sb.dev_n for x in rec["distribution"]["paths"])


def test_twin_the_door_reading_is_unchanged_by_a_cpcv_run():
    series, sb = _world()
    a = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)
    fr.cpcv_reading(sb, lambda t: (True, ""), purge=7, embargo=7)
    b = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)
    assert a.returns == b.returns and a.record() == b.record()


def test_twin_a_refusing_selector_forms_no_path_and_says_why():
    series, sb = _world()
    cr = fr.cpcv_reading(sb, lambda t: (False, "toll gate"), purge=7, embargo=7)
    rec = cr.record()
    assert rec["splits_selected"] == 0
    assert rec["distribution"]["paths_formed"] == 0
    assert all(s["reason"] == "toll gate" for s in rec["splits"])


# ---------------------------------------------------------------- the block and the judge

def test_plant_the_block_records_cpcv_and_never_gates():
    from adaptive_apex.research import validation_shadow as vs
    series, sb = _world()
    sel = lambda t: (True, "")                                  # noqa: E731
    anch = fr.refit_reading(sb, sel, purge=7, embargo=7)
    blk = vs.block(family="ma_cross", inst_key="AMD.US",
                   dev_returns=[r for _, r in sb.dated[:sb.dev_n]], anchored=anch,
                   rolling=None, cpcv=lambda: fr.cpcv_reading(sb, sel, purge=7, embargo=7))
    assert blk["gates"] is False
    c = blk["cpcv"]
    assert c["formed"] is True and c["distribution"]["paths_total"] == 5
    assert c["anchored_walk_forward"]["sharpe_per_bar"] == anch.walk_forward_only()["sharpe_per_bar"]


def test_twin_no_selector_states_why_cpcv_is_not_formed_and_a_raise_is_recorded():
    from adaptive_apex.research import validation_shadow as vs
    blk = vs.block(family="x", inst_key="y", dev_returns=[0.001 * (i % 7 - 3) for i in range(80)])
    assert blk["cpcv"]["formed"] is False and "selector" in blk["cpcv"]["reason"]
    series, sb = _world()
    anch = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)

    def boom():
        raise RuntimeError("planted")

    blk = vs.block(family="x", inst_key="y", dev_returns=[0.01], anchored=anch, cpcv=boom)
    assert blk["cpcv"] == {"formed": False, "reason": "RuntimeError: planted"}


def test_plant_the_judge_hands_the_block_a_cpcv_reading_with_the_ruled_purge():
    body = _judge_body()
    assert "_val_cpcv" in body and "cpcv=_val_cpcv" in body
    assert "_fr.cpcv_reading(" in body and "purge=_h, embargo=_h" in body


def test_twin_the_block_with_cpcv_is_deterministic():
    from adaptive_apex.research import validation_shadow as vs
    series, sb = _world()
    sel = lambda t: (True, "")                                  # noqa: E731
    mk = lambda: vs.block(                                       # noqa: E731
        family="f", inst_key="i", dev_returns=[r for _, r in sb.dated[:sb.dev_n]],
        anchored=fr.refit_reading(sb, sel, purge=7, embargo=7),
        cpcv=lambda: fr.cpcv_reading(sb, sel, purge=7, embargo=7))
    assert mk() == mk()


def test_plant_identical_paths_are_counted_as_one_reading():
    """Measured on the planted station: every split selecting the same bets gives five identical
    paths. The record must say they are ONE reading, not five confirmations."""
    series, sb = _world()
    d = fr.cpcv_reading(sb, lambda t: (True, ""), purge=7, embargo=7).record()["distribution"]
    assert d["paths_formed"] == 5 and d["distinct_paths"] == 1
    from adaptive_apex.research import cpcv
    p = cpcv.plan(60, groups=6, test_groups=2)
    tested = {s.index: {g: [0.001 * (s.index + 1), -0.0004] * 5 for g in s.test_groups}
              for s in p.splits}
    assert cpcv.distribution(cpcv.assemble(p, tested))["distinct_paths"] == 5
