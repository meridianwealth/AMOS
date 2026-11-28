"""**THE COST BLOCK LOADER, CALLED THE WAY PRODUCTION CALLS IT.**

WHY THIS FILE EXISTS — TWO PASSING TESTS WITH THE DEFECT IN THE SEAM
=====================================================================
`G09 CP-FABRIC-COST` shipped on 2026-10-02 with a test file that pins the
loader thoroughly. Two of its pins matter here, and **both were green on
every run while the feature was completely dead in the live loop**:

* `test_the_loader_actually_loads_and_reports_no_error` asserts
  `cost_blocks_error(AS_OF) is None` and says in its own docstring that *"a
  future break surfaces here rather than as a quiet reversion to the flat
  constant."* `AS_OF` is `dt.date(2026, 10, 2)` — **a `date` object.**
* `test_the_judge_no_longer_reads_the_FLAT_constant_unconditionally` asserts
  the literal source text `"_blk = cost_blocks_for(run_on).get(sym)"` is
  present, which proves the call EXISTS.

One test proved the loader works. The other proved the call is made. **Neither
proved the loader works when called with what the call actually passes**, and
`run_on` is a STRING which in continuous mode carries a time —
`"2026-10-03 04:00"`, as any row of `data/loop_state/bg_failures.jsonl`
shows. `cost_coverage.measured_index` is typed `as_of: date` and opens
`cutoff = as_of.isoformat()`, so every call from the loop raised
`AttributeError`, the blanket `except` swapped all 148 published blocks for
the error sentinel, and every cell fell back to its per-class constant.

MEASURED BEFORE THE FIX, 2026-10-03 (ledger addendum 549)
==========================================================
Of all 82,253 toll-gate refusal rows in `data/loop_state/bg_progress.jsonl`,
232 carry the post-`G09` message format, and **every one of the 232 reads
`class_interim`** — not one read a published block. Downstream of that:

* **`G09`'s R6 NOT SURE park had never executed once.** It is guarded by
  `if _cost_band is not None`, and `_cost_band` is built only when `_blk` is
  non-None. Zero rows in any loop store contain the string `cost abstain`.
* **`G20`'s fx measurement never reached a verdict.** Every fx cell was
  judged at `CLASS_COST["forex"]` = 4.00 bps against a measured round trip of
  41.67–45.16 bps — 10.4x to 11.3x too cheap, in the direction that ADMITS
  cells that should be refused. Removing that constant was the whole of
  `G20`.
* **`G23 CP-RELOOK`'s input set was empty because of this bug**, not because
  no cell fell inside its band — which is what its register cell had
  recorded as the open question.

WHAT THESE TESTS PIN THAT THE EXISTING ONES DO NOT
===================================================
The ARGUMENT, not the function. Every shape the loop can hold a `run_on` in
is driven through the real loader and must produce the same block map as a
`date` does. A pin on one input type cannot see a caller passing another, and
that is the whole lesson: the fix is in `_as_of_date`, and this is the test
that would have failed before it.

**The fix is at the CALLER's boundary, deliberately.** `measured_index` and
`coverage_for` are typed `as_of: date` and are right to be — `as_of` also
flows to the bitemporal registry resolve, which needs a real date. Widening
the library would have weakened a correct contract to accommodate a wrong
call. `scripts/loop_background._as_of_date` coerces at this module's own
boundary instead, and raises rather than defaulting to today, because a
silently wrong date resolves the wrong fee schedule.
"""
from __future__ import annotations

import datetime as dt
import importlib

import pytest

#: The `run_on` spellings the creation loop can actually hold. The second is
#: the one that was live and broken: continuous mode stamps a bar time.
PRODUCTION_SHAPES = [
    "2026-10-03",
    "2026-10-03 04:00",
    "2026-10-03 18:30",
    "2026-10-03T04:00:00Z",
    dt.date(2026, 10, 3),
    dt.datetime(2026, 10, 3, 4, 0),
]

AS_OF_DATE = dt.date(2026, 10, 3)


def _loop():
    """A FRESH module each time — the loader memoises in `_COST_BLOCKS`.

    Load-bearing: the cache is keyed on the date, so a `date` call made
    earlier in the same process answers a later string call from cache and
    the string never reaches the loader at all. That is exactly how this
    session first mis-read the bug as "only datetime strings fail", and a
    shared module would reproduce the mis-reading here.
    """
    import scripts.loop_background as m
    return importlib.reload(m)


def test_a_date_is_the_baseline_and_loads_the_published_blocks():
    """The control. If this fails the stores have moved and every figure
    below is about something else."""
    m = _loop()
    # ~~assert len(blocks) > 50, f"only {len(blocks)} blocks from a plain date"~~
    # R-F74-4b (F74 / CL-341, RULED by Hussain, addendum 852): the ruled reconciliation replaces the literal floor
    from tests.cost_block_reconcile import assert_load_is_real
    assert_load_is_real(m, AS_OF_DATE)


