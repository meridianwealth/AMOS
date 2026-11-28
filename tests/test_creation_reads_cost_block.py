r"""`G09 CP-FABRIC-COST` steps 2 and 3: creation READS the block, and a cell
inside its own cost band PARKS as NOT SURE.

**THE DONE-WHEN, verbatim from the register:** *"fabric publishes the cost block
and creation reads it; a cell inside its own cost band returns NOT SURE and PARKS
(R6)"*. Step 1 (`tests/test_cost_block_publication.py`) publishes. This is the
reading and the parking.

WHAT CHANGED, AND BY HOW MUCH
=============================
`scripts/loop_background.py` judged every cell against `CLASS_COST` — `2 x 80
bps` for crypto, **fee only, with no spread term at all**. Measured over the 105
instruments now sampled from Kraken's own public book, the all-in round trip runs
**160.24 to 13,373.70 bps and every one is dearer than the constant**. JUNO-USD
alone reads 13,373.70 against 160: an **83x** understatement on one instrument.

THE DEFECT THIS FILE EXISTS TO PIN, FOUND IN THE WIRING ITSELF
===============================================================
The first spelling of `cost_blocks_for` referred to `ROOT`, which does not exist
in that module — it is `REPO`. The `NameError` was caught by a blanket
`except Exception` and turned into an empty map, so **every cell fell back to the
per-class constant and the wiring looked finished while doing nothing.** Measured
at the time: **0 blocks where 120 exist.**

**A silent except around a feature's only entry point is indistinguishable from
the feature being absent**, which is why the loader now records its failure
reason and why `test_the_loader_actually_loads` exists: a pin that only checked
"creation does not crash" would have passed throughout.

THE MULTIPLICITY TRAP, which must not break
============================================
The toll gate compares the cell's EDGE to its cost, and
`scripts/break_cost_screen_selection.py` measured that dividing the
multiple-testing hurdle by the survivors of such a comparison inflates FWER to
**0.1865 against alpha 0.05**, and **0.3380 (6.8x) at a 10% keep rate**. A filter
on COST ALONE may divide by survivors; one that looks at the edge may not.
`CostVerdict.counts_as_trial` is unconditionally True, and the parking branch
must not route around it.
"""
from __future__ import annotations

import ast
import datetime as dt
import importlib.util
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
AS_OF = dt.date(2026, 10, 2)


