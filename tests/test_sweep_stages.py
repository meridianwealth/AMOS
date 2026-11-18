"""`L13 CR-SWEEP-STAGES` (fault `CL-19`, benchmark class `K18`): the creation
sweep's two stages are separately callable, and the things that made them
uncallable stay closed.

WHAT CL-19 CLAIMED AND WHAT WAS TRUE. The row reads *"`main()` is 1,496 lines
with no separable stages"*. Both halves were wrong and the row's own `Notes`
cell had already corrected the first on 2026-10-02 (addendum 496): 1,496 was
the FILE's length, and `main()` measured 777 — its maximum ever, never 1,496.
The second half was wrong too: there were four stages, and the seam that
mattered was PER-INSTRUMENT against PER-CELL, inside one 580-line statement.

WHAT THESE TESTS ARE FOR, AND WHAT THEY ARE NOT. They pin that each stage can
be CALLED from a test process with explicit inputs — which is the capability
`CL-19` says does not exist, and the thing seventeen of twenty-five fault
clusters were waiting on. They do NOT prove the extraction was a no-op: that
is `scripts/mc_loop_stage_noop.py`, which drives HEAD's `main()` and this
one over the same seeded estate in both one-shot and continuous mode and
requires identical state, calls and ledger bytes, with four planted defects
each going RED. A passing test file is not that proof and must not be read as
one.
"""
from __future__ import annotations

import ast
import importlib.util
import inspect
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
SRC = LOOP.read_text(encoding="utf-8")


def _loop_unregistered():
    """Load the loop the way nineteen estate tests already load it.

    `spec_from_file_location` + `exec_module` and NO `sys.modules` entry. That
    combination is load-bearing here, not incidental — see
    `test_no_dataclass_is_added_to_this_module`.
    """
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if "data" in _SANDBOX:          # F166: the stage's stores, inside this test's scratch
        from adaptive_apex.research.loop_sandbox import redirect_loop_paths
        redirect_loop_paths(mod, _SANDBOX["data"])
    return mod


_SANDBOX: dict = {}


@pytest.fixture(autouse=True)
def _stage_sandbox(tmp_path_factory):
    """F166 (CL-387, CL-389): every test here drives a loop stage with the
    loop module's stores AND station 1's own stores moved into a scratch of its own,
    and the gate's cached context dropped, so no test writes the live
    `data/loop_state` and no earlier test decides where a later one writes."""
    from adaptive_apex.research.loop_sandbox import station_one_stores
    _SANDBOX["data"] = tmp_path_factory.mktemp("stage") / "data"   # never the test's own tmp_path
    try:
        with station_one_stores(_SANDBOX["data"]):
            yield
    finally:
        _SANDBOX.clear()


# --------------------------------------------------- the stages are callable
def test_both_stages_are_module_level_and_importable():
    """The capability CL-19 says is absent: a stage reachable without a sweep.

    Before this, the only way to exercise any of these stages was to run
    `main()` with `--run-on`, which fetches vendor data, writes nine ledgers
    and spawns strategies into the live pool.
    """
    mod = _loop_unregistered()
    for name in ("prepare_instrument", "run_cell_pipeline", "InstrumentCell"):
        assert hasattr(mod, name), f"{name} is not module-level"
    assert inspect.isfunction(mod.prepare_instrument)
    assert inspect.isfunction(mod.run_cell_pipeline)


def test_prepare_instrument_returns_None_for_a_series_under_the_bar_floor():
    """A gate, reached by CALLING the stage — no sweep, no vendor, no ledger.

    The bar floor is `X18` / `R7`'s interval-aware one, so a 10-bar series is
    refused at `1d` against a floor of 504.
    """
    mod = _loop_unregistered()
    marked = []
    mod.mark = lambda *a, **k: marked.append((a, k))
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: [
        (f"2026-09-{d:02d}", 100.0 + d) for d in range(1, 11)]
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    got = mod.prepare_instrument(
        {"symbol": "TINY-USD.CC", "screening": "test"},
        cls="crypto", args=_Args(), run_on="2026-09-30", hunt_ivs={})
    assert got is None, "ten bars must not pass the 504-bar daily floor"
    assert marked, "the gate must RECORD before it refuses"
    assert "10 bars < 504" in marked[-1][0][1]


