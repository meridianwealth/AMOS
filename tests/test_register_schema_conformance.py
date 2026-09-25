r"""REG-37c: the register's schema, and the rule that a row is ONE LINE.

The row's pin is **"every new row is one line and names its Source"**.

WHAT WAS ALREADY TRUE, MEASURED BEFORE BUILDING
=================================================
`REG-37c` proposed eleven fields against a five-field schema. **Nine of the
eleven already exist** — the live table carries twelve columns, the eleven
plus `Seq`, which addendum 410 added afterwards. `Readiness` is the one
proposed field absent, and `Tier` stands in its place by a later act.

**So this row's remaining gap is not the fields. It is the two constraints
nothing enforced:**

      ONE LINE        measured 2026-09-25: 36 of 59 Item cells exceed 120
                      characters, median 133, longest 673. That is R-002
                      inside the register - the narrative already lives in
                      the Source addendum and the row RESTATES it, and a
                      restatement is a copy that drifts
      NAMES A SOURCE  already true of all 59 rows. Asserted anyway: a
                      property that holds by luck and a property that is
                      checked are different things

THE VERDICT IS NOT COPIED BACK INTO THE REGISTER
==================================================
`REG-37c`'s proposed Status vocabulary includes `BUILT-AND-VERIFIED` and
`CLAIMED-NOT-VERIFIED` — but those are what `REG-36a` COMPUTES from git.
Writing a computed verdict into the register would be a second copy of one
fact, which is the defect the whole programme exists to fix. **So the
register carries the CLAIM (`BUILT`, with its date and addendum) and the
tool carries the VERDICT.** The vocabulary below is claims only.

IT RATCHETS RATHER THAN DEMANDING A MIGRATION
===============================================
Compressing a row is a judgement about what the row means, and for the
governance-owned rows that is re-adjudication — `REG-37c`'s own words:
*"Compressing a governance row is re-adjudicating it."* So the over-long
count may SHRINK and may not GROW, every new row conforms, and the migration
stays the governance-owned audit it already is.
"""

from __future__ import annotations

import pytest

from adaptive_apex.governance.id_registry import (
    ISSUANCE_SITES, build_index, vault_present,
)

pytestmark = pytest.mark.skipif(
    not vault_present(),
    reason="vault not mounted; these read 05-build/ and skip by absence only",
)

#: `REG-37c`'s eleven fields, plus `Seq` from addendum 410. Asserted by NAME:
#: `scripts/check_claim.py` read this table by column INDEX and printed the
#: Seq where the id belongs, for as long as the schema had moved under it.
EXPECTED_FIELDS = (
    "Seq", "id", "Item", "Owner", "Status", "Blocked on", "Tier",
    "Workstream", "Milestone", "Pinned by", "Verified by", "Source",
)

#: One line, no narrative. `REG-37c` states the figure.
ITEM_MAX_CHARS = 120

#: MEASURED 2026-09-25 after compressing the seven rows built that day, which
#: is why it is 33 and not the 36 the row records. **Only rows written by the
#: session that compresses them may be compressed**; the rest is the
#: governance-owned audit.
OVERLONG_ITEM_BASELINE = 33

#: CLAIMS a row may make about itself. Not verdicts — see the docstring.
STATUS_VOCABULARY = (
    "OPEN", "OPEN-NOT-BLOCKING", "BLOCKED", "BUILT", "DEFERRED", "CLOSED",
    "STRUCK", "RESOLVED", "WITHDRAWN",
)

#: MEASURED 2026-09-25: one row reads `PROPOSED MOVED AND CORRECT`, which is
#: a sentence rather than a status. Ratcheted, not rewritten — it is `CP-J13`,
#: whose GRADE is explicitly not engineering's to set.
NONCONFORMING_STATUS_BASELINE = 1


@pytest.fixture()
def live_rows():
    key = ISSUANCE_SITES[0].key
    return [i for i in build_index().issuances if i.site_key == key]


def test_the_live_table_carries_the_declared_fields_by_name(live_rows):
    assert ISSUANCE_SITES[0].header == EXPECTED_FIELDS


def test_every_row_names_its_source(live_rows):
    """The half of the pin that already held. Checked, not assumed.

    The Source is where the narrative lives, which is the whole reason the
    Item cell is allowed to be one line.
    """
    missing = [i.qualified for i in live_rows
               if not i.cell("Source").strip(" -—")]
    assert not missing, missing


def test_the_overlong_item_count_may_shrink_and_not_grow(live_rows):
    """The other half, as a ratchet.

    A row whose Item cell is an essay is the register restating its own
    Source addendum. The count may only fall.
    """
    over = [(i.qualified, len(i.cell("Item"))) for i in live_rows
            if len(i.cell("Item")) > ITEM_MAX_CHARS]
    assert len(over) <= OVERLONG_ITEM_BASELINE, (
        f"{len(over)} rows exceed {ITEM_MAX_CHARS} chars against a baseline "
        f"of {OVERLONG_ITEM_BASELINE}. Put the narrative in the addendum the "
        f"Source names: " + ", ".join(f"{q} ({n})" for q, n in
                                      sorted(over, key=lambda t: -t[1])[:5])
    )


def test_every_row_built_today_is_one_line(live_rows):
    """The forward half, stated where it cannot be satisfied by a ratchet.

    A ratchet alone permits one long row for every row compressed. Every row
    carrying a BUILT claim was written under this rule and must obey it.
    """
    offenders = [(i.qualified, len(i.cell("Item"))) for i in live_rows
                 if "BUILT" in i.cell("Status")
                 and len(i.cell("Item")) > ITEM_MAX_CHARS]
    assert not offenders, offenders


def test_the_status_column_is_a_claim_from_a_declared_vocabulary(live_rows):
    """Ratcheted, because one row's status is not engineering's to set."""
    off = [(i.qualified, i.cell("Status")[:40]) for i in live_rows
           if not i.cell("Status").lstrip("* ").startswith(STATUS_VOCABULARY)]
    assert len(off) <= NONCONFORMING_STATUS_BASELINE, off


def test_no_row_copies_back_a_computed_verdict(live_rows):
    """`BUILT-AND-VERIFIED` is git's answer, not the register's.

    A verdict written into the register is a second copy of one fact, and it
    would go stale the moment the commit it rests on is rewritten or the file
    it names moves. `tools/done_index.py` computes it on demand instead.
    """
    copied = [i.qualified for i in live_rows
              if "BUILT-AND-VERIFIED" in i.cell("Status")
              or "CLAIMED-NOT-VERIFIED" in i.cell("Status")]
    assert not copied, (
        f"{copied} copied a computed verdict into the register; the Status "
        "column carries the CLAIM and tools/done_index.py carries the verdict")


def test_a_built_claim_names_what_verified_it(live_rows):
    """`Verified by` empty with Status BUILT is `REG-37c`'s own definition
    of CLAIMED-NOT-VERIFIED, so it must never be empty on a BUILT row."""
    for i in live_rows:
        if "BUILT" in i.cell("Status"):
            assert i.cell("Verified by").strip(" -—"), i.qualified