def _loop():
    spec = importlib.util.spec_from_file_location("loop_bg_cost", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------- the loader actually loads

def test_the_loader_actually_loads_and_reports_no_error():
    """**The silent-no-op pin.** `cost_blocks_for` sits behind a blanket
    `except Exception` so a missing store cannot stop creation — which means a
    BUG in it is invisible, and one was: a `NameError` on `ROOT` produced 0
    blocks where 120 exist, and nothing anywhere said so.

    This asserts the map is non-empty AND that the error channel is clear, so a
    future break surfaces here rather than as a quiet reversion to the flat
    constant.
    """
    m = _loop()
    # ~~assert len(blocks) > 50, ("only ... blocks loaded — the loader is failing ...")~~
    # R-F74-4b (F74 / CL-341, RULED by Hussain, addendum 852): the literal floor fired on a WORKING loader
    # (48 of 48 blocks) and could not see a partial load; the ruled reconciliation replaces it.
    from tests.cost_block_reconcile import assert_load_is_real
    assert_load_is_real(m, AS_OF)


def test_the_error_sentinel_can_never_be_read_as_an_instrument():
    """The failure reason is stored IN the map, so it must not be mistakable for
    a symbol. `__error__` is not a pair any venue lists, and the reason is only
    reachable through its own accessor."""
    m = _loop()
    assert "__error__" not in m.cost_blocks_for(AS_OF)
    assert m.cost_blocks_for(AS_OF).get("__error__") is None


def test_the_cache_is_keyed_by_DATE_so_one_day_cannot_answer_for_another():
    """Bitemporal, like the registry. A cost resolved for one date must not be
    reused for another, or a decision inherits evidence that postdates it."""
    m = _loop()
    m.cost_blocks_for(AS_OF)
    assert str(AS_OF) in m._COST_BLOCKS
    assert str(dt.date(2026, 1, 1)) not in m._COST_BLOCKS


def test_a_measured_instrument_resolves_DEARER_than_the_flat_constant():
    """The whole point of the row, asserted as a direction rather than a figure:
    the constant is fee-only, so any instrument with a spread costs more."""
    m = _loop()
    blocks = m.cost_blocks_for(AS_OF)
    # ~~costed = [b for b in blocks.values() if b.get("round_trip") is not None]~~
    # CL-364 (F74), option A1 RULED by Hussain (ledger addendum 854, "yes"): the direction binds VENUE-MEASURED
    # blocks only. A registry-priced Kraken block carries spread_bps 0.0, which the registry states is UNMEASURED
    # (never measured at zero), so it TIES the fee-only constant and read "CHEAPER". Stated limit (addendum 854):
    # registry-priced blocks get no direction check here; the cost-registry conformance and coverage tests pin them.
    from tests.cost_block_reconcile import venue_measured_costed
    costed = venue_measured_costed(blocks)
    if not costed:
        pytest.skip("no measured blocks in this environment")
    flat = m.CLASS_COST["crypto"]
    dearer = [b for b in costed if b["round_trip"] > flat]
    assert len(dearer) == len(costed), (
        f"{len(costed) - len(dearer)} measured instruments read CHEAPER than "
        "the fee-only class constant, which should be impossible once a spread "
        "is included — re-measure before trusting either figure")


def test_an_untargeted_or_uncosted_instrument_gets_NO_block_and_not_a_zero():
    m = _loop()
    blocks = m.cost_blocks_for(AS_OF)
    assert blocks.get("NOT-A-REAL-PAIR") is None
    for b in blocks.values():
        if b.get("round_trip") is None:
            assert b.get("reason"), "an absent cost with no reason"


# --------------------------------------- the gate reads it, structurally

def _gate_source() -> str:
    return LOOP.read_text(encoding="utf-8")


def test_the_judge_no_longer_reads_the_FLAT_constant_unconditionally():
    """The defect, pinned where a behavioural test cannot see it: the old line
    was an unconditional `cost = CLASS_COST.get(cls, DEFAULT_COST)`.

    **Walked on the AST, because the first spelling of this pin matched on an
    indented string and could not tell the two cases apart.** The fallback line
    now lives inside an `else`, so a 12-space needle is a SUBSTRING of the
    16-space fallback and the assertion fired on its own fix. What actually has
    to hold is positional: every `cost = CLASS_COST...` assignment must sit in
    an `else` branch, never as a statement the cell loop reaches
    unconditionally.
    """
    src = _gate_source()
    # *Dated repair, 2026-10-03 (`G34 CP-SYMBOL-NS`).* This pin read
    # `"_blk = cost_blocks_for(run_on).get(sym)"`, and `G34` replaced that
    # single-namespace lookup: the loop hunts the data-vendor spelling while
    # blocks key on the venue's symbol, so a bare `.get(sym)` reached 38 of
    # the 148 published blocks. **This function's STATED criterion — the AST
    # positional one below — did not move and still passes untouched**, and
    # `cost_source = _blk["source"]` is unchanged; only the literal spelling
    # of HOW the map is consulted did. Replaced by the substance it stood
    # for, which asserts MORE than the old line: the map still comes from
    # `cost_blocks_for(run_on)` AND is read through the namespace resolver
    # AND the venue route is passed. The precedent is this function's own
    # docstring — a string pin here was wrong once before and was replaced
    # by the AST walk rather than kept.
    assert "cost_blocks_for(run_on)" in src, (
        "the judge no longer reads the published cost block map at all")
    assert "resolve_block_for_symbol(" in src, (
        "the block is looked up by a bare key again — G34 measured that "
        "reaching 38 of 148 published blocks")
    assert 'trade_via=spec.get("trade_via")' in src, (
        "the venue route is no longer passed, so the two namespaces cannot "
        "be reconciled and no suffix may be guessed instead")
    assert 'cost_source = _blk["source"]' in src

    def _is_class_cost_assign(node):
        return (isinstance(node, ast.Assign)
                and any(getattr(t, "id", "") == "cost" for t in node.targets)
                and "CLASS_COST" in ast.unparse(node.value))

    tree = ast.parse(src)
    all_assigns = [n for n in ast.walk(tree) if _is_class_cost_assign(n)]
    assert all_assigns, "the class constant vanished entirely - 15 rows need it"

    in_else = []
    for node in ast.walk(tree):
        if isinstance(node, ast.If):
            for stmt in node.orelse:
                in_else.extend(n for n in ast.walk(stmt)
                               if _is_class_cost_assign(n))

    unconditional = [n for n in all_assigns
                     if not any(n is e for e in in_else)]
    assert not unconditional, (
        "the creation judge assigns the flat per-class constant outside an "
        f"`else` (line {[n.lineno for n in unconditional]}) - the cost block "
        "is being ignored")


def test_the_FALLBACK_is_declared_and_names_itself_as_not_a_measurement():
    """The class constant remains, and must — coverage is 105 of 120, so 15 rows
    still need it. What must never happen is it being used while LOOKING like a
    measurement of that instrument."""
    src = _gate_source()
    assert 'cost_source = "class_interim"' in src
    assert "NOT a measurement of this instrument" in src


def test_the_toll_gate_consults_R6_BEFORE_it_refuses():
    """Order matters. If the toll gate refused first, a cell inside its own band
    would be recorded as a FAILURE — evidence about the cell — when the honest
    record is that we cannot tell."""
    src = _gate_source()
    i_r6 = src.index("if _cv.not_sure:")
    i_toll = src.index("if capture_per_trip < toll_multiple * cost:")
    assert i_r6 < i_toll, (
        "the toll gate refuses before R6 abstains, so cells inside their own "
        "cost band are recorded as failures")


def test_the_NOT_SURE_branch_marks_and_continues_so_the_TRIAL_STILL_COUNTS():
    """**The multiplicity defence, pinned structurally.**
    `break_cost_screen_selection.py` measured FWER 0.1865 vs alpha 0.05 when an
    edge-vs-cost filter divides the hurdle by survivors. A parked cell must
    therefore be disposed of exactly as a toll-gate refusal is — `mark(...)`
    then `continue` — and must not be removed from the candidate count by some
    other route.

    Walked on the AST rather than grepped: the branch's last statement must be
    `continue`, which is what keeps its accounting identical to the refusal's.
    """
    tree = ast.parse(_gate_source())
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if (isinstance(test, ast.Attribute) and test.attr == "not_sure"
                and isinstance(test.value, ast.Name)
                and test.value.id == "_cv"):
            found.append(node)
    assert len(found) == 1, f"expected one `if _cv.not_sure:` branch, got {len(found)}"
    body = found[0].body
    assert isinstance(body[-1], ast.Continue), (
        "the NOT SURE branch does not end in `continue`; its trial accounting "
        "now differs from the toll gate's refusal")
    assert any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "mark"
               for n in ast.walk(found[0])), (
        "a parked cell leaves no mark, so it is invisible rather than parked")


