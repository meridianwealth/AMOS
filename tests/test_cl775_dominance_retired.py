"""CL-775 (F01; register L32 (b), CR-HOLDOUT-DISCIPLINE): the CSCV field
`PBOResult.stochastic_dominance` compared two MEDIANS, so it was the sign of
`performance_degradation` under the name of the paper's fourth statistic.
It is RETIRED: no longer computed, reported or written, and its name is
RESERVED in `pbo.RETIRED_FIELDS` so a stored row that still carries it
(1,138 blocks in the live bg_failures store, every one equal to the sign of
its degradation, measured 2026-11-18 by research/measure_cl775_stored_dominance.py)
reads back through `pbo.retired_reading`, and the name is never reused for a
different quantity. Note: research/R-CL775-retire-median-dominance.md.

The plant (RED on the pre-fix head): no reported field named for dominance
restates the degradation. The twin (GREEN on both heads, same path): the
paper's own first-order dominance is NOT the sign of the degradation.
"""
from __future__ import annotations

import dataclasses
import random

from adaptive_apex.research import pbo as pbo_mod
from adaptive_apex.research import selection_overfit as so

SEED = 20261118


def _worlds(k=40):
    rng = random.Random(SEED)
    for _ in range(k):
        n_t = rng.randint(2, 10)
        yield [[rng.gauss(0, 0.01) for _ in range(128)] for _ in range(n_t)]


def _dominance_bools(r):
    return {f.name: getattr(r, f.name) for f in dataclasses.fields(r)
            if "dominance" in f.name and isinstance(getattr(r, f.name), bool)}


def test_no_reported_dominance_restates_the_degradation():
    """PLANT. A field named for dominance that equals sign(degradation) in
    every world is the degradation reported twice (CL-141, CL-775)."""
    results = [pbo_mod.compute(t, groups=8, fast=True) for t in _worlds()]
    names = _dominance_bools(results[0])
    assert names, "PBOResult reports no dominance boolean at all"
    restating = [n for n in names
                 if all(getattr(r, n) == (r.performance_degradation > 0)
                        for r in results)]
    assert restating == [], f"restates the degradation: {restating}"


def test_the_papers_dominance_is_not_the_sign_of_degradation():
    """TWIN. Same path, healthy field: first-order dominance over the
    distributions disagrees with sign(degradation) somewhere."""
    results = [pbo_mod.compute(t, groups=8, fast=True) for t in _worlds()]
    assert any(r.first_order_dominance != (r.performance_degradation > 0)
               for r in results)


def test_the_retired_name_is_reserved_and_never_reported():
    assert "stochastic_dominance" in pbo_mod.RETIRED_FIELDS
    names = {f.name for f in dataclasses.fields(pbo_mod.PBOResult)}
    assert not names & set(pbo_mod.RETIRED_FIELDS)
    trials = next(iter(_worlds()))
    block = so.pbo_block(trials, groups=8)
    assert block["state"] == "MEASURED"
    assert not set(block) & set(pbo_mod.RETIRED_FIELDS)


def test_a_stored_row_with_the_retired_key_reads_back():
    """A block written before the retirement keeps its key (the stores are
    append-only); the reading says what it was, and it is recomputable."""
    old = {"state": "MEASURED", "performance_degradation": 0.0021,
           "stochastic_dominance": True}
    got = pbo_mod.retired_reading(old, "stochastic_dominance")
    assert got["value"] is True and got["recomputed"] is True
    assert got["agrees"] is True and "degradation" in got["meaning"]
    tie = pbo_mod.retired_reading(
        {"performance_degradation": 0.0, "stochastic_dominance": False},
        "stochastic_dominance")
    assert tie["recomputed"] is False and tie["agrees"] is True
    bad = pbo_mod.retired_reading(
        {"performance_degradation": -0.1, "stochastic_dominance": True},
        "stochastic_dominance")
    assert bad["agrees"] is False
    absent = pbo_mod.retired_reading({"pbo": 0.1}, "stochastic_dominance")
    assert absent["value"] is None and absent["agrees"] is None


def test_summary_no_longer_says_a_median_dominates():
    r = pbo_mod.compute(next(iter(_worlds())), groups=8, fast=True)
    text = r.summary()
    assert "DOES NOT dominate" not in text and " dominates ·" not in text
    assert "SD1 " in text
