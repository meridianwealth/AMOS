"""F01 / CL-1294: the testing components a judged verdict never saw, recorded beside it as a
shadow (`adaptive_apex/research/validation_shadow.py`, note
`research/R-CL1294-testing-components-unreached.md`). Plants first: each `test_plant_*` is RED on
bf04e77ce (no `anchored` argument on `fold_refit.refit_reading`, no module, no wiring); each
`test_twin_*` is the same path healthy and is GREEN there too where it can be."""

from __future__ import annotations

import pathlib
import re

import pytest

from adaptive_apex.research import fold_refit as fr

from tests.test_cl697_fold_refit import _world

REPO = pathlib.Path(__file__).resolve().parents[1]


def _judge_body() -> str:
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    return src[i:src.index("\ndef ", i + 10)]


# ---------------------------------------------------------------- the rolling refit

def test_plant_the_rolling_refit_trains_on_a_moving_window_never_the_holdout():
    """RED on HEAD: refit_reading refused any fold not starting at row 0, so no rolling reading
    could be formed. Rolling: every fold re-fit on a contiguous window, later windows moved off
    row 0, none touching its own test span or the holdout."""
    series, sb = _world()
    dates = [d for d, _ in sb.dated]
    seen = []

    def spy(train_dates):
        seen.append(list(train_dates))
        return True, ""

    rr = fr.refit_reading(sb, spy, purge=7, embargo=7, anchored=False)
    assert rr.anchored is False and rr.record()["anchored"] is False
    assert len(seen) == len(rr.folds) == fr.STEPS
    holdout = set(dates[sb.dev_n:])
    for k, train in enumerate(seen):
        idx = [dates.index(d) for d in train]
        assert idx == list(range(idx[0], idx[-1] + 1))          # contiguous
        assert not holdout & set(train)
        if k:
            assert idx[0] > 0                                   # the window moved
    assert any(f.selected and f.returns for f in rr.folds)


def test_twin_the_door_reading_is_still_anchored_by_default():
    """GREEN on HEAD and after: the door's reading is unchanged — the default is anchored and the
    record says so; the rolling argument only adds a reading."""
    series, sb = _world()
    a = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)
    b = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)
    assert a.returns == b.returns and a.record()["anchored"] is True
    for f in a.folds:
        assert f.train_bars > 0


# ---------------------------------------------------------------- the block

def test_plant_the_block_records_each_component_and_never_gates():
    from adaptive_apex.research import validation_shadow as vs
    series, sb = _world()
    sel = lambda t: (True, "")                                  # noqa: E731
    anch = fr.refit_reading(sb, sel, purge=7, embargo=7)
    blk = vs.block(family="ma_cross", inst_key="AMD.US",
                   dev_returns=[r for _, r in sb.dated[:sb.dev_n]], anchored=anch,
                   rolling=lambda: fr.refit_reading(sb, sel, purge=7, embargo=7, anchored=False))
    assert blk["gates"] is False and blk["version"] == vs.VERSION
    assert blk["rolling"]["formed"] is True
    assert blk["rolling"]["verdict"].split(" ")[0] in ("IDENTICAL", "ROLLING", "ANCHORED")
    assert blk["decay"]["formed"] is True and blk["decay"]["periods"] >= 3
    for k in ("kc5", "plateaus", "durability"):
        assert blk[k]["formed"] is False and blk[k]["reason"]


def test_plant_a_shadow_that_raises_is_recorded_and_never_reaches_the_judge():
    from adaptive_apex.research import validation_shadow as vs
    series, sb = _world()
    anch = fr.refit_reading(sb, lambda t: (True, ""), purge=7, embargo=7)

    def boom():
        raise RuntimeError("planted")

    blk = vs.block(family="x", inst_key="y", dev_returns=[0.01], anchored=anch, rolling=boom)
    assert blk["rolling"] == {"formed": False, "reason": "RuntimeError: planted"}
    assert blk["decay"]["formed"] is False and "EdgeDecayMisuse" in blk["decay"]["reason"]


def test_twin_no_selector_states_why_rolling_is_not_formed():
    from adaptive_apex.research import validation_shadow as vs
    blk = vs.block(family="x", inst_key="y", dev_returns=[0.001 * (i % 7 - 3) for i in range(80)])
    assert blk["rolling"]["formed"] is False and "0 of 24" in blk["rolling"]["reason"]
    assert blk["decay"]["formed"] is True


def test_plant_the_plateau_absence_names_the_publication_seam():
    from adaptive_apex.research import validation_shadow as vs
    p = vs.plateau_reading("lead_lag")
    assert p["formed"] is False and "SAMPLE END" in p["reason"]
    assert {"lead_lag", "volume_spike"} <= set(p["publication_dates_on_record_for"])


def test_twin_the_block_is_deterministic():
    from adaptive_apex.research import validation_shadow as vs
    series, sb = _world()
    sel = lambda t: (True, "")                                  # noqa: E731
    mk = lambda: vs.block(                                       # noqa: E731
        family="f", inst_key="i", dev_returns=[r for _, r in sb.dated[:sb.dev_n]],
        anchored=fr.refit_reading(sb, sel, purge=7, embargo=7),
        rolling=lambda: fr.refit_reading(sb, sel, purge=7, embargo=7, anchored=False))
    assert mk() == mk()


def test_twin_the_declared_reader():
    from adaptive_apex.research import validation_shadow as vs
    assert vs.judged_validation({}) is None
    assert vs.judged_validation({"validation": {"gates": False}}) == {"gates": False}


# ---------------------------------------------------------------- the wiring

def test_plant_the_judged_row_carries_the_block_after_every_door():
    """RED on HEAD: judge_survivor wrote no validation block."""
    body = _judge_body()
    assert body.count('"validation": _vs.block(') == 1
    assert body.index('"validation": _vs.block(') > body.index('"inputs": _jr.inputs_block(')
    assert body.index('"validation": _vs.block(') > body.index("g1 = assemble(")
    assert "_val_anch = _rr" in body and "anchored=False" in body


def test_twin_no_door_reads_the_shadow():
    """The stop line, pinned: no code but the module's own reader reads a row's validation
    block, so a shadow cannot become a door by the back door (the note's pre-mortem 2)."""
    readers = re.compile(r"""\[\s*["']validation["']\s*\]|\.get\(\s*["']validation["']""")
    hits = []
    for base in ("adaptive_apex", "scripts", "tools"):
        for p in (REPO / base).rglob("*.py"):
            if p.name == "validation_shadow.py":
                continue
            try:
                txt = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if readers.search(txt):
                hits.append(str(p.relative_to(REPO)))
    assert hits == [], hits
