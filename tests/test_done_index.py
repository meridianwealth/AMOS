r"""REG-36a: a BUILT claim is verified against git, or it is not BUILT.

The build order states the mechanism in three lines and pins it in two cases:
*"a planted addendum claiming a build with no matching commit reads
CLAIMED-NOT-VERIFIED; the 32a row reads BUILT-AND-VERIFIED against
`9b0f0a2`."* Both are below.

**THE CLAIM IS READ FROM A COLUMN, NEVER FROM PROSE.** `REG-35e`'s break-test
established that a claim cannot be recognised by its words. The same finding
binds here, so the BUILT token is read from the register's own Status or
State column — a controlled vocabulary in a structured position — and the
row's free text is used only to find FILES.

`REG-36b` is the floor and it is tested here too: the structured seams this
reads are recent, so the rule binds forward and no retrofit is proposed.
"""

from __future__ import annotations

import re

import pytest

from adaptive_apex.governance.citation_check import ledger_text, split_addenda
from adaptive_apex.governance.done_index import (
    BUILT_AND_VERIFIED, CLAIMED_NOT_VERIFIED, CLAIMED_UNCOMMITTED,
    NOT_CLAIMED, _resolve, build_done_index, claimed, false_dones,
    uncommitted, verify_item,
)
from adaptive_apex.governance.id_registry import (
    ISSUANCE_SITES, Issuance, IssuanceState, build_index, vault_present,
)

pytestmark = pytest.mark.skipif(
    not vault_present(),
    reason="vault not mounted; these read 05-build/ and skip by absence only",
)


#: Taken from the declaration rather than typed, because `Site.key` truncates
#: `what` and a hand-copied key silently misses — the planted rows then read
#: NOT-CLAIMED, and three refusal tests passed while checking nothing.
LIVE_SITE = ISSUANCE_SITES[0].key


@pytest.fixture()
def ledger():
    return ledger_text()


@pytest.fixture()
def verdicts(ledger):
    return build_done_index(ledger=ledger)


# --------------------------------------------------------------------------
# THE TWO PINS, VERBATIM FROM THE BUILD ORDER
# --------------------------------------------------------------------------

def test_the_32a_row_reads_built_and_verified_against_9b0f0a2(verdicts):
    """The build order's own worked example.

    **And it is verified from 32a's OWN row, not from the hand-written DONE
    table** — which names the commit but is this tool's OUTPUT. Reading it as
    input would make the generated index verify itself against the list it
    replaces, which is circular and would pass however wrong the list was.
    """
    row = [v for v in verdicts if v.item == "CPB-32a"]
    assert row, "32a is not in the index at all"
    verdict = row[0]
    assert verdict.state == BUILT_AND_VERIFIED, verdict.why
    assert verdict.commit == "9b0f0a2", verdict.why
    assert "scripts/loop_background.py" in verdict.files


def test_a_planted_built_claim_with_no_matching_commit_is_not_verified(ledger):
    """The other pin. A BUILT claim dated after every commit cannot verify.

    The date is far enough forward that no commit can exist on or after it,
    so this cannot pass by accident on a busy day — and it reads no clock,
    which is why it is a fixed date and not `today + 1`.

    **The file it names must be committed AND clean**, or the plant reads
    CLAIMED-UNCOMMITTED instead and the refusal is never exercised. The
    first draft named a file this session was editing and did exactly that.
    `adaptive_apex/governance/authority.py` is long-standing and untouched
    here, which is the property the plant needs.
    """
    planted = Issuance(
        qualified="REG-999", prefix="REG", local="999",
        register="open-items.md", line=1, state=IssuanceState.ACTIVE,
        text="a build that never happened", qualified_at_source=True,
        site_key=LIVE_SITE,
        cells=("Z99", "REG-999", "a build that never happened", "engineering",
               "**BUILT 2099-01-01**", "none", "1", "multiplier", "all",
               "pinned", "`adaptive_apex/governance/authority.py`", "999"),
    )
    verdict = verify_item(planted, ledger)
    assert verdict.state == CLAIMED_NOT_VERIFIED
    assert "2099-01-01" in verdict.why


def test_a_built_claim_naming_no_file_at_all_is_not_verified(ledger):
    """A claim with nothing to check is not a verified claim.

    Skipping it would make the emptiest claims the safest ones, which is the
    opposite of what the item is for.
    """
    planted = Issuance(
        qualified="REG-998", prefix="REG", local="998",
        register="open-items.md", line=1, state=IssuanceState.ACTIVE,
        text="names nothing", qualified_at_source=True,
        site_key=LIVE_SITE,
        cells=("Z98", "REG-998", "names nothing", "engineering",
               "**BUILT 2026-09-25**", "none", "1", "multiplier", "all",
               "pinned", "—", "998"),
    )
    verdict = verify_item(planted, ledger)
    assert verdict.state == CLAIMED_NOT_VERIFIED
    assert "names no file" in verdict.why