def test_counts_as_trial_cannot_be_switched_off():
    """The guarantee the wiring leans on, asserted at its source. If this ever
    becomes conditional, the parking branch silently acquires the 6.8x FWER
    inflation that `break_cost_screen_selection.py` measured."""
    from adaptive_apex.research.cost_abstain import (
        CostVerdict, cost_verdict, MeasuredBand)
    from adaptive_apex.research.robustness_gate import DoorState

    band = MeasuredBand(point_bps=200.0, width_bps=50.0)
    for edge in (10.0, 200.0, 10_000.0):
        v = cost_verdict(edge_bps=edge, band=band)
        assert v.counts_as_trial is True, (edge, v.state)
    # and across every constructible state, including the unresolved one
    assert cost_verdict(
        edge_bps=1.0,
        band=MeasuredBand(point_bps=200.0, width_bps=None)
    ).counts_as_trial is True


# --------------------------------------- the verdict the parking rests on

def test_a_capture_INSIDE_the_band_is_NOT_SURE_rather_than_a_failure():
    """The arithmetic the gate acts on. 190 bps of capture against a cost of
    200 +/- 50 is not a cell that cannot pay — it is a cell whose answer depends
    on which figure inside the band is true."""
    from adaptive_apex.research.cost_abstain import cost_verdict, MeasuredBand
    v = cost_verdict(edge_bps=190.0, band=MeasuredBand(200.0, 50.0))
    assert v.not_sure is True
    assert v.best_case_bps == pytest.approx(150.0)
    assert v.worst_case_bps == pytest.approx(250.0)


