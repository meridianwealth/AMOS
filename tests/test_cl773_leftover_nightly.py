"""CL-773 (F91, HC-LEFTOVER-NIGHTLY / register I61): the nightly reads EVERY
finished row's LEFTOVERS block, not only each closed cluster's closing
addendum, and an id is good only while it still RESOLVES.

FIX_DRILL.md's 2026-10-13 addition, rule 4: *"The nightly reads the block and
reopens a finished row holding an untagged line or a dead id."* Before CL-773
the nightly re-verified one addendum per CLOSED cluster, so a block in any
other addendum (a dated note, a row finished mid-cluster, a release) was never
read, and `known_cl` asked only whether an id was ever issued.

Register I61: the question *"runs in shadow until the detector gate admits
it"*, so it NAMES (kind LEFTOVER_LOST); it reopens nothing.
research/R-CL772-773-leftover-claims.md.
"""
from __future__ import annotations

from adaptive_apex.health import assignment_health as AH


def _ledger(*blocks):
    return "\n".join(blocks) + "\n"


B_OLD = "## Addendum 699 — before the rule (2026-10-12)\n\nLEFTOVERS: an untagged thing\n"
B_CLEAN = "## Addendum 800 — F9 `X` (2026-10-20)\n\nLEFTOVERS: a reader — `CL-901`\n"
B_UNTAGGED = "## Addendum 801 — F9 `X` dated note (2026-10-21)\n\nLEFTOVERS: the cause is not located\n"
B_DEAD = "## Addendum 802 — F9 `X` (2026-10-22)\n\nLEFTOVERS: moved on — `CL-904`\n"
B_MISRULE = "## Addendum 803 — F9 `X` (2026-10-23)\n\nLEFTOVERS: D1 or D2 — `RULING CL-900`\n"


def _find(ledger):
    return AH.leftover_findings(ledger, known_cl={"CL-900", "CL-901", "CL-904"}.__contains__,
                                active_f={"CL-900": True, "CL-901": True, "CL-904": False}.get,
                                ruling_f={"CL-900": False, "CL-901": True}.get)


def test_kind_is_declared():
    assert "LEFTOVER_LOST" in AH.KINDS


def test_plant_an_untagged_line_in_any_addendum_is_named():
    f = _find(_ledger(B_CLEAN, B_UNTAGGED))
    assert [x["kind"] for x in f] == ["LEFTOVER_LOST"]
    assert f[0]["cluster"] == "addendum-801" and "untagged" in f[0]["detail"]


def test_plant_an_id_since_struck_is_named():
    f = _find(_ledger(B_DEAD))
    assert len(f) == 1 and "CL-904" in f[0]["detail"]


def test_plant_a_ruling_tag_the_sitting_cannot_see_is_named():
    f = _find(_ledger(B_MISRULE))
    assert len(f) == 1 and "RULING CL-900" in f[0]["detail"]


def test_twin_a_fully_tagged_live_block_is_quiet():
    assert _find(_ledger(B_CLEAN)) == []


def test_twin_a_block_before_the_rule_is_not_read():
    """addendum 700 ruled the tags; a block written before it was under no tag rule"""
    assert _find(_ledger(B_OLD, B_CLEAN)) == []


def test_findings_name_the_addendum_session_when_the_heading_carries_one():
    led = _ledger("## Addendum 805 — F9 `X` (session A7, 2026-10-24)\n\nLEFTOVERS: lost\n")
    f = _find(led)
    assert f and f[0]["session"] == "A7"


def test_shadow_receipt_reads_skipped_and_never_reopens():
    """the question names; register I61 keeps it in shadow until the gate admits it"""
    res = {"findings": _find(_ledger(B_UNTAGGED)), "checked": ["F9-X"],
           "waiting_on_ruling": [], "half_finished": []}
    rs = AH.receipts_from("2026-11-18", res, shadow=True)
    lost = [r for r in rs if ".LEFTOVER_LOST." in r.question_id]
    assert lost and all(r.outcome == "SKIPPED" for r in lost)
