"""The declared-override guard — ruled 2026-08-18, option (b).

**RULED ON THE HAZARD, NOT ON A DEFECT.** The R-EST-15 audit found ONE
override estate-wide — `_b3_2`'s `source_available=True` — and measured it
REDUNDANT and verdict-neutral. The ruling was confirmed AFTER that
measurement. So this guard closes a way for a future builder to score itself,
and **it moves no verdict and scores no scenario**: 116 before, 116 after.

WHAT `kw.update(extra)` DID
============================
`_pipeline_eval` maps 44 `Evaluation` fields from Apex's own result, then
folded a builder's keyword arguments over the top. A builder kwarg naming a
mapped field replaced Apex's computed value, last write wins, nothing
reported.

THE FORBIDDEN SET IS DERIVED, NEVER LISTED
===========================================
It is `set(kw)` at the moment of the call. A second place that knew which
fields are mapped would drift the next time a family added one — R-002's
shape, and `kw` grew on almost every build in this programme.

**`instrument` is deliberately not in it.** It is a PARAMETER of
`_pipeline_eval`, not a mapped field. Putting it in the forbidden set would
make every legal call raise, and that exact confusion produced a false
positive in the audit's first regex pass.
"""

from __future__ import annotations

import ast
import inspect
import pathlib

import pytest

from adaptive_apex.scenarios.apex_harness import (
    HarnessOverrideRefused,
    _apply_overrides,
    _pipeline_eval,
)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _kw():
    """A stand-in for the mapping's output: two fields Apex computed."""
    return {"source_available": True, "vol_ratio": 1.5}


# ═══════════════════════════ the three controls step 5 requires


def test_it_fires_on_a_bare_override_of_a_mapped_field():
    """**CONTROL 1.** The ruled behaviour: a bare kwarg naming a mapped field
    raises rather than silently winning."""
    with pytest.raises(HarnessOverrideRefused, match="silently replace"):
        _apply_overrides(_kw(), {"source_available": False}, None,
                         where="test")


def test_it_fires_on_a_redundant_declared_override():
    """**CONTROL 2.** Ruling 2: an override that changes nothing is the same
    shape as a mutation that changes nothing, which the estate already rules a
    defect (`test_a_mutation_that_changes_nothing_is_itself_a_defect`)."""
    with pytest.raises(HarnessOverrideRefused, match="REDUNDANT"):
        _apply_overrides(_kw(), {}, {"source_available": True}, where="test")


def test_a_legal_unmapped_kwarg_still_passes():
    """**CONTROL 3, AND IT IS THE ONE THAT KEEPS THE GUARD HONEST.**

    A guard that rejected everything would be as useless as one rejecting
    nothing. Four kwargs in the estate name fields the mapping does NOT fill —
    `data_age_ticks`, `net_edge_bps`, `order_state`, `quoted_spread_bps` — and
    every one must stay legal.
    """
    kw = _kw()
    _apply_overrides(kw, {"net_edge_bps": 12.0}, None, where="test")
    assert kw["net_edge_bps"] == 12.0
    assert kw["source_available"] is True        # untouched


def test_a_genuine_declared_override_is_applied():
    """The route the ruling deliberately kept open: declare it and it works."""
    kw = _kw()
    _apply_overrides(kw, {}, {"source_available": False}, where="test")
    assert kw["source_available"] is False


def test_an_override_of_a_field_nothing_maps_is_refused():
    """Declaring a replacement for a value that was never computed."""
    with pytest.raises(HarnessOverrideRefused, match="does not fill"):
        _apply_overrides(_kw(), {}, {"nonesuch": 1}, where="test")


# ═══════════════════════════ the set is derived, not listed


def test_the_forbidden_set_is_derived_from_kw_and_not_written_down():
    """**R-002.** If the guard carried a list of mapped fields, that list and
    `kw` would be two statements of one fact, and `kw` changes on almost every
    build here."""
    source = inspect.getsource(_apply_overrides)
    assert "set(kw)" in source, "the forbidden set is not derived from kw"

    # It adapts to whatever `kw` holds, which a written list could not.
    with pytest.raises(HarnessOverrideRefused):
        _apply_overrides({"a_field_invented_for_this_test": 1},
                         {"a_field_invented_for_this_test": 2}, None,
                         where="test")


