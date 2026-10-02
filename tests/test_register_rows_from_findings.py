r"""HC-39d: one row per finding, owner never hand-set.

Register row C06. The pin is two clauses and the second is the load-bearing
one — an owner a caller can set is an owner the caller can get wrong, and
`scripts/emit_register_rows.py` records what that costs: ten scenarios
inherited an owner who *"cannot unblock them"* (R-COV-13).
"""

from __future__ import annotations

import inspect

import pytest

from adaptive_apex.governance.id_registry import ISSUANCE_SITES
from adaptive_apex.health.finding import Finding, REQUIRED_VERIFICATION
from adaptive_apex.health.register_rows import (
    DEFAULT_WORKSTREAM, OwnerNotDerivable, ROLE_BY_FIX_CLASS, ROLE_TO_OWNER,
    WORKSTREAM_BY_LENS, emit, role_for, row_for, rows_for, unmapped_lenses,
)

DECISION = {"choice": "separate", "what": "w", "why": "y", "how": "h",
            "next_test": "t"}


def _finding(fix_class="G", lens="CAPABILITY", persistence=None) -> Finding:
    return Finding(
        finding_id="F-CAP-fact:x", run_on="2026-09-26", seed=None,
        component_no=50, component_label="Harness itself",
        loop="CROSS-CUTTING", lens=lens, symptom="a symptom sentence",
        question_ids=["CAP.G5"], evidence=["e"],
        likely_cause="G5: ownership", fix_class=fix_class,
        safe_change_envelope="none",
        verification_required=sorted(REQUIRED_VERIFICATION), do_not=[],
        gap_class="G5" if lens == "CAPABILITY" else None,
        decision=DECISION if lens == "CAPABILITY" else None,
        persistence=persistence)


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

def test_there_is_no_owner_parameter():
    """Asserted by signature. Convention is not a mechanism."""
    params = set(inspect.signature(row_for).parameters)
    assert "owner" not in params and "role" not in params
    assert params == {"finding", "tier", "milestone", "blocked_on"}


@pytest.mark.parametrize("fix_class,role,owner", [
    ("C", "engineering", "engineering"),
    ("G", "engineering", "engineering"),
    ("D", "operator", "Hussain"),
    ("R", "operator", "Hussain"),
    ("I", "Hussain", "Hussain"),
])
def test_the_owner_is_derived_from_the_fix_class(fix_class, role, owner):
    r = row_for(_finding(fix_class=fix_class))
    assert r.role == role and r.owner == owner


def test_an_unknown_fix_class_raises_rather_than_defaulting():
    """**Defaulting is how a row lands on a team that cannot act on it.**

    `emit_register_rows` carries the incident: ten scenarios inherited
    Engineering as owner and *"Engineering cannot unblock them"*.

    **Two guards, and the first one is not mine.** The record layer already
    refuses an unknown fix class at construction — a `Finding` cannot carry
    one — which is why this calls `role_for` directly. Keeping the second
    guard anyway is deliberate: `role_for` is importable and a future
    caller with a plain string would otherwise get a silent default.
    """
    from adaptive_apex.health.finding import FindingMalformed
    with pytest.raises(FindingMalformed):
        _finding(fix_class="Z")

    with pytest.raises(OwnerNotDerivable) as exc:
        role_for("Z")
    assert "no owner rule" in str(exc.value)


def test_the_owner_map_covers_exactly_the_record_layers_fix_classes():
    """A fix class the record allows and 39d's map omits would raise at
    emit time, which is late. Asserted so the two sets cannot drift."""
    from adaptive_apex.health.finding import FIX_CLASSES
    assert set(ROLE_BY_FIX_CLASS) == set(FIX_CLASSES)


def test_one_finding_yields_exactly_one_row():
    rows = rows_for([_finding(), _finding(fix_class="D")])
    assert len(rows) == 2


# --------------------------------------------------------------------------
# THE MISMATCHES, KEPT VISIBLE
# --------------------------------------------------------------------------