def test_a_row_that_claims_nothing_is_not_claimed(ledger):
    """The third state. An OPEN row is not a failure to verify."""
    planted = Issuance(
        qualified="REG-997", prefix="REG", local="997",
        register="open-items.md", line=1, state=IssuanceState.ACTIVE,
        text="still open", qualified_at_source=True,
        site_key=LIVE_SITE,
        cells=("Z97", "REG-997", "still open", "engineering", "OPEN",
               "none", "1", "multiplier", "all", "pinned", "—", "997"),
    )
    assert verify_item(planted, ledger).state == NOT_CLAIMED


# --------------------------------------------------------------------------
# THE ESTATE AS IT STANDS
# --------------------------------------------------------------------------

def test_no_row_in_the_register_is_a_false_done(verdicts):
    """The one state that causes damage in both directions.

    A BUILT claim with no commit touching the file it names means either
    work rebuilt, or work believed done that never happened.
    """
    bad = false_dones(verdicts)
    assert not bad, "\n".join(f"{v.item} ({v.register}:{v.line}) — {v.why}"
                              for v in bad)


def test_an_uncommitted_build_is_its_own_state_not_a_false_done(verdicts):
    """**A FOURTH STATE THE ITEM DID NOT NAME, AND IT HAD TO EXIST.**

    A row is marked BUILT before the commit that proves it, because the row
    and its code go in ONE commit. Without this state the suite went red in
    the window between writing the row and committing it — a check firing on
    correct behaviour, which is what gets checks muted.

    It is not a weakening: the files must still be named, must still exist,
    and git must show real work against them. A claim whose files show
    neither a commit nor a working-tree change is still a false done, which
    `test_a_planted_built_claim_with_no_matching_commit_is_not_verified`
    proves by planting one.
    """
    for verdict in uncommitted(verdicts):
        assert verdict.files, verdict.item
        assert "working tree" in verdict.why


def test_every_built_claim_names_the_commit_that_satisfied_it(verdicts):
    """A tick a reader cannot follow is an assertion, not evidence.

    `adaptive_apex/health/ledger.py` states the estate's rule for this:
    *"A check that leaves no receipt is an assertion."*
    """
    for verdict in claimed(verdicts):
        if verdict.state == BUILT_AND_VERIFIED:
            assert verdict.commit, verdict.item
            assert verdict.files, verdict.item
        else:
            assert verdict.state in (CLAIMED_UNCOMMITTED,
                                     CLAIMED_NOT_VERIFIED), verdict.state


def test_the_index_is_generated_over_the_whole_register(verdicts):
    """If it silently covered nothing it would report no false dones."""
    assert len(verdicts) > 100
    assert len(claimed(verdicts)) >= 6


# --------------------------------------------------------------------------
# PATH RESOLUTION — the defect that made the check wrong in the worst direction
# --------------------------------------------------------------------------

def test_a_bare_basename_resolves_because_that_is_how_rows_write_paths():
    """Item 32a names `loop_background.py`, which lives under `scripts/`.

    Without this the row read as naming NO file and 32a reported
    CLAIMED-NOT-VERIFIED against a build that really had landed — **a false
    FALSE-DONE, which sends the next session to rebuild work that exists.**
    That is the exact damage the item was written to stop, committed by the
    item's own check.
    """
    assert _resolve("loop_background.py") == "scripts/loop_background.py"
    assert _resolve("id_registry.py") == "adaptive_apex/governance/id_registry.py"


def test_an_ambiguous_basename_is_refused_rather_than_picked():
    """`__init__.py` names dozens of files. None of them is the answer."""
    assert _resolve("__init__.py") is None


def test_a_path_outside_the_code_roots_is_not_a_code_file():
    assert _resolve("does_not_exist_anywhere.py") is None


# --------------------------------------------------------------------------
# REG-36b — THE HONEST FLOOR, AND THE TWO LINES MADE MANDATORY
# --------------------------------------------------------------------------

RULINGS_LINE = re.compile(r"^RULINGS[.:]", re.M | re.I)
FILES_LINE = re.compile(r"^FILES[.:]", re.M | re.I)