def test_prepare_instrument_returns_a_frozen_cell_when_every_gate_passes():
    """The success path, and the carrier's two properties that matter."""
    mod = _loop_unregistered()
    mod.mark = lambda *a, **k: None
    series = [(f"{2024 + d // 365}-01-01", 100.0) for d in range(600)]
    # A real calendar, ending on run_on, long enough for the daily floor.
    import datetime as dt
    end = dt.date.fromisoformat("2026-09-30")
    series = [((end - dt.timedelta(days=599 - i)).isoformat(),
               100.0 + i * 0.01) for i in range(600)]
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: series
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    got = mod.prepare_instrument(
        {"symbol": "GOOD-USD.CC", "screening": "test"},
        cls="crypto", args=_Args(), run_on="2026-09-30", hunt_ivs={})
    assert got is not None, "600 daily bars ending on run_on must pass"
    assert got.sym == "GOOD-USD.CC" and got.hunt_iv == "1d"
    assert got.data_date == series[-1][0]
    assert got.cell_run_on == "2026-09-30", "one-shot: cell_run_on IS run_on"
    # The declared per-class fallback, naming itself as not a measurement.
    assert got.cost_source == "class_interim"
    assert "NOT a measurement of this instrument" in got.cost_basis
    with pytest.raises(AttributeError):
        got.sym = "OTHER"            # the carrier is frozen


def test_continuous_mode_dates_the_cell_by_the_DATA_and_not_by_run_on():
    """`:1498`'s branch, which a one-shot world cannot see.

    This is the defect the no-op gate's `--plant-run-on-for-cell-run-on`
    plants, and it was invisible until the gate drove continuous mode: in
    one-shot the two are EQUAL by construction.
    """
    mod = _loop_unregistered()
    mod.mark = lambda *a, **k: None
    import datetime as dt
    end = dt.date.fromisoformat("2026-09-25")      # five days behind run_on
    series = [((end - dt.timedelta(days=599 - i)).isoformat(),
               100.0 + i * 0.01) for i in range(600)]
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: series
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = True

    got = mod.prepare_instrument(
        {"symbol": "LAGGY-USD.CC", "screening": "test"},
        cls="crypto", args=_Args(), run_on="2026-09-30", hunt_ivs={})
    assert got is not None
    assert got.cell_run_on == "2026-09-25" == got.data_date
    assert got.cell_run_on != "2026-09-30", (
        "in continuous mode the cell is dated by the DATA's own last bar; "
        "threading run_on here is a silent determinism break")


# ------------------------------------------- what must not come back (K18)
def test_the_carrier_declares_every_local_that_crosses_the_seam():
    """K18's definition is shared locals, so the FIELD LIST is the fix.

    Measured by `scripts/measure_loop_main_stages.py`: 19 locals crossed the
    prologue/cell seam. Fifteen are values the cell stage reads; the other
    four (`_route`, `_blk`, `_loader_error`, `floor`) are the prologue's own
    working names with no reader on the far side, and they are deliberately
    NOT fields — a carrier that re-exported them would declare a dependency
    that does not exist.
    """
    mod = _loop_unregistered()
    assert set(mod.InstrumentCell._fields) == {
        "sym", "hunt_iv", "series", "labels", "data_date", "cell_run_on",
        "cost", "cost_source", "cost_basis", "cost_band", "screening_note",
        # F03 (CL-39/41, addendum of 2026-10-12): station 1's instrument-level
        # answer, READ by the cell stage (`creation_gate.gate_cell`) — a real
        # crossing, so declared here; the criterion above is unchanged.
        "f03",
        # F10 / CL-802 (2026-11-18): the cost block's `measured_on` beside its
        # band, READ by the cell stage (the cost relook's park record and its
        # due rule) — a real crossing, declared the same way; criterion
        # unchanged.
        "cost_measured_on"}
    for leaked in ("_route", "_blk", "_loader_error", "floor"):
        assert leaked not in mod.InstrumentCell._fields


def test_the_sweep_body_no_longer_holds_the_stages():
    """The `while` statement is small again, by AST and not by eye."""
    tree = ast.parse(SRC)
    main = next(n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == "main")
    whiles = [n for n in main.body if isinstance(n, ast.While)]
    assert len(whiles) == 1, "the sweep is one `while`"
    span = whiles[0].end_lineno - whiles[0].lineno + 1
    assert span < 60, (
        f"the sweep statement is {span} lines; it was 580 on 2026-10-07 and "
        "the extraction is what brought it down — a regrowth past 60 means a "
        "stage is being inlined back into the frame, which is CL-19 returning")
    assert span <= main.end_lineno - main.lineno + 1