def test_instrument_is_a_parameter_and_never_forbidden():
    """**THE BUG THIS AVOIDS.** `instrument` is both a `_pipeline_eval`
    parameter and an `Evaluation` field. Treating it as mapped would make
    every legal call raise — and reading it as an override is exactly the
    false positive the audit's regex pass produced."""
    params = set(inspect.signature(_pipeline_eval).parameters)
    assert "instrument" in params

    source = pathlib.Path(
        REPO / "adaptive_apex" / "scenarios" / "apex_harness.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    mapped = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_pipeline_eval":
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Assign) and len(sub.targets) == 1
                        and getattr(sub.targets[0], "id", None) == "kw"
                        and isinstance(sub.value, ast.Call)):
                    mapped |= {k.arg for k in sub.value.keywords if k.arg}
    assert "instrument" not in mapped
    assert len(mapped) == 47, (
        f"the mapping now fills {len(mapped)} fields, not 47 — the audit's "
        "figure has moved and the guard's reach with it")
    # **RE-PINNED 46 -> 47 on 2026-08-21**: `depth_available_gbp`, declared on
    # `Evaluation` since M11 and dead ever since. It gained a producer
    # (`data_vendors/order_book.py` via `RuntimePipeline.book_observer`) and
    # its mapping in the SAME act, on the rule this file's previous entry
    # states.
    assert "depth_available_gbp" in mapped, (
        "the depth field is unmapped again — C3-2, C3-4 and G4-1's class-3 "
        "limb all read it, and unmapped it returns the dataclass default "
        "forever")
    # **RE-PINNED 44 -> 46 on 2026-08-21**, with the evidence that moved it.
    # `adaptive_proposal_id` and `adaptive_applied` were added to
    # `PipelineResult` and mapped in the SAME act (D7, Act 3), which is what
    # `test_mapping_completeness.py` demanded the moment the fields appeared —
    # it failed with exactly these two names before this line changed.
    #
    # A RISE here is the honest direction: the guard measures the mapping's
    # REACH, and two more fields reaching `Evaluation` is more surface
    # covered, not less. A FALL would mean a field stopped being mapped and
    # is the case worth reading twice.
    assert {"adaptive_proposal_id", "adaptive_applied"} <= mapped, (
        "the two D7 fields are no longer mapped — F7's oracles would read the "
        "dataclass default forever, which is the vacuous pass this guard and "
        "`test_mapping_completeness.py` both exist to catch")


# ═══════════════════════════ the estate, after the deletion


def test_no_call_site_overrides_a_mapped_field_undeclared():
    """The audit's enumeration, kept as a standing check.

    `_b3_2`'s `source_available=True` was the only one and is deleted
    (ruling 3). If another appears, it raises at run time — this makes it
    visible at suite time instead.
    """
    params = {"r", "tick", "pipeline", "instrument", "market_event",
              "on_result", "override", "res", "requested", "gates"}
    files = ["adaptive_apex/scenarios/apex_harness.py",
             "adaptive_apex/scenarios/apex_harness_m11.py"]

    source = pathlib.Path(REPO / files[0]).read_text(encoding="utf-8")
    tree = ast.parse(source)
    mapped = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_pipeline_eval":
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Assign) and len(sub.targets) == 1
                        and getattr(sub.targets[0], "id", None) == "kw"
                        and isinstance(sub.value, ast.Call)):
                    mapped |= {k.arg for k in sub.value.keywords if k.arg}

    offenders = []
    for rel in files:
        t = ast.parse(pathlib.Path(REPO / rel).read_text(encoding="utf-8"))
        for node in ast.walk(t):
            if (isinstance(node, ast.Call)
                    and getattr(node.func, "id", None) == "_pipeline_eval"):
                for k in node.keywords:
                    if k.arg and k.arg not in params and k.arg in mapped:
                        offenders.append((rel, node.lineno, k.arg))

    assert not offenders, (
        f"undeclared overrides of mapped fields: {offenders}. Declare them "
        "with override={...} or delete them.")