#: The convention becomes a rule here rather than at 1. MEASURED 2026-09-25:
#: every addendum from 402 onward carries both lines, so 402 is where the
#: habit became unbroken — chosen from the data, not picked to be safe.
#: Retrofitting the addenda below it is NOT proposed; the build order's own
#: words are that claiming a retrofit *"would be the bigger error"*.
MANDATORY_FROM = 402


def test_every_addendum_from_the_baseline_carries_rulings_and_files(ledger):
    """`REG-36b`'s cheap half — the seams `REG-36a` reads.

    This is what makes the generated index possible at all: a done-claim can
    only be verified against files, and the FILES line is where an addendum
    says which.
    """
    missing = []
    for addendum in split_addenda(ledger):
        if addendum.number < MANDATORY_FROM:
            continue
        if not RULINGS_LINE.search(addendum.text):
            missing.append(f"{addendum.number}: no RULINGS line")
        if not FILES_LINE.search(addendum.text):
            missing.append(f"{addendum.number}: no FILES line")
    assert not missing, "\n".join(missing)


#: `D08 REG-36c`, 2026-10-01 — the floor of the structured-seam era. From this
#: addendum onward EVERY addendum carries a line-anchored `RULINGS` seam: 88 of
#: 88 when it was measured. It is a HISTORICAL boundary, not a decaying figure —
#: #378 is already written and cannot move — so it is a literal rather than a
#: re-measurement, and improving discipline can only extend the run, never
#: shorten it.
STRUCTURED_SEAM_FLOOR = 378

#: Below this, the seam is effectively absent: 1 of 300 before #365. The
#: generator must not claim these are indexable.
STRUCTURED_SEAM_PREHISTORY_CEILING = 365


def test_the_structured_seam_era_has_TOTAL_forward_coverage_from_its_floor(
        ledger):
    """**`D08 REG-36c`: the re-measurement `REG-36b`'s caveat asked for, and
    the guard re-expressed against what it found.**

    *(Supersedes `test_the_structured_seam_rate_is_measured_and_is_not_the_
    stated_quarter`, which asserted `anchored * 5 < total` — under a fifth of
    ALL addenda. It went red on 2026-09-30 at 80/388 and the remedy its own
    docstring named was this re-measurement, not a threshold edit.)*

    **THE OLD GUARD WAS MEASURING A MIXTURE.** By era the seam rate is not a
    rate but two populations either side of a sharp change:

          before #365     1/300 = 0.3%
          from   #365    92/101 = 91.1%
          from   #378    88/88  = 100%

    The global figure is therefore set by the RATIO of the two populations, and
    every properly written addendum pushes it up. **The guard could only hold
    while the undisciplined population dominated — it went red BECAUSE the
    practice it existed to encourage took hold.** Re-pointing the threshold
    would have bought a few months and would still have been measuring a
    mixture.

    What the caveat actually claims is forward coverage, and this asserts it
    directly: from the floor, coverage is TOTAL. **This is strictly stronger
    than the old form** — it goes red when a NEW addendum omits its seam, which
    is the defect worth catching, where the old one went red when enough
    addenda included it.
    """
    missing = sorted(a.number for a in split_addenda(ledger)
                     if a.number >= STRUCTURED_SEAM_FLOOR
                     and not RULINGS_LINE.search(a.text))
    assert not missing, (
        f"addend{'um' if len(missing) == 1 else 'a'} {missing} sit at or after "
        f"the structured-seam floor #{STRUCTURED_SEAM_FLOOR} but carry no "
        "line-anchored RULINGS seam. The seam is what the done-index generator "
        "reads; an addendum without one is invisible to it. Write `RULINGS:` on "
        "its own line — `RULINGS: none` where there are none — rather than "
        "moving this floor, which is a historical fact and not a threshold")


def test_the_prehistory_is_NOT_claimed_as_indexable(ledger):
    """The other half of the caveat, and the half a forward-coverage guard
    cannot see. `REG-36b` is forward-only; this pins that the backward
    population really is unparseable, so nothing may quietly start asserting
    the generator covers it."""
    old = [a for a in split_addenda(ledger)
           if a.number < STRUCTURED_SEAM_PREHISTORY_CEILING]
    seamed = sum(1 for a in old if RULINGS_LINE.search(a.text))
    assert old, "no pre-floor addenda found — the split is suspect"
    assert seamed * 20 < len(old), (
        f"{seamed} of {len(old)} addenda before "
        f"#{STRUCTURED_SEAM_PREHISTORY_CEILING} now carry a seam. If the "
        "prehistory is being retrofitted, REG-36b's forward-only caveat is no "
        "longer the right description and the row should be re-opened")