def test_the_operator_role_survives_a_column_that_cannot_hold_it():
    """39d says D/R -> operator; the register's Owner column has no such
    value. Both D/R and I render Hussain, and the distinction lives in
    `role` rather than being silently lost."""
    assert "operator" in set(ROLE_BY_FIX_CLASS.values())
    assert "operator" not in set(ROLE_TO_OWNER.values())
    assert row_for(_finding(fix_class="D")).role == "operator"
    assert row_for(_finding(fix_class="I")).role == "Hussain"
    assert (row_for(_finding(fix_class="D")).owner
            == row_for(_finding(fix_class="I")).owner == "Hussain")


def test_an_unmapped_lens_is_named_not_hidden_by_the_default():
    """The default exists because no lens-to-workstream derivation does.
    An unmapped lens quietly reading `multiplier` would be a guess dressed
    as a derivation."""
    assert unmapped_lenses(["CAPABILITY", "INVENTED_LENS"]) == ["INVENTED_LENS"]
    assert unmapped_lenses(sorted(WORKSTREAM_BY_LENS)) == []
    assert DEFAULT_WORKSTREAM == "multiplier"


def test_every_declared_lens_maps_to_a_workstream_the_register_uses():
    used = {"multiplier", "governance", "cost-and-paper", "data-quality",
            "m14-stage-1", "data-vendors", "live-plumbing"}
    assert set(WORKSTREAM_BY_LENS.values()) <= used


# --------------------------------------------------------------------------
# THE ROW SHAPE — asserted against the register, not restated
# --------------------------------------------------------------------------

def test_the_row_has_the_registers_own_column_count():
    """If the register's schema changes, this fails rather than emitting
    rows that no longer fit it.

    **Renamed from `..._own_twelve_columns` on 2026-10-02**, because the name
    stated a fact that stopped being true: `Order` was added after `Seq` and the
    header is thirteen wide. The count is now DERIVED from the declared site, so
    the next column cannot make this name wrong again — what the test asserts is
    that the emitter agrees with the register, which was always the point.
    """
    want = len(ISSUANCE_SITES[0].header)
    assert len(row_for(_finding()).cells()) == want
    assert row_for(_finding()).render().count("|") == want + 1
    # and the new cell is where the header says it is
    assert ISSUANCE_SITES[0].header[1] == "Order"
    assert row_for(_finding()).cells()[1] == row_for(_finding()).order


def test_a_generated_row_never_claims_built():
    """Status and Verified by come from REG-36a, which reads git. A
    generated row claims nothing — that claim belongs to whoever does the
    work, and an empty Verified by with Status BUILT is REG-37c's own
    definition of CLAIMED-NOT-VERIFIED."""
    r = row_for(_finding())
    assert r.status == "OPEN"
    assert r.verified_by == "—"
    assert "BUILT" not in r.render()


def test_the_item_cell_obeys_the_one_line_rule():
    """REG-37c: one line, <=120 chars, no narrative."""
    long = _finding()
    object.__setattr__(long, "symptom", "x" * 500)
    assert len(row_for(long).item) <= 120


def test_the_source_carries_the_finding_id_and_its_persistence():
    counted = row_for(_finding(persistence=4))
    assert "F-CAP-fact:x" in counted.source and "4 run day" in counted.source
    uncounted = row_for(_finding())
    assert "UNCOUNTED" in uncounted.source, "None must not read as zero"


# --------------------------------------------------------------------------
# IT EMITS; IT NEVER WRITES
# --------------------------------------------------------------------------

def test_emit_returns_markdown_and_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = emit(rows_for([_finding()]))
    assert out.startswith("## PROPOSED REGISTER ROWS")
    assert "no tool edits it" in out
    assert list(tmp_path.iterdir()) == [], "emitting must not write a file"


def test_emitting_nothing_says_so_rather_than_rendering_an_empty_table():
    assert "no findings" in emit([])


def test_the_module_contains_no_write_path():
    """The register is governance. A writer here would be the one thing
    this module must not have."""
    import adaptive_apex.health.register_rows as mod
    src = inspect.getsource(mod)
    for banned in ("open(", ".write_text", ".writelines"):
        assert banned not in src, f"{banned} in an emit-only module"
