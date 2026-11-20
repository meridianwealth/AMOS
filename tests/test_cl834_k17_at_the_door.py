"""F27 / CL-834: the fault door refuses K17 for a row the external protocol reference does not name.

`tests/test_protocol_lens.py::test_k17_is_a_class_twinned_and_the_nine_reference_rows_moved_to_it` pins K17 to the
rows `config/protocol_reference.yaml`'s `faults:` mapping names. The door checked only that K17 is a class, so a K17
on any other row landed and redded that pin for every session until reclassed by hand (CL-749, CL-760, CL-762,
CL-825, CL-826 in one week). Research: research/R-CL834-k17-at-the-door.md.

PLANTS (RED on the base): a draft classed K17 whose id the reference does not name is refused at validate
(CLASS_K17_UNREFERENCED), and inside the door's lock on the issued id. TWINS (GREEN before and after): K17 on a row
the reference names passes, K00:design and an ordinary class pass, and the audit of every existing row is unchanged.
"""
from __future__ import annotations


import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import fault_intake as FI

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "tools") not in sys.path:
    sys.path.insert(0, str(REPO / "tools"))


def _draft(klass):
    return FI.FaultDraft(
        fault="x", today="x", evidence="x 2026-11-20", why="x", owner="eng", needs_ruling="no",
        fault_class=klass, where="`adaptive_apex/governance/fault_intake.py` the class check",
        owner_module="adaptive_apex/governance/fault_intake.py")


def _codes(d, cl_id=None):
    return {p.code for p in FI.validate(d, cluster_keys=["_"], proposals=[], cl_id=cl_id)}


def test_cl834_plant_k17_on_a_row_the_reference_does_not_name_is_refused():
    assert "CLASS_K17_UNREFERENCED" in _codes(_draft("K17"), cl_id="CL-9999")


def test_cl834_plant_k17_with_no_id_yet_is_refused():
    assert "CLASS_K17_UNREFERENCED" in _codes(_draft("K17"))


def test_cl834_plant_the_refusal_is_fatal_and_names_the_way_out():
    p = [x for x in FI.validate(_draft("K17"), cluster_keys=["_"], proposals=[], cl_id="CL-9999")
         if x.code == "CLASS_K17_UNREFERENCED"][0]
    assert p.fatal and "K00:design" in p.message and "protocol_reference.yaml" in p.message


def test_cl834_twin_k17_on_a_row_the_reference_names_passes():
    named = sorted(FI.k17_named(REPO))
    assert "CL-97" in named
    assert "CLASS_K17_UNREFERENCED" not in _codes(_draft("K17"), cl_id="CL-97")


@pytest.mark.parametrize("klass", ["K00:design", "K05"])
def test_cl834_twin_other_classes_pass(klass):
    assert "CLASS_K17_UNREFERENCED" not in _codes(_draft(klass), cl_id="CL-9999")


def test_cl834_twin_the_pinned_k17_rows_are_exactly_rows_the_door_admits():
    """The door and the pin read one mapping: every row FAULT_CLASS holds as K17 is one the door admits."""
    from adaptive_apex.health import benchmark as bm
    k17 = {k for k, v in bm.FAULT_CLASS.items() if v == "K17"}
    assert k17 and k17 <= FI.k17_named(REPO)


def test_cl834_plant_the_issued_id_is_checked_again(monkeypatch):
    """The preview id can move before the door's lock is taken; the issued id is checked inside it."""
    monkeypatch.setattr(FI, "k17_named", lambda repo=None: {"CL-1"})
    with pytest.raises(FI.IntakeRefused, match="K17"):
        FI.check_k17_issued("K17", "CL-2", REPO)
    assert FI.check_k17_issued("K17", "CL-1", REPO) is None
    assert FI.check_k17_issued("K05", "CL-2", REPO) is None


def test_cl834_plant_the_door_checks_the_issued_id_inside_its_lock():
    import inspect
    import log_fault as LF
    src = inspect.getsource(LF.run)
    lock = src.index("with FI.door_lock(lock):")
    assert src.index("FI.check_k17_issued(", lock) > lock


def test_cl834_the_door_and_its_gate_read_one_membership_rule():
    from adaptive_apex.governance import protocol_class as PC
    assert FI.k17_named is PC.k17_named and FI.K17 == PC.K17
    assert PC.k17_admitted("K05", "CL-9999") and not PC.k17_admitted("K17", "CL-9999")
