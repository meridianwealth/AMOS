r"""HC-39a: a finding is keyed on the defect, and its recurrence is counted.

The row's pin, verbatim from the build order: **"the same defect on two
different run days resolves to ONE id and ONE work order whose persistence
count is 2; and a genuinely new defect still gets a new id."** All three
clauses are below.

THE MEASUREMENT THAT STATES THE DEFECT
========================================
Taken 2026-09-25 over `data/health/harness_ledger.jsonl`, before the fix:

      0 of 536      finding ids ever seen on two different run days
      536 of 536    sightings where the id's date equalled the run date
      692 of 730    findings on disk carry a dated id
      64            distinct defects those 692 rows actually are

**The first number is the defect stated as sharply as it can be.** It is not
evidence that defects do not recur; it is proof that recurrence was
structurally unrepresentable. The ledger was recording it faithfully into a
key that could not express it.

THE MIRROR-IMAGE FAILURE, WHICH THIS SUITE ALSO GUARDS
========================================================
Removing the date and changing nothing else trades one bug for its opposite:
`full_assurance` persists a finding only when its id is not already `known`,
so a recurring defect would be filed once and silently skipped forever after.
That is why persistence is counted and why `test_a_recurring_defect_is_counted_not_swallowed`
exists.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from adaptive_apex.health.capability import capability_finding
from adaptive_apex.health.finding import (
    DATE_IN_ID, Finding, stable_finding_id,
)
from adaptive_apex.health.finding_persistence import (
    dated_ids, persistence_of, sightings, with_persistence,
)
from adaptive_apex.health.ledger import CheckReceipt

REPO_ROOT = Path(__file__).resolve().parent.parent

#: **DISCOVERED, NOT LISTED — and the first draft listed them and was wrong.**
#: It named five modules; a sweep found a SIXTH,
#: `adaptive_apex/health/checkers/grounded.py`, building
#: `F-{run_on}-GROUNDED-{emitter}` outside the list. A hand-written list of
#: places a defect can occur is the same thing as a hand-maintained DONE
#: list, and it fails the same way — `CLAUDE.md` states the principle for the
#: capability inventory: *"unlike a written list it cannot go stale and tell
#: you the opposite."*
#:
#: The enforcement is static because a runtime validator cannot be used: 692
#: rows already on disk carry dated ids and must keep replaying, which
#: `test_historical_dated_rows_still_replay` holds in place.
SEARCH_ROOT = REPO_ROOT / "adaptive_apex"


def _construction_lines():
    """Every line in the package that BUILDS a finding id from an f-string."""
    out = []
    for path in sorted(SEARCH_ROOT.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        for n, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace")
                .splitlines(), 1):
            if 'finding_id=f"' in line or "finding_id=f'" in line:
                out.append((path.relative_to(REPO_ROOT).as_posix(), n, line))
    return out

DECISION = {"choice": "separate", "what": "w", "why": "y", "how": "h",
            "next_test": "t"}


def _receipt(run_on: str, finding_id: str, qid: str = "CAP.G5.x"):
    return CheckReceipt(
        run_on=run_on, seed=None, component_no=50, checker="CAPABILITY",
        component_label="Harness itself", question_id=qid, outcome="AMBER",
        detail="symptom", inputs_note="note", finding_id=finding_id)


# --------------------------------------------------------------------------
# THE PIN — all three clauses
# --------------------------------------------------------------------------

def test_the_same_defect_on_two_run_days_is_one_id():
    a = capability_finding("2026-09-25", "fact:instrument_universe", "G5",
                           "symptom", ["e"], DECISION)
    b = capability_finding("2026-10-01", "fact:instrument_universe", "G5",
                           "symptom", ["e"], DECISION)
    assert a.finding_id == b.finding_id
    assert not DATE_IN_ID.search(a.finding_id)


def test_that_one_id_carries_a_persistence_of_two():
    """The second clause, and it is the half that is easy to forget."""
    fid = stable_finding_id("CAP", "fact:instrument_universe")
    receipts = [_receipt("2026-09-25", fid), _receipt("2026-10-01", fid)]
    assert persistence_of(fid, receipts) == 2


def test_a_genuinely_new_defect_still_gets_a_new_id():
    """Third clause. Without it the fix could be satisfied by one constant."""
    a = capability_finding("2026-09-25", "fact:instrument_universe", "G5",
                           "symptom", ["e"], DECISION)
    b = capability_finding("2026-09-25", "fact:hunt_config", "G5",
                           "symptom", ["e"], DECISION)
    assert a.finding_id != b.finding_id


def test_a_recurring_defect_is_counted_not_swallowed():
    """**THE MIRROR-IMAGE FAILURE.** Stable ids alone would hide recurrence.

    `full_assurance` skips a finding whose id is already known, so without a
    counted persistence the second night's sighting leaves no trace at all —
    the opposite of the bug being fixed, and just as invisible.
    """
    f = capability_finding("2026-09-25", "fact:market_cache", "G5",
                           "symptom", ["e"], DECISION)
    receipts = [_receipt("2026-09-25", f.finding_id),
                _receipt("2026-09-26", f.finding_id),
                _receipt("2026-09-27", f.finding_id)]
    counted = with_persistence([f], receipts)
    assert counted[0].persistence == 3


# --------------------------------------------------------------------------
# WHAT UNCOUNTED MEANS
# --------------------------------------------------------------------------

def test_an_unseen_id_is_uncounted_and_never_zero():
    """None is a distinct answer, and reporting 0 would be a false claim.

    Zero sightings would assert the defect is gone. An id the ledger has
    never carried has not been measured.
    """
    assert persistence_of("F-CAP-never-emitted", []) is None
    f = capability_finding("2026-09-25", "fact:nothing", "G5", "symptom",
                           ["e"], DECISION)
    assert with_persistence([f], [])[0].persistence is None


def test_several_receipts_in_one_night_are_one_day_not_several():
    """Measured: one defect raised fourteen receipts in a single night.

    Counting receipts would have read that one night as a fortnight, and the
    escalation rung above it would have fired on a day that never happened.
    """
    fid = stable_finding_id("CAP", "fact:regime_dials")
    receipts = [_receipt("2026-09-25", fid, f"CAP.G5.q{i}") for i in range(14)]
    assert persistence_of(fid, receipts) == 1
    assert sightings(receipts)[fid] == ["2026-09-25"]


def test_a_counted_persistence_is_not_overwritten():
    """`receipt_findings` computes its own from the defect key, which is a
    better source than the id — it groups a condition appearing under
    several components. That count must survive this pass."""
    fid = stable_finding_id("MECH", "CORRECT", "q1")
    f = Finding(
        finding_id=fid, run_on="2026-09-01", seed=None, component_no=1,
        component_label="x", loop="CROSS-CUTTING", lens="CORRECT",
        symptom="s", question_ids=["q1"], evidence=["e"], likely_cause="c",
        fix_class="C", safe_change_envelope="none",
        verification_required=sorted(
            __import__("adaptive_apex.health.finding", fromlist=["x"])
            .REQUIRED_VERIFICATION),
        do_not=[], persistence=7)
    assert with_persistence([f], [_receipt("2026-09-25", fid)])[0].persistence == 7


# --------------------------------------------------------------------------
# THE ENFORCEMENT — static, because a runtime validator cannot be used
# --------------------------------------------------------------------------

#: A date entering a key, in the two shapes the estate actually wrote:
#: interpolating the run date, or leading the id with an interpolation.
DATED_CONSTRUCTION = re.compile(r"\{run_on\}|\{[a-z_]*date[a-z_]*\}|F-\{")


def test_no_construction_site_anywhere_builds_a_dated_id():
    """The seventh site, refused before it is written.

    Scans the package rather than a list, because the list was wrong: it
    named five and there were six.
    """
    bad = [f"{rel}:{n} {line.strip()}"
           for rel, n, line in _construction_lines()
           if DATED_CONSTRUCTION.search(line)]
    assert not bad, "a finding id is built from a date:\n  " + "\n  ".join(bad)


def test_the_scan_actually_finds_construction_sites():
    """A scan that matched nothing would report a clean package.

    The zero above is worth nothing unless the search reaches real code —
    the same reason the handover names: test a probe on a case where it MUST
    fire before trusting its zero.
    """
    found = _construction_lines()
    assert len(found) >= 2, found
    files = {rel for rel, _, _ in found}
    assert "adaptive_apex/health/receipt_findings.py" in files


def test_the_probe_fires_on_a_planted_dated_id():
    """The other half of trusting a zero: the pattern must match the defect.

    Both shapes are the ones this estate really wrote — `grounded.py` used
    the first and the CAPABILITY path the second.
    """
    assert DATED_CONSTRUCTION.search(
        'finding_id=f"F-{run_on}-GROUNDED-{emitter}",')
    assert DATED_CONSTRUCTION.search(
        '''finding_id=f"F-{run_on}-CAP-{name}",''')
    assert not DATED_CONSTRUCTION.search(
        'finding_id=f"F-MECH-{checker}-lens.silent",')
    assert DATE_IN_ID.search("F-2026-09-09-CAP-fact:x")
    assert not DATE_IN_ID.search(stable_finding_id("CAP", "fact:x"))


def test_dated_ids_reports_tonights_findings_not_the_store():
    """Historical rows legitimately carry dated ids and are not a defect."""
    old = Finding(
        finding_id="F-2026-09-09-CAP-fact:x", run_on="2026-09-09", seed=None,
        component_no=50, component_label="Harness itself",
        loop="CROSS-CUTTING", lens="CAPABILITY", symptom="s",
        question_ids=["CAP.G5"], evidence=["e"], likely_cause="c",
        fix_class="G", safe_change_envelope="none",
        verification_required=sorted(
            __import__("adaptive_apex.health.finding", fromlist=["x"])
            .REQUIRED_VERIFICATION),
        do_not=[], gap_class="G5", decision=DECISION)
    assert dated_ids([old]) == ["F-2026-09-09-CAP-fact:x"]
    fresh = capability_finding("2026-09-25", "fact:x", "G5", "s", ["e"],
                               DECISION)
    assert dated_ids([fresh]) == []


def test_historical_dated_rows_still_replay():
    """The reason there is no runtime validator, asserted rather than assumed.

    If constructing a Finding with a dated id raised, `FindingStore.findings()`
    would fail on the 692 rows already on disk and every dedupe would break.
    """
    old = Finding(
        finding_id="F-2026-09-09-CAP-fact:x", run_on="2026-09-09", seed=None,
        component_no=50, component_label="Harness itself",
        loop="CROSS-CUTTING", lens="CAPABILITY", symptom="s",
        question_ids=["CAP.G5"], evidence=["e"], likely_cause="c",
        fix_class="G", safe_change_envelope="none",
        verification_required=sorted(
            __import__("adaptive_apex.health.finding", fromlist=["x"])
            .REQUIRED_VERIFICATION),
        do_not=[], gap_class="G5", decision=DECISION)
    assert old.finding_id.startswith("F-2026-09-09")
    assert old.persistence is None