@pytest.mark.parametrize("shape", PRODUCTION_SHAPES,
                         ids=[str(s) for s in PRODUCTION_SHAPES])
def test_every_run_on_shape_the_loop_can_pass_loads_without_error(shape):
    """**The pin that was missing.** Each shape goes through its OWN fresh
    module so no earlier call can answer it from cache."""
    m = _loop()
    err = m.cost_blocks_error(shape)
    assert err is None, (
        f"run_on={shape!r} ({type(shape).__name__}) made the loader fail: "
        f"{err} — every cell then falls back to CLASS_COST in silence"
    )
    # ~~assert len(m.cost_blocks_for(shape)) > 50~~
    # R-F74-4b (F74 / CL-341, RULED by Hussain, addendum 852): the ruled reconciliation replaces the literal floor
    from tests.cost_block_reconcile import assert_load_is_real
    assert_load_is_real(m, shape)


@pytest.mark.parametrize("shape", PRODUCTION_SHAPES,
                         ids=[str(s) for s in PRODUCTION_SHAPES])
def test_every_shape_yields_the_IDENTICAL_map_a_date_yields(shape):
    """Not merely 'no error' — the SAME answer.

    A coercion that loaded a different day's blocks would pass the test above
    and still price every cell against the wrong schedule, which is the
    bitemporal defect this estate exists to close.
    """
    m = _loop()
    want = m.cost_blocks_for(AS_OF_DATE)
    got = m.cost_blocks_for(shape)
    assert set(got) == set(want), (
        f"run_on={shape!r} resolved a different instrument set"
    )
    for inst in sorted(want):
        assert got[inst] == want[inst], f"{inst} differs for {shape!r}"


def test_the_sentinel_is_never_returned_as_an_instrument_for_any_shape():
    """`__error__` is not a symbol any venue lists, and `.get(sym)` must
    never return it whatever the caller passed."""
    for shape in PRODUCTION_SHAPES:
        m = _loop()
        blocks = m.cost_blocks_for(shape)
        assert "__error__" not in blocks, f"sentinel present for {shape!r}"
        assert "__fx_error__" not in blocks, f"fx sentinel for {shape!r}"


def test_an_intraday_run_on_shares_the_cache_entry_of_its_own_DAY():
    """The cache is keyed on the COERCED date, which is correct: a cost block
    is dated by the day, not by the bar. Two bars of one day must not build
    the map twice, and must never answer for each other's day."""
    m = _loop()
    m.cost_blocks_for("2026-10-03 04:00")
    assert "2026-10-03" in m._COST_BLOCKS
    assert len(m._COST_BLOCKS) == 1
    m.cost_blocks_for("2026-10-03 18:30")
    assert len(m._COST_BLOCKS) == 1, "a second bar of the same day rebuilt it"
    m.cost_blocks_for("2026-10-02 04:00")
    assert len(m._COST_BLOCKS) == 2, "a different DAY must build its own map"


def test_an_unparseable_as_of_RAISES_rather_than_defaulting_to_today():
    """A silently wrong date resolves the wrong fee schedule, and a swallowed
    failure is how the original bug survived a whole build.

    Note these raise from `_as_of_date` BEFORE the blanket `except` in
    `cost_blocks_for`, which is the point: the coercion is not inside the
    thing that hides exceptions.
    """
    m = _loop()
    for bad in ("", "   ", "not-a-date", "2026-13-45", None, 20261003):
        with pytest.raises((ValueError, TypeError)):
            m._as_of_date(bad)


def test_the_judge_names_the_LOADER_failure_instead_of_blaming_the_symbol():
    """The second half of the fix, and the load-bearing one.

    When the loader dies, the per-class fallback used to report *"no cost
    block published for <sym>"* — true of the empty map in hand and false
    about the world, since 148 blocks were published and the loader had
    crashed before reading them. `cost_blocks_error` existed precisely to
    tell those apart and **had zero call sites.**

    Pinned on the source because the branch is reached only inside a live
    sweep, and pinned as three separate facts so a rename cannot satisfy it
    by accident.
    """
    import inspect
    import scripts.loop_background as m
    src = inspect.getsource(m)
    assert "_loader_error = cost_blocks_error(run_on)" in src, (
        "the judge no longer reads the loader's error channel — a dead "
        "loader is silent again"
    )
    assert "class_interim_loader_failed" in src, (
        "a loader failure must be distinguishable from an absent block in "
        "the recorded cost_source, not only in prose"
    )
    assert "THE COST BLOCK LOADER FAILED" in src