def test_a_capture_BELOW_the_best_case_is_still_a_plain_failure():
    """Parking must not swallow genuine refusals: a cell that cannot pay on ANY
    figure inside the band is a failure, and the gate must still refuse it."""
    from adaptive_apex.research.cost_abstain import cost_verdict, MeasuredBand
    v = cost_verdict(edge_bps=10.0, band=MeasuredBand(200.0, 50.0))
    assert v.not_sure is False


def test_an_instrument_with_NO_WIDTH_gets_no_band_so_the_toll_gate_decides():
    """67 of the 105 measured rows are in this state. With no observed
    dispersion there is no band, so R6's question is not asked at all and the
    ordinary toll gate applies — which is the honest outcome, not a free pass.

    **The last case is the one the break-test added, and it was a BLIND SPOT.**
    Planting `band_from_block` to return a ZERO-width band where the width is
    None — the exact `G08` error, turning *we do not know how wrong this is*
    into *this is exact* — left the suite GREEN. Every case here passed
    `can_answer_r6: False`, so the earlier guard returned None before the width
    check was ever reached, and the defence-in-depth path was untested. A test
    that only exercises the paths that already work cannot catch a defect on the
    one that does not.
    """
    from adaptive_apex.prospecting.cost_coverage import band_from_block
    assert band_from_block({"round_trip_bps": 200.0, "width_bps": None,
                            "can_answer_r6": False}) is None
    assert band_from_block({"round_trip_bps": None, "width_bps": None,
                            "can_answer_r6": False}) is None
    assert band_from_block(None) is None
    band = band_from_block({"round_trip_bps": 200.0, "width_bps": 50.0,
                            "can_answer_r6": True})
    assert band is not None and band.resolved

    # DEFENCE IN DEPTH: a block that claims R6 while carrying no width is a
    # broken invariant upstream. The band builder must still refuse, and must
    # NEVER substitute a width of zero — a zero-width band answers R6 with
    # false certainty on every cell it touches.
    inconsistent = band_from_block({"round_trip_bps": 200.0, "width_bps": None,
                                    "can_answer_r6": True})
    assert inconsistent is None, (
        "a block claiming R6 with no width produced a band anyway; if its width "
        "defaulted to 0.0 then every cell reads as exactly priced and R6 can "
        "never abstain (G08)")


# ------------------------------------------------- the provenance on the row

def test_the_judged_row_records_the_REAL_basis_and_not_a_standing_sentence():
    """R1. `cost_reason` read *"declared per-class interim"* on every judged row.
    That was true while the only cost WAS the constant; with a measured block it
    is a lie about provenance written into the permanent record."""
    src = _gate_source()
    assert 'cost_reason="declared per-class interim; ceiling = pre-cost SR/3",' \
        not in src, "every judged row still claims the per-class interim"
    assert "cost_basis=None" in src, "judge_survivor cannot receive the basis"
    assert "cost_basis=cost_basis" in src, "the basis is not passed at the call"