def test_no_dataclass_is_added_to_this_module():
    """MEASURED, and it cost 19 tests red before it was known.

    This module carries `from __future__ import annotations`, and nineteen
    estate tests load it with `spec_from_file_location` + `exec_module`
    WITHOUT registering it in `sys.modules`. Under exactly that combination
    `@dataclass` raises `AttributeError: 'NoneType' object has no attribute
    '__dict__'` from `dataclasses.py`, which resolves string annotations
    through `sys.modules[cls.__module__]`. The carrier was a frozen
    dataclass first and this is the pin that keeps the next one out.

    The test is in two halves on purpose: the source must not declare one,
    AND the unregistered load must still work. Checking only the first would
    be verifying one dimension of the claim and asserting the other.
    """
    # BY AST AND NOT BY SUBSTRING. The first form of this test searched the
    # text for "@dataclass" and failed on the carrier's OWN docstring, which
    # explains why there is no dataclass here — a name match is not a
    # reference, and a check that cannot tell an explanation from a
    # declaration reads a correct file as a defect.
    tree = ast.parse(SRC)
    decorated = [n.name for n in ast.walk(tree)
                 if isinstance(n, ast.ClassDef)
                 for d in n.decorator_list
                 if "dataclass" in ast.unparse(d)]
    assert not decorated, (
        f"{decorated} carry a dataclass decorator; a @dataclass in this file "
        "breaks every test that loads it unregistered — use NamedTuple")
    imported = [ast.unparse(n) for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module == "dataclasses"]
    assert not imported, imported
    mod = _loop_unregistered()                  # the half that actually matters
    assert mod.InstrumentCell._fields


def test_the_tier_rule_still_has_exactly_one_derivation():
    """`R-CL-05` is obeyed across the move, not just before it.

    L07 struck four of five duplicate derivations; this extraction moved the
    survivor into another function, and a move is exactly how a fifth copy
    gets reintroduced. `tests/test_spawn_provenance.py` asserts the same
    thing; it is repeated here because this cluster is what could break it.
    """
    tree = ast.parse(SRC)
    binds = {n.lineno for n in ast.walk(tree)
             if isinstance(n, ast.Name) and n.id == "tier"
             and isinstance(n.ctx, ast.Store)}
    assert len(binds) == 1, f"tier is assigned at {sorted(binds)}"


def test_the_stages_take_their_date_as_a_parameter_and_read_no_clock():
    """Determinism: no stage may reach for the wall clock on a decision path.

    The one `date.today()` in the prologue is the vendor-refresh decision
    under `--continuous`, which the code's own comment declares ORCHESTRATION
    — when to ASK, never what to conclude. It is pinned here so that a
    second clock read cannot be added without this test naming it.
    """
    tree = ast.parse(SRC)
    for fname in ("prepare_instrument", "run_cell_pipeline"):
        fn = next(n for n in tree.body
                  if isinstance(n, ast.FunctionDef) and n.name == fname)
        args = {a.arg for a in fn.args.args} | {a.arg for a in fn.args.kwonlyargs}
        assert "run_on" in args, f"{fname} must take run_on as a parameter"
        clock = [n.lineno for n in ast.walk(fn)
                 if isinstance(n, ast.Call)
                 and getattr(n.func, "attr", None) in ("today", "now", "time")]
        if fname == "run_cell_pipeline":
            assert not clock, f"the cell stage reads a clock at {clock}"
        else:
            assert len(clock) == 1, (
                f"prepare_instrument reads a clock at {clock}; exactly one is "
                "sanctioned (the vendor-refresh decision under --continuous)")


def test_the_no_op_gate_exists_and_declares_its_plants():
    """The proof this file is NOT. Named so a reader goes and runs it.

    `tools/r24_conformance.py` reads this `R24` literal; the assertion here
    is that the gate declares four REDs and a GREEN twin, because a gate
    with no declared plant is one nobody can tell is working.
    """
    gate = REPO / "scripts" / "mc_loop_stage_noop.py"
    assert gate.exists()
    tree = ast.parse(gate.read_text(encoding="utf-8"))
    r24 = next(ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign)
               and getattr(n.targets[0], "id", None) == "R24")
    # ~~assert len(r24["red"]) == 4 and r24["green"]~~ — struck 2026-10-13 by
    # the F22 / CL-215 fold, which ADDED two plants (I5 HERMETIC: an absolute
    # live write and an absolute live read). The count is replaced by the
    # NAMES: the four this test was written for must all still be declared,
    # and the set is exact, so a plant can neither be dropped nor added
    # silently. One requirement added, none removed (addendum 681's rule 1).
    assert set(r24["red"]) == {
        "--plant-run-on-for-cell-run-on", "--plant-drop-an-exit",
        "--plant-reorder-cells", "--plant-mutate-context",
        "--plant-live-write", "--plant-live-read"} and r24["green"]
    assert r24["seeds"]["fixed"] and r24["seeds"]["fresh"]
