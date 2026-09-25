r"""REG-37: one register. The other files are RENDERS and say so themselves.

The row's pin is **"one pointer per question; the :33/:606 collision cannot
recur"**. Two `CLAUDE.md` pointers both answered *"what is blocking"* and
named different files — which the build order diagnoses correctly as *"not a
routing bug to be split into two disjoint questions"* but *"the symptom of
there being two registers at all."*

**RENDERS WAS CHOSEN OVER RETIREMENT.** Addendum 408 blessed finishing it
either way and left the choice to engineering. Retirement is the
irreversible option and buys nothing renders do not, so nothing is deleted.

WHAT IS AND IS NOT TESTED HERE, STATED
========================================
**Not tested: that no two pointers mean the same thing.** Deciding whether
two English questions are the same question is language judgement, and
`REG-35e`'s break-test refuted exactly that: a gate over words was silent on
all six real cases. A test that tried it would be a worse version of a
problem this estate has already solved structurally.

**Tested instead: that there is structurally only one register.** Three
things carry it, and together they are stronger than any phrasing check:

  1. only the live table is OPEN for issuance — `REG-40`'s own guarantee,
     re-asserted here from this row's angle
  2. every other `05-build` register file declares itself subordinate, IN
     ITS OWN WORDS, already on disk
  3. the filters the item lists all resolve against ONE table

A future edit that turned a view back into a parallel register would have to
delete its own subordination notice to do it, and (2) is what notices that.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance.id_registry import (
    DEFAULT_VAULT, ISSUANCE_SITES, SpaceStatus, build_index, vault_present,
)

pytestmark = pytest.mark.skipif(
    not vault_present(),
    reason="vault not mounted; these read 05-build/ and skip by absence only",
)

BUILD_DIR = DEFAULT_VAULT / "05-build"

#: Each subordinate file, and the phrase IT ALREADY CARRIES saying so. Quoted
#: from the file rather than invented, so the test verifies a declaration the
#: estate made and not one this test imposed.
SUBORDINATION = {
    "cost-and-paper-build-order.md":
        "THIS FILE IS A VIEW. THE LEDGER IS THE RECORD.",
    "m14-stage1-items.md":
        "SUPERSEDED ON THE DAY IT WAS CREATED",
    "retired-items.md":
        "closed, and moved out of",
}

#: The five questions the item says fall out of columns, and the column each
#: needs. If a column named here stops existing, the filter silently returns
#: everything — which reads like an answer.
FILTERS = ("Owner", "Blocked on", "Workstream", "Milestone", "Tier")


@pytest.fixture()
def index():
    return build_index()


def test_only_one_site_is_open_for_issuance(index):
    """The structural form of "one register", from this row's angle."""
    from adaptive_apex.governance.id_registry import NAMESPACE_BY_PREFIX
    open_sites = [s for s in ISSUANCE_SITES if not s.closed]
    assert len(open_sites) == 1, [s.key for s in open_sites]
    assert open_sites[0].register == "open-items.md"
    # And the spaces it issues into are the only OPEN ones.
    open_spaces = {p for p, n in NAMESPACE_BY_PREFIX.items()
                   if n.status is SpaceStatus.OPEN}
    issued_live = {i.prefix for i in index.issuances
                   if i.site_key == open_sites[0].key}
    assert issued_live <= open_spaces


@pytest.mark.parametrize("name,phrase", sorted(SUBORDINATION.items()))
def test_every_other_build_file_declares_itself_subordinate(name, phrase):
    """Verified against the file, not asserted about it.

    The quote must literally appear — the same standard
    `adaptive_apex/governance/citation_check.py` holds an addendum to, and
    for the same reason: a citation nobody can check is an assertion.
    """
    path = BUILD_DIR / name
    assert path.is_file(), name
    body = " ".join(path.read_text(encoding="utf-8",
                                   errors="replace").split())
    assert phrase in body, (
        f"{name} no longer declares itself subordinate to the register. "
        f"Either the notice was removed or the file became a second "
        f"register again, and REG-37 is reopened.")


def test_every_filter_the_item_names_is_a_real_column():
    for column in FILTERS:
        assert column in ISSUANCE_SITES[0].header, column


def test_the_register_answers_the_five_questions_from_one_table(index):
    """Outstanding, mine, startable, this track, done-when — all one read."""
    key = ISSUANCE_SITES[0].key
    rows = [i for i in index.issuances if i.site_key == key]
    assert rows
    assert {i.cell("Owner") for i in rows} >= {"engineering", "Hussain"}
    assert {i.cell("Tier") for i in rows} >= {"1", "2", "3"}
    assert len({i.cell("Workstream") for i in rows}) > 3
    for i in rows:
        assert i.cell("Pinned by"), f"{i.qualified} has no done-when"


#: Where a row that is finished goes. Not a register; a destination.
RETIREMENT_STORE = "retired-items.md"


def test_the_register_is_the_only_file_carrying_live_rows(index):
    """A row a session must act on lives in one file. Measured, not assumed.

    **THREE STATES HAD TO BE SEPARATED BEFORE THIS TEST WAS RIGHT, and the
    first draft conflated them.** It asked only whether an issuance was
    ACTIVE — meaning not struck — and flagged six rows that are all correct:

        RETIRED     `CP-G1`, `CP-G2`, `CP-Q3`, `CP-Q4`, `REG-42` sit in
                    `retired-items.md`. A retired row is not struck; it is
                    finished, and the retirement store is a destination
                    rather than a second register
        RESTATED    `M14-38` is stated at length in the M14 file AND carried
                    as a register row, which that file says in its own words.
                    One item in two places is not two registers

    Struck, retired and restated are three different things, and only a
    fourth state — a live row issued somewhere other than the register —
    would reopen `REG-37`. That is what this now asks.
    """
    key = ISSUANCE_SITES[0].key
    from adaptive_apex.governance.id_registry import NAMESPACE_BY_PREFIX
    in_register = {i.qualified for i in index.issuances if i.site_key == key}
    stray = [i for i in index.issuances
             if i.site_key != key
             and i.is_active
             and i.register != RETIREMENT_STORE
             and i.qualified not in in_register
             and i.prefix in NAMESPACE_BY_PREFIX
             and NAMESPACE_BY_PREFIX[i.prefix].status is SpaceStatus.OPEN]
    assert not stray, (
        "a live row is issued outside the register: "
        + str([(i.qualified, i.register, i.line) for i in stray]))
