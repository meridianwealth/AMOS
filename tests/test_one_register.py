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
    """The structural form of "one register", from this row's angle.

    **AMENDED 2026-10-05 (Hussain's ruling, quoted in the addendum that
    commits this): the premise is "one register issues WORK".** The fault log
    at the end of the same file issues FAULT ids — its own preamble: *"THIS
    IS NOT A SECOND REGISTER ... no build order, no resolutions, no plans"* —
    and had to be declared an issuance site so a register row citing a fault
    cites something (`--check CL-37` read NOTHING ISSUES IT). So: exactly one
    open site whose header is the Seq header (work), at most one open site
    whose header is the fault log's (fault ids), both in open-items.md, and
    nothing else open. A second WORK site still fails here.
    """
    from adaptive_apex.governance.id_registry import (
        FAULT_LOG_HEADER, NAMESPACE_BY_PREFIX)
    open_sites = [s for s in ISSUANCE_SITES if not s.closed]
    work = [s for s in open_sites if s.header == ISSUANCE_SITES[0].header]
    faults = [s for s in open_sites if s.header == FAULT_LOG_HEADER]
    assert len(work) == 1, [s.key for s in work]
    assert len(faults) <= 1, [s.key for s in faults]
    assert len(open_sites) == len(work) + len(faults), [s.key for s in open_sites]
    assert all(s.register == "open-items.md" for s in open_sites)
    # And the spaces they issue into are OPEN ones.
    open_spaces = {p for p, n in NAMESPACE_BY_PREFIX.items()
                   if n.status is SpaceStatus.OPEN}
    for site in open_sites:
        issued_live = {i.prefix for i in index.issuances if i.site_key == site.key}
        assert issued_live <= open_spaces, (site.key, issued_live - open_spaces)
    # The fault log issues ONLY fault ids.
    for site in faults:
        assert {i.prefix for i in index.issuances if i.site_key == site.key} <= {"CL"}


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
    from adaptive_apex.governance.id_registry import (
        FAULT_LOG_SITE, NAMESPACE_BY_PREFIX)
    in_register = {i.qualified for i in index.issuances if i.site_key == key}
    # A fault id is not a live WORK row: the fault log's own preamble says
    # so, and CL_DISPOSITION (below) is what maps each fault to its row.
    stray = [i for i in index.issuances
             if i.site_key != key
             and i.site_key != FAULT_LOG_SITE.key
             and i.is_active
             and i.register != RETIREMENT_STORE
             and i.qualified not in in_register
             and i.prefix in NAMESPACE_BY_PREFIX
             and NAMESPACE_BY_PREFIX[i.prefix].status is SpaceStatus.OPEN]
    assert not stray, (
        "a live row is issued outside the register: "
        + str([(i.qualified, i.register, i.line) for i in stray]))


# --------------------------------------------------------------------------
# THE FOLD — the cost-and-paper build order's live items became register rows
# on 2026-09-26, and these are what hold the claim.
#
# THE BLIND SPOT THEY CLOSE, MEASURED BEFORE BUILDING. The stray check above
# filters to prefixes whose space is OPEN. `CPB` is CLOSED, so on 2026-09-26
# the build order held **26 live items outside the register and that check
# passed** — the fourth state its own docstring says would reopen `REG-37`,
# in the shape it could not see. A prefix rule cannot fix it in either
# direction: forbidding live ids in a closed space flags all 47, and `CPB-35`
# is not `REG-35`, a derivation `id_registry` already records as measured
# wrong. The split was BY SUBJECT, so only a declared mapping can be right.
# --------------------------------------------------------------------------

from adaptive_apex.governance.id_registry import (        # noqa: E402
    CPB_DISPOSITION, FOLDED_DONE, FOLDED_HERE, FOLDED_STRUCK,
)

LITERALS = (FOLDED_HERE, FOLDED_STRUCK, FOLDED_DONE)


def _cpb(index):
    return [i for i in index.issuances if i.prefix == "CPB"]


def test_every_active_build_order_item_declares_its_disposition(index):
    """A build item with no register row and no literal is an item nobody owns.

    This is the half that catches the FOLD being incomplete — a new item
    written into the build order, or an old one nobody folded.
    """
    undeclared = sorted(i.local for i in _cpb(index)
                        if i.is_active and i.local not in CPB_DISPOSITION)
    assert not undeclared, (
        f"build-order items with no declared disposition: {undeclared}. "
        "Either fold the item into the register and name its row here, or "
        "declare it HISTORY, STRUCK or DONE.")


def test_every_register_id_a_disposition_names_is_a_live_register_row(index):
    """And the half that catches the fold DECAYING after it landed.

    A mapping pointing at a row that was later renamed or retired reads as a
    closed fold and is an open one. Neither file can see it; this can.
    """
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    dangling = []
    for local, disposition in sorted(CPB_DISPOSITION.items()):
        if disposition in LITERALS:
            continue
        for row in disposition.split():
            if row not in live:
                dangling.append(f"CPB-{local} -> {row}")
    assert not dangling, (
        "a disposition names a register row that is not in the register: "
        f"{dangling}")


def test_a_planted_unfolded_item_is_caught(index):
    """**THE PROBE MUST FIRE BEFORE ITS ZERO IS WORTH ANYTHING.**

    Both checks above pass today. Asserted here against a planted state, the
    way `tests/test_id_registry.py` proves its own ratchet, because a mapping
    check that cannot fail is a mapping check that is not being run.
    """
    planted = dict(CPB_DISPOSITION)
    planted.pop("34")                       # an item nobody folded
    assert "34" not in planted
    undeclared = [i.local for i in _cpb(index)
                  if i.is_active and i.local not in planted]
    assert undeclared == ["34"], undeclared

    planted = dict(CPB_DISPOSITION)
    planted["34"] = "CP-RESCORE-RENAMED"    # a row that was renamed away
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    assert planted["34"] not in live


def test_the_disposition_map_does_not_invent_items(index):
    """The other direction: a mapping for an id the build order does not issue.

    Left in when an item is deleted from the file, it reads as a fold that
    happened and describes nothing.
    """
    issued = {i.local for i in _cpb(index)}
    phantom = sorted(set(CPB_DISPOSITION) - issued)
    assert not phantom, (
        f"dispositions for ids the build order does not issue: {phantom}")


# --------------------------------------------------------------------------
# THE FAULT-LOG FOLD — one mechanism cluster per session from 2026-10-05
# (vault 05-build/fault-build-order.md). Same two directions as the CPB fold,
# with one difference stated: the CPB map had to be COMPLETE on the day it
# landed, because its file was closed. The fault log is OPEN and is folded a
# cluster at a time, so completeness is a RATCHET here — the set of active
# fault ids with no disposition may only shrink — and a fold session that
# leaves it larger has un-folded something.
# --------------------------------------------------------------------------

from adaptive_apex.governance.id_registry import CL_DISPOSITION   # noqa: E402

#: MEASURED 2026-10-05, after the second fold (L01: CL-37, CL-38; L02: CL-57,
#: CL-58, CL-59; the control CL-89), the concurrent session's CL-100, and CL-101/CL-102/CL-103
#: logged by this session (the done index's reverted-commit credit; the probe's
#: comment-stripping write; the commit technique that dropped eleven addenda):
#: 103 fault rows, 9 with a disposition, 94 without.
#:
#: **THE UNFOLDED RATCHET CANNOT BE THE WHOLE CHECK, AND A REAL SUITE RUN
#: PROVED IT THE DAY IT WAS WRITTEN.** It went RED on 2026-10-05 because the
#: concurrent session LOGGED `CL-100` before its disposition landed — correct
#: behaviour by the log's own rules, since faults keep being logged — and this
#: count cannot tell that from the defect it exists for, a fold being UNDONE.
#: Both raise it. So it stays as the PRESSURE to keep folding, and the check
#: below carries the invariant: the FOLDED count is monotone under exactly one
#: of the two, because logging a fault leaves it alone and undoing a fold
#: lowers it. Nothing is weakened; the second is strictly stronger for the case
#: the first was written for.
#: MEASURED 2026-10-06 after the L08 fold, and it is UNCHANGED at 87 for a
#: reason rather than by not looking: four faults were logged that day
#: (CL-107 by the L08 cluster, CL-108..110 by the concurrent session) and all
#: four were folded in the SAME act, so each entered both sets at once and
#: neither side of the ratchet moved. A logged-and-folded fault is invisible
#: to this count; the FOLDED count below is what sees it.
#: ~~UNFOLDED_CL_BASELINE = 66~~   # LOWERED 2026-10-07 by the L22 / F08 fold
#: LOWERED 2026-10-07 by the L26 / F25 fold (CL-115, addendum 629).
#: MEASURED with `build_index()` AFTER session -f2's CL-116 landed
#: (repo ebd8a3c), not derived from the previous value: the undeclared
#: set reads 65 against a literal of 66, and CL-115 is the one id that
#: left it. Measured rather than reasoned because a count read before
#: another session's write is a lost update, which broke these two
#: literals twice on 2026-10-06.
#: ~~UNFOLDED_CL_BASELINE = 65~~   # LOWERED 2026-10-07 by CL-118's fix (F31,
#: attached to L14). MEASURED with `build_index()` after -10's CL-115 landed
#: on disk and with the "118" disposition in place: 128 active CL issuances,
#: 64 with a disposition and 64 without; CL-118 is the one id that left.
#: ~~UNFOLDED_CL_BASELINE = 64~~   # LOWERED 2026-10-07 by CL-129's fix (F30,
#: attached to L17). MEASURED with `build_index()` with the "129" disposition
#: in place and every other session's dispositions as they stood on disk:
#: 128 active CL issuances, 65 with a disposition and 63 without; CL-129 is
#: the one id that left.
#: ~~UNFOLDED_CL_BASELINE = 63~~
#: ~~UNFOLDED_CL_BASELINE = 64~~   # RAISED 2026-10-07 by the F27 intake door: CL-133
#: RAISED 2026-10-07 by the F31 fold (CL-118, attached to L14), which LOGGED two
#: faults through the intake door and folded none of them: CL-134 (salted-hash
#: seeds at two harness sites, cluster F37) and CL-135 (the re-judge sandbox's
#: dial race, latent, cluster F38). MEASURED with `build_index()` after both
#: rows landed: 131 active CL issuances, 66 without a disposition.
#: ~~UNFOLDED_CL_BASELINE = 72~~   # LOWERED 2026-10-08 by the L31 / F43 fold (CL-142, addendum 648)
#: ~~UNFOLDED_CL_BASELINE = 70~~   # LOWERED 2026-10-08 by the F44 fold (CL-144, attached to L10)
#: ~~UNFOLDED_CL_BASELINE = 71~~   # RAISED 2026-10-08 by CL-161, logged through the door by the L32 / F01-remainder fold
#: ~~UNFOLDED_CL_BASELINE = 72~~   # LOWERED 2026-10-08 by the F51 fold (CL-151, attached to L10, addendum 652).
#: F49 MEASURED, not reasoned (2026-10-08, session -29, twice, identical):
#: `build_index()` reads **162 active CL issuances, 92 disposed, 70 not**, max
#: id 166, with "149" disposed. Of the move from 72: -1 is F49's ("149", L38
#: CR-CROSS-ASSET-COMOVEMENT) and -1 is F54's "157" (L37), which landed in
#: `FOLDED_CL_IDS` without the literal being lowered — named, not claimed.
#: The planted test asserts EQUALITY, so the literal must read the measurement.
#: ~~UNFOLDED_CL_BASELINE = 70~~   # LOWERED 2026-10-08 by the F49 fold (CL-149, L38) — and F54's "157", see above.
#: F48 MEASURED, not reasoned (2026-10-08, session -86, twice, identical):
#: `build_index()` reads **162 active CL issuances, 95 disposed, 67 not**,
#: max id 166, "148" disposed. Of the move from 70: -1 is F48's ("148", L10
#: CR-GOV-READINGS) and -2 are F50's "150" and "162" (CR-FORWARD-JUDGE,
#: session -1d), on disk and uncommitted when measured — named, not claimed.
#: ~~UNFOLDED_CL_BASELINE = 66~~   # LOWERED 2026-10-08 by CL-166 (attached to L34, the clustering correction)
#: F02 MEASURED, not reasoned (2026-10-08, session -f2, twice, identical, with
#: this file's own `_cl` filter): **163 active CL issuances, 103 disposed, 60
#: not**, max id 167. Without this fold's six dispositions ("01", "02", "03",
#: "13", "128", "165" — L39 CR-GATES-CAN-FAIL) the count is exactly 66, the
#: literal it replaces, so the -6 banks this fold's own rows and nobody
#: else's. CL-165 was logged through the door by this same fold (+1 already
#: inside the 66) and is folded by it; CL-65 is NOT disposed (owed to Hussain).
#: ~~UNFOLDED_CL_BASELINE = 60~~   # LOWERED 2026-10-08 by the F02 fold (L39 CR-GATES-CAN-FAIL)
#: F57 MEASURED, not reasoned (2026-10-09, twice, identical, after the "164"
#: disposition landed): `build_index()` reads **164 active CL issuances, 105
#: disposed, 59 not**, max id 168. The -1 is CL-164's alone (L41
#: CR-ISUS-PROXY-FIDELITY); no fault was logged by this fold.
#: ~~UNFOLDED_CL_BASELINE = 59~~   # LOWERED 2026-10-09 by the F57 fold (CL-164, L41 CR-ISUS-PROXY-FIDELITY)
#: F56 MEASURED, not reasoned (2026-10-09, session -eb, twice, identical, after
#: the "160" disposition landed): `build_index()` reads **167 active CL
#: issuances, 109 disposed, 58 not**, max id 171; with "160" popped from a copy
#: of CL_DISPOSITION the same reading is 59, so the -1 is CL-160's alone (L43
#: CR-DONE-CREDIT). No fault was logged by this fold.
#: ~~UNFOLDED_CL_BASELINE = 58~~   # LOWERED 2026-10-09 by the F56 fold (CL-160, L43 CR-DONE-CREDIT)
#: F46 MEASURED, not reasoned (2026-10-09, session -29, twice, identical):
#: `build_index()` read **167 active CL issuances, 109 disposed, 58 not**, max
#: id 171, BEFORE the "146" and "161" dispositions, and **111 disposed, 56
#: not** after. The -2 is F46's alone (CL-146, CL-161, L44); no fault logged.
#: ~~UNFOLDED_CL_BASELINE = 56~~   # LOWERED 2026-10-09 by the F46 fold (CL-146, CL-161, L44 CR-REGISTER-SHAPE, addendum 669)
#: F50 / CL-169 MEASURED, not reasoned (2026-10-09, session -1d, twice,
#: identical, after the "169" disposition landed): `build_index()` reads **167
#: active CL issuances, 112 disposed, 55 not**, max id 171. The -1 is
#: CL-169's alone (attached to L40 CR-FORWARD-JUDGE, addendum 670); no fault
#: logged by this act.
#: ~~UNFOLDED_CL_BASELINE = 55~~   # LOWERED 2026-10-09 by CL-169's fix (F50, L40 CR-FORWARD-JUDGE, addendum 670)
#: RAISED 2026-10-09 by CL-172, logged through the intake door by session -f2
#: (cluster F02, class K01: each strategy's own risk ladder never engages).
#: MEASURED twice, identical, with this file's own `_cl` filter: 168 active
#: CL issuances, 56 without a disposition, max id 172 — exactly the 55 above
#: plus CL-172, nobody else's row counted.
#: ~~UNFOLDED_CL_BASELINE = 56~~   # RAISED 2026-10-09 by CL-172 (F02), measured
#: RAISED 2026-10-09 by CL-173, logged through the intake door by the F59
#: fold (joining cluster F48-CITED-EVIDENCE-UNSTAGED, class K04): the ledger
#: stager's cited-evidence check asks the SHARED INDEX whether a cited file is
#: held by a commit and never HEAD, so a file already committed refuses the
#: whole ledger commit when the index lacks its entry. MEASURED twice,
#: identical, with this file's own `_cl` filter: **169 active CL issuances,
#: 112 disposed, 57 without a disposition**, max id 173 — exactly the 56 above
#: plus CL-173, nobody else's row counted. This fold's own -1 (CL-168, folded
#: as L42 CR-REGIME-PROPOSALS) was already banked against the 59 that stood
#: when it landed and is NOT re-counted here; the two faults this fold logged
#: through the door, CL-171 and CL-173, are the whole of its upward moves.
#: ~~UNFOLDED_CL_BASELINE = 57~~   # RAISED 2026-10-09 by CL-173 (F59, the stager's index read), measured
#: RAISED 2026-10-09 by the register residue verification (addendum 672): CL-196
#: (the sitting drops a ledger RULINGS line that leads "none ...", F35), CL-197
#: (signal-to-fill latency never computed, new cluster F63) and CL-198 (COST
#: DRIFT reads CHFZAR as ABSENT on a bare symbol, F10), logged through the door
#: and OPEN. CL-174..CL-195 were logged by the same act before Hussain ruled
#: (addendum 665) that leftovers are not split into new rows, and are
#: dispositioned to their reopened rows in the same act, so they cancel.
#: MEASURED twice, identical, with build_index() and this file's own filter:
#: **194 active CL issuances, 134 disposed, 60 without a disposition**, max id
#: 198 — the 57 above plus CL-196..198, nobody else's row counted.
#: ~~UNFOLDED_CL_BASELINE = 60~~   # RAISED 2026-10-09 by CL-196..198 (addendum 672), measured
#: RAISED 2026-10-09 by CL-199, logged through the intake door by the CL-172
#: break-test session (cluster F50-PASS-CANNOT-BE-REVOKED, class K01: the
#: forward stop-out re-fits R-CL-16 on the forward path and cannot retire a
#: dead edge). MEASURED twice, identical, with build_index() and this file's
#: own filter, before and after the door's write: **194 active, 134 disposed,
#: 60 without** before (max id 198), **195 active, 134 disposed, 61 without**
#: after (max id 199) — exactly the 60 above plus CL-199, nobody else's row.
#: ~~UNFOLDED_CL_BASELINE = 61~~   # RAISED 2026-10-09 by CL-199 (F50), measured
#: LOWERED 2026-10-09 by the F63 fold (CL-197, L45 CR-EXECUTION-DELAY, addendum
#: 674) by exactly its own one row. MEASURED twice, identical, with
#: build_index() and this file's own filter after the "197" disposition landed:
#: **197 active CL issuances, 135 disposed, 62 without**, max id 201. The 62 is
#: NOT this literal: CL-200 and CL-201 were logged through the door by other
#: sessions during this fold (their lines sit uncommitted in
#: `tools/fold_clusters.py`) and have not raised it. Banking them here would
#: hide their +2 inside this fold's -1, so this test reads 62 > 60 until the
#: logging session raises it by its own measured +2.
#: ~~UNFOLDED_CL_BASELINE = 60~~   # LOWERED 2026-10-09 by the F63 fold (CL-197), measured
#: LOWERED 2026-10-09 by the F06 fold (L47 CR-TRIAL-SLOTS, session eb33a9,
#: addendum 680) by exactly its own -1. MEASURED twice, identical, with
#: build_index() and this file's own filter: before the "55", "78" and "200"
#: dispositions **201 active, 138 disposed, 63 without** (max id 205), after
#: them **201 active, 141 disposed, 60 without**. This fold logged CL-200 and
#: CL-204 (+2) and folds CL-55, CL-78 and CL-200 (-3). Other sessions' logs
#: (CL-201, CL-203, CL-205) and folds not yet banked in this literal are
#: theirs to bank; until they are, this test reads above the literal.
#: ~~UNFOLDED_CL_BASELINE = 59~~   # struck by the F22 fold below
#: LOWERED 2026-10-09 by the F22 fold (L48 CR-HARNESS-HYGIENE, session -f2,
#: addendum 681) by exactly its own -5: it LOGGED CL-201 and CL-205 (+2) and
#: folds CL-85, 86, 102, 112, 156, 201 and 204 (-7; CL-204 was logged by F06,
#: which banked its +1). MEASURED with build_index() and this file's own
#: filter, in the working tree: before the seven dispositions 201 active, 141 disposed, 60 without (max id 205),
#: after them 201 active, 148 disposed, 53 without (max id 205). Applied as a DELTA to whatever this line read.
#: ~~UNFOLDED_CL_BASELINE = 54~~   # LOWERED 2026-10-09 by the F22 fold (-5), measured
#: LOWERED 2026-10-09 by the F35 fold (CL-196, the sitting's ledger reader,
#: addendum 676) by exactly its own one row, on top of F22's 54 (94c67cd).
#: MEASURED twice, identical, with build_index() and this file's own filter:
#: **201 active CL issuances, 148 disposed, 53 without** (max id 205) with
#: the "196" disposition, 54 without it — this literal now equals the count.
#: ~~UNFOLDED_CL_BASELINE = 53~~   # LOWERED 2026-10-09 by the F35 fold (CL-196), measured
#: RAISED 2026-10-12 by CL-206, logged through the intake door by the rulings
#: sitting's CL-30 shape review (cluster F67-LIBRARY-RULE-FIDELITY, class K08:
#: `martingale_dca` does not test the strategy it names, and its unused step
#: doubles its trial count). MEASURED twice, identical, with build_index() and
#: this file's own filter: **202 active, 148 disposed, 54 without** after
#: (max id 206), the same at vault HEAD and on disk; 53 before, so exactly
#: the 53 above plus CL-206, nobody else's row.
#: ~~UNFOLDED_CL_BASELINE = 54~~   # RAISED 2026-10-12 by CL-206 (F67), measured
#: LOWERED 2026-10-12 by the F66 fold (CL-205, L49 CR-ARTIFACT-RECORDS, session
#: -eb) by exactly its own one row. MEASURED twice, identical, with
#: build_index() and this file's own filter: **202 active CL issuances, 149
#: disposed, 53 without** (max id 206) with the "205" disposition, 54 without
#: it. No fault was logged by this fold.
#: ~~UNFOLDED_CL_BASELINE = 53~~   # LOWERED 2026-10-12 by the F66 fold (CL-205), measured
#: LOWERED 2026-10-12 by the F10 fold (L51 CR-COST-INPUT, session eb33a9,
#: addendum 685) by exactly its own -5 applied as a DELTA to the literal it
#: read: it LOGGED CL-207 through the door and leaves it OPEN (+1), and
#: disposes CL-06, 09, 14, 17, 152 and 198 (-6). MEASURED with build_index()
#: and this file's own filter; the figures are in addendum 685.
#: ~~UNFOLDED_CL_BASELINE = 48~~   # LOWERED 2026-10-12 by the F10 fold (-5), measured
#: RAISED 2026-10-12 by the F02 fold (L50 CR-CAPITAL-FRAMEWORK, addendum 686): -2
#: folded (CL-65, CL-172), +3 logged through the door by the same fold (CL-208,
#: CL-209, CL-210, cluster F68-FORWARD-COST-BASIS): net +1 on the value above,
#: MEASURED by build_index() over the register this commit lands on.
#: ~~UNFOLDED_CL_BASELINE = 49~~   # RAISED 2026-10-12 by the F02 fold (net +1), measured
#: LOWERED 2026-10-12 by the F03 fold (L53 CR-DATA-GATE, session -86, addendum
#: 690): +2 logged through the door (CL-212, CL-213, cluster
#: F70-DATA-GAP-OPEN-ITEMS, both OPEN) and -4 folded (CL-39, 40, 41, 54): net
#: -2. MEASURED with this file's own planted-fault test over the register the
#: commit lands on: the unfolded set reads 47 after, the folded set 161.
#: ~~UNFOLDED_CL_BASELINE = 47~~   # LOWERED 2026-10-12 by the F03 fold (net -2), measured
#: LOWERED 2026-10-13 by the F68 fold (L54 CR-FORWARD-COST-BASIS, session -eb):
#: folds CL-208, CL-209 and CL-210 (-3), logs nothing. MEASURED with this
#: file's own `_cl` filter over the working-tree register: 47 active ids
#: without a disposition before the three entries, 44 after (209 active).
#: ~~UNFOLDED_CL_BASELINE = 44~~   # LOWERED 2026-10-13 by the F68 fold (-3), measured
#: LOWERED 2026-10-13 by the F69 fold (L55 CR-GHOST-IDENTITY, session -86,
#: addendum 692) by exactly its own -1 applied as a DELTA to the literal it
#: read: CL-211 folded, nothing logged. MEASURED twice, identical, with
#: build_index() over the shared register with F68's and this fold's
#: dispositions: **209 active, 166 disposed, 43 without** (max id 213).
#: ~~UNFOLDED_CL_BASELINE = 43~~   # LOWERED 2026-10-13 by the F69 fold (-1), measured
#: LOWERED 2026-10-13 by the F09 fold (L56 CR-LOOP-RECORD, session -a1,
#: addendum 693) by exactly its own -3, applied as a DELTA to the literal
#: it read: CL-49, CL-69 and CL-87 folded, nothing logged. MEASURED with
#: this file's own planted-fault test over the register the commit lands on.
#: ~~UNFOLDED_CL_BASELINE = 40~~   # LOWERED 2026-10-13 by the F09 fold (-3), measured
#: LOWERED 2026-10-13 by the F04 fold (L57 CR-SHAPE-MAP, session -f2,
#: addendum 694) by exactly its own net -4, applied as a DELTA to the literal
#: it read: CL-11, CL-23, CL-30, CL-31 and CL-44 folded (-5), CL-214 logged
#: through the door into F14 (+1). MEASURED twice, identical, with this
#: file's own `_cl` filter over the register the commit lands on: **210
#: active, 174 disposed, 36 without** (max id 214).
#: ~~UNFOLDED_CL_BASELINE = 36~~   # LOWERED 2026-10-13 by the F04 fold (net -4), measured
#: LOWERED 2026-10-13 by the F70 fold (L58 CR-DATA-ACTS, session prod-29,
#: addendum 695) by exactly its own net -1, applied as a DELTA to the literal
#: it read: CL-212 and CL-213 folded (-2), CL-215 logged through the door into
#: F22-HARNESS-HYGIENE and left OPEN (+1). MEASURED with this file's own `_cl`
#: filter over the register the commit lands on: **211 active, 176
#: disposed, 35 without** (max id 215).
#: ~~UNFOLDED_CL_BASELINE = 35~~   # LOWERED 2026-10-13 by the F70 fold (net -1), measured
#: LOWERED 2026-10-13 by the F64 fold (L60 CR-RETURN-UNITS, session f64,
#: addendum 696) by exactly its own -1, applied as a DELTA to the literal it
#: read: CL-202 folded, nothing logged. MEASURED with build_index() and this
#: file's own filter over the working-tree register: 213 active, 177 disposed,
#: 36 without (max id 217) with the "202" disposition, 37 without it. The
#: live 36 sits above this literal by other sessions' unbanked logs (CL-216
#: and CL-217 among them); those are theirs to bank.
#: ~~UNFOLDED_CL_BASELINE = 34~~   # LOWERED 2026-10-13 by the F64 fold (-1), measured
#: RAISED 2026-10-13 by the F10 fold of its LAST row (L59
#: CR-COST-BLOCK-UNIT, session fix-cost-block-round-trip, addendum 697).
#: This fold's own net effect is **+1** — it folds CL-207 (-1) and LOGGED
#: CL-216 and CL-217 through the door into the same cluster, both OPEN
#: (+2).
#:
#: **MEASURED on HEAD PLUS THIS FOLD'S OWN LINES, not on the shared tree,
#: and not reasoned from the delta alone.** The delta convention is not
#: sufficient here: `test_a_planted_unfolded_fault_is_caught` asserts
#: `len(undeclared) == UNFOLDED_CL_BASELINE + 1`, an EQUALITY, so this
#: literal is a COUNT and slack makes that probe red. With `build_index()`
#: and this file's own `_cl` filter, twice, identical, over the register on
#: disk:
#:
#:     HEAD (34 on the line above)                 37 without
#:     HEAD + this fold's "207"                    36 without  <- this
#:     214 active CL issuances, max id 218
#:
#: So the literal moves 34 -> 36, which is this fold's +1 PLUS one
#: more row that is **not this fold's**: prod-63's `CL-218`, logged through
#: the door into F22 and sitting in the vault register unbanked as this was
#: written. It is named rather than absorbed silently, and prod-63 banks it
#: with its own delta. Compare the register's mtime to the suite window
#: before attributing that row to either session.
#: ~~UNFOLDED_CL_BASELINE = 36~~   # RAISED 2026-10-13 by the F10 last-row fold (+1 mine, +1 prod-63's CL-218), measured on HEAD+mine
#: LOWERED 2026-10-13 by the F22 second fold (session -63): CL-215 and
#: CL-218 folded onto L48 CR-HARNESS-HYGIENE, -2. CL-218 was already in
#: the 36 above (the F10 fold named it and left it to this session to
#: bank), so it is not counted again. MEASURED on HEAD PLUS THIS FOLD'S
#: OWN LINES with `build_index()` and this file's `_cl` filter, twice,
#: identical: 34 active CL ids without a disposition.
#: ~~UNFOLDED_CL_BASELINE = 34~~   # LOWERED 2026-10-13 by the F22 second fold (-2: CL-215, CL-218), measured on HEAD+mine
#: RAISED 2026-10-13 by CL-219, logged through the door by session -f2 (F04's
#: break tests, note under addendum 694; cluster F08), +1 applied as a DELTA to
#: the literal HEAD carried. MEASURED twice, identical, with this file's own
#: `_cl` filter: **215 active, 180 disposed, 35 without** (max id 219).
#: ~~UNFOLDED_CL_BASELINE = 35~~   # RAISED 2026-10-13 by CL-219 (+1), measured
#: LOWERED 2026-10-13 by the F10 fold of its last two rows (L61
#: CR-COST-NOTIONAL-BASIS, session cost-rows-eb33a9): CL-216 and CL-217
#: folded, -2, nothing logged. MEASURED on HEAD PLUS THIS FOLD'S OWN LINES
#: (the "216" and "217" dispositions, nothing else) with `build_index()` and
#: this file's `_cl` filter, twice, identical: **215 active, 182 disposed, 33 without** (max id 219); HEAD alone reads 35, its own literal.
#: ~~UNFOLDED_CL_BASELINE = 33~~   # LOWERED 2026-10-13 by the F10 last-two-rows fold (-2: CL-216, CL-217), measured on HEAD+mine
#: RAISED 2026-10-13 by addendum 701 (session leftover-route): CL-222..CL-245,
#: the untracked leftovers of addenda 674-699, logged through the door on
#: Hussain's authorisation (note under addendum 700), all OPEN, +24, nothing
#: folded. MEASURED on HEAD PLUS THESE ROWS ONLY (the vault at 594168f, the
#: dispositions HEAD's id_registry carries) with `build_index()` and this
#: file's `_cl` filter, twice, identical: **239 active, 182 disposed, 57
#: without** (max id 245). Peers' CL-220 and CL-221, on disk and unbanked
#: as this was written, are NOT counted; their sessions bank them.
#: ~~UNFOLDED_CL_BASELINE = 57~~   # RAISED 2026-10-13 by addendum 701 (+24: CL-222..CL-245), measured on HEAD+mine
#: LOWERED 2026-10-13 by the F13 fold (L62 CR-BREADTH-AND-THEME, session
#: prod-40, addendum 703): CL-18, CL-32, CL-33, CL-35, CL-98 and CL-220
#: folded (-6); CL-220 and CL-221 (the two rows 701's note left to their
#: session) and CL-246..CL-248 (this fold's leftovers, logged through the
#: door, all OPEN) banked (+5). MEASURED on HEAD PLUS THIS FOLD'S OWN LINES
#: (the vault at cd98c4f plus these five rows, HEAD's dispositions plus the
#: six above) with `build_index()` and this file's `_cl` filter, twice,
#: identical: **244 active, 188 disposed, 56 without** (max id 248).
#: ~~UNFOLDED_CL_BASELINE = 56~~   # LOWERED 2026-10-13 by the F13 fold (-6 folded, +5 banked), measured on HEAD+mine
#: RAISED 2026-10-14 by CL-249 (+1), logged through the door with Hussain's
#: ruling on the UU finder's published-effect check (ledger addendum 704),
#: OPEN in F08-HUNT-BY-SHAPE. MEASURED on HEAD PLUS THIS ROW ONLY (the vault
#: at its HEAD plus the CL-249 row, HEAD's dispositions) with `build_index()`
#: and this file's `_cl` filter, twice, identical: **245 active, 188
#: disposed, 57 without** (max id 249).
#: ~~UNFOLDED_CL_BASELINE = 57~~   # RAISED 2026-10-14 by CL-249 (+1), measured on HEAD+mine
#: LOWERED 2026-10-14 by F58's second fold (CL-237, CL-240; session prod-07, addendum 706)
#: by its own two folds, and RAISED by CL-253, which the same fold logged
#: through the door (+1): net -1. MEASURED with `build_index()` and this
#: file's own filter on a copy of the vault's HEAD registers after vault
#: commit b7cc92b: 246 active CL issuances, 58 without a disposition under
#: HEAD's CL_DISPOSITION and 56 with the "237" and "240" dispositions. On
#: disk the same read gives 61 and 59: three faults other sessions logged
#: and have not banked, theirs to bank.
#: ~~UNFOLDED_CL_BASELINE = 56~~   # LOWERED 2026-10-14 by F58's second fold (-2, +1 CL-253), measured on HEAD+mine
#: LOWERED 2026-10-14 by F08's fold (CL-219, CL-249; session prod-49, addendum 708)
#: by its own two folds, and RAISED by CL-254, which the same fold logged
#: through the door (+1, OPEN in F04, a ruling): net -1. MEASURED with
#: `build_index()` and this file's own filter on a copy of the vault's HEAD
#: registers plus this fold's register lines (L64, two Status cells, the
#: CL-254 row): 247 active CL issuances, 57 without a disposition
#: under the base's CL_DISPOSITION and 55 with the "219" and "249"
#: dispositions. Built on the committed file, never the shared working copy.
#: ~~UNFOLDED_CL_BASELINE = 55   # LOWERED 2026-10-14 by F08's fold (-2, +1 CL-254), measured on HEAD+mine~~
#: LOWERED 2026-10-14 by F73 (session prod-e0, addendum 710): CL-250,
#: CL-251, CL-252 and CL-260 are LOGGED (+4, their rows land in the same
#: vault commit) and CL-230, CL-250, CL-251, CL-252 and CL-260 FOLDED
#: (-5): net -1. MEASURED, not reasoned, with `build_index()` and this
#: file's own filter on a copy of the vault's HEAD registers plus F73's
#: rows only, with this blob's CL_DISPOSITION, twice, identical:
#: 251 active CL issuances (max id 260), 59 without a disposition under
#: HEAD 617d319's CL_DISPOSITION and 54 with F73's five (vault aa3a162).
#: On disk the same read gives 65 and 60: faults other sessions logged
#: and have not banked, theirs to bank.
#: RE-MEASURED 2026-10-14 by F68's second fold (CL-225 folded, CL-258 logged;
#: session prod-7a, addendum 709) and LEFT at 54: `build_index()` on a copy of
#: the vault at HEAD d9fa6d9 plus this fold's rows reads 252 active CL
#: issuances, 55 without a disposition under HEAD 367b9c4's CL_DISPOSITION and
#: 54 with "225" - the -1 and the +1 cancel.
#: ~~UNFOLDED_CL_BASELINE = 54~~   # LOWERED 2026-10-14 by F73 (+4 logged, -5 folded), measured on HEAD+mine
#: LOWERED 2026-10-14 by the F66 second fold (net -1: CL-232 and CL-235 folded
#: onto L49 CR-ARTIFACT-RECORDS, CL-255 logged through the door and OPEN in F66;
#: addendum 707). MEASURED on HEAD 6868339 PLUS THIS FOLD'S OWN LINES (vault
#: dd190c9 plus the CL-255 row and two status cells, HEAD's dispositions plus
#: "232"/"235") with `build_index()` and this file's `_cl` filter, twice,
#: identical: **255 active, 202 disposed, 53 without** (max id 261).
#: ~~UNFOLDED_CL_BASELINE = 53~~   # LOWERED 2026-10-14 by the F66 second fold (net -1), measured on HEAD+mine
#: LOWERED 2026-10-14 by F25's fold (CL-242 onto L26; session prod-2f, addendum 713).
#: MEASURED with `build_index()` and this file's own filter on a copy of the vault's
#: committed registers (0aa4384) in a throwaway worktree at 56a62ae: 255 active CL
#: issuances, 53 without a disposition under HEAD's CL_DISPOSITION and 52 with the
#: "242" disposition. Built on the committed file, never the shared working copy.
#: ~~UNFOLDED_CL_BASELINE = 52~~   # LOWERED 2026-10-14 by F25's fold (-1, CL-242), measured on HEAD+mine
#: LOWERED 2026-10-14 by the F28 fold (addendum 714, session prod-c5): CL-226
#: folded onto L23 CR-LIVE-PATH-RESIDUE, and CL-256 and CL-257 logged through
#: the door and FIXED in the same build (+2 logged, -3 disposed). MEASURED on
#: HEAD PLUS THIS FOLD'S OWN LINES (the vault at its HEAD plus the CL-256 and
#: CL-257 rows, HEAD's dispositions plus the three above) with `build_index()`
#: and this file's `_cl` filter, twice, identical: **257 active, 206 disposed, 51 without**
#: (max id 261); HEAD's dispositions alone read 54 on the same vault
#: (52 plus the two new rows).
#: ~~UNFOLDED_CL_BASELINE = 51~~   # LOWERED 2026-10-14 by the F28 fold (-3 disposed, +2 logged), measured on HEAD+mine
#: RAISED 2026-10-15 by the F58 follow-up (session prod-07, addendum 719): CL-264
#: and CL-265 logged through the door (+2), CL-264 FIXED and disposed in the same
#: build (-1): net +1. MEASURED with `build_index()` and this file's `_cl` filter
#: on a copy of the vault's HEAD registers at vault f5296c9 (after this fold's
#: ea9f08a and F66's CL-262/263): 261 active CL issuances, 53 without a
#: disposition under HEAD's CL_DISPOSITION and 52 with the "264" disposition;
#: rows on disk and not committed are their sessions' to bank. The same measurement
#: found FOLDED_CL_IDS four short of the folded set (202, 237, 240, 242: two of
#: them this fold's own earlier miss, addendum 706), banked above.
#: ~~UNFOLDED_CL_BASELINE = 52   # RAISED 2026-10-15 by the F58 follow-up (+2 logged, -1 disposed), measured on HEAD+mine~~
#: RAISED 2026-10-15 by F73's follow-up (session prod-e0, addendum 721):
#: CL-267 and CL-268, logged through the door OPEN, each a ruling for
#: Hussain (+2), nothing folded. MEASURED with build_index() and this
#: file's own filter, twice, identical, on vault f5296c9 plus F73's rows
#: only: 263 active (max id 268), 54 without a disposition; vault HEAD
#: alone reads 52, the literal it replaces.
#: ~~UNFOLDED_CL_BASELINE = 54   # RAISED 2026-10-15 by F73's follow-up (+2: CL-267, CL-268 logged OPEN, rulings), measured on HEAD+mine~~
#: RE-MEASURED 2026-10-15 by addendum 725 (session prod-49): CL-269 logged
#: through the door and FIXED in the same act (+1 -1), CL-254 folded onto
#: L57 CR-SHAPE-MAP after Hussain ruled it (addendum 723) (-1), and CL-270
#: (prod-07, logged OPEN on vault f8572c5) already on vault HEAD (+1): net 0.
#: MEASURED with build_index() and this file's own filter on a copy of the
#: vault's HEAD registers plus this act's rows: 265 active CL
#: issuances, 54 without a disposition (56 under the
#: base's CL_DISPOSITION). Built on the committed file.
#: ~~UNFOLDED_CL_BASELINE = 54   # RE-MEASURED 2026-10-15 by addendum 725 (CL-269 +1 -1, CL-254 -1, CL-270 +1), measured on HEAD+mine~~
#: LOWERED 2026-10-15 by F73 (session prod-e0, addendum 727): CL-267 and
#: CL-268 FOLDED (-2), ruled in addendum 724. MEASURED with build_index()
#: and this file's own filter, twice, identical, on the vault's HEAD plus
#: F73's rows only, with this blob's CL_DISPOSITION (see addendum 727's note).
#: ~~UNFOLDED_CL_BASELINE = 52   # LOWERED 2026-10-15 by F73 (-2: CL-267, CL-268 folded), measured on HEAD+mine~~
#: ~~UNFOLDED_CL_BASELINE = 53   # RAISED 2026-10-15 by the F77 follow-up (+1: CL-266 logged OPEN, F76, a ruling), measured on HEAD+mine~~
#: LOWERED 2026-10-15 by addendum 731 (session prod-07): CL-265 and CL-270 BUILT as ruled
#: in addendum 728 and disposed onto CR-LIVE-STORES (-2). MEASURED with `build_index()`
#: and this file's `_cl` filter on a copy of the vault's HEAD registers at vault 0e0adcf:
#: 266 active, 53 without a disposition under HEAD's CL_DISPOSITION, 51 with "265" and "270".
#: ~~UNFOLDED_CL_BASELINE = 51   # LOWERED 2026-10-15 by addendum 731 (-2: CL-265, CL-270 built as ruled), measured on HEAD+mine~~
#: ~~UNFOLDED_CL_BASELINE = 50~~   # LOWERED 2026-10-15 by CL-266's fix (-1, addendum 730, onto L62), measured on HEAD+mine
#: ~~UNFOLDED_CL_BASELINE = 52   # RAISED 2026-10-15 by the F70 follow-up (+4 logged, CL-271..274; -2 folded, CL-261 and CL-271, onto L58), measured on HEAD+mine~~
#: LOWERED 2026-10-15 by F66's last row (session prod-8a): CL-255 folded onto L49
#: CR-ARTIFACT-RECORDS (-1). MEASURED with `build_index()` and this file's `_cl`
#: filter, twice, identical, on a copy of the vault at HEAD c70e3f5: 271 active,
#: 52 without a disposition under HEAD's CL_DISPOSITION, 51 with "255" (max id 275).
#: ~~UNFOLDED_CL_BASELINE = 51~~   # LOWERED 2026-10-15 by F66 (-1: CL-255 folded onto L49), measured on HEAD+mine
#: ~~UNFOLDED_CL_BASELINE = 47   # LOWERED 2026-10-15 by the F70 close (-3: CL-272, CL-273, CL-274 onto L58, addendum 741), measured on HEAD+mine~~
#: RAISED 2026-10-15 by F68's third fold (session prod-7a, addendum 740): CL-276
#: logged OPEN into F68 (+1). CL-258's -1 is already in HEAD's literal: its
#: disposition reached HEAD in f5ffcb1 from this session's working copy before
#: the fold's vault rows. MEASURED with `build_index()` on a copy of the vault at
#: HEAD f055702 plus this fold's rows: 272 active, 48 without a disposition.
#: RE-MEASURED 2026-10-15 by F68's fourth fold (CL-276 folded, CL-277 logged to F79;
#: session prod-7a, addendum 744) and LEFT at 48: `build_index()` on a copy of
#: the vault at HEAD dfd5972 plus this fold's rows reads 273 active CL
#: issuances, 49 without a disposition under HEAD ea7914d's CL_DISPOSITION and
#: 48 with "276" - the -1 and the +1 cancel.
#: ~~UNFOLDED_CL_BASELINE = 48~~   # RAISED 2026-10-15 by F68's third fold (+1: CL-276 logged OPEN, addendum 740), measured on HEAD+mine
#: LOWERED 2026-10-16 by F35's third fold (CL-231's engineering half, the
#: sitting's colon-series reader; session prod-c5, addendum 747) by
#: exactly its own one row. MEASURED with build_index() and this file's own
#: filter on the working tree (vault 51ad8f9 plus peers' uncommitted rows):
#: 273 active CL issuances, 48 without a disposition before "231", 47 with it.
#: ~~UNFOLDED_CL_BASELINE = 47~~   # LOWERED 2026-10-16 by the F35 fold (CL-231), measured
#: LOWERED 2026-10-16 by the F72 fold (CL-227 folded as L66, session prod-2f,
#: addendum 749) by exactly its own net row: CL-227 leaves (-1) and the
#: door's CL-280 (logged by this fold, OPEN) arrives (+1) — but peers' CL-259
#: and CL-278 dispositions had landed in HEAD since the 47 was written, so
#: the net is 46. MEASURED with build_index() and this file's own filter TWICE,
#: identically: on the working tree, and on HEAD-plus-mine in a throwaway
#: worktree against the live vault working copy (with the door's CL-280 row):
#: 276 active CL issuances, 230 with a disposition, 46 without.
#: ~~UNFOLDED_CL_BASELINE = 46~~   # LOWERED 2026-10-16 by the F72 fold (CL-227), measured
#: LOWERED 2026-10-16 by F10's last fold (CL-222, CL-223, CL-224, CL-229 folded
#: as L67 CR-COST-KNOWLEDGE-AND-BOUNDS; session prod-49, addendum 753) by
#: exactly its own net: four rows leave (-4) and the door's CL-281 and CL-282
#: (logged by this fold to their own clusters F81 and F82, OPEN) arrive (+2).
#: MEASURED with build_index() and this file's own `_cl` filter TWICE,
#: identically, on the working tree with the vault's live rows: 278 active CL
#: issuances, 234 with a disposition, 44 without.
#: ~~UNFOLDED_CL_BASELINE = 44~~   # LOWERED 2026-10-16 by F10's last fold (CL-222/223/224/229), measured
#: RAISED 2026-10-16 by the same fold by exactly one row: CL-283 (a fee-ladder
#: test keyed on a fixed future date, found red in this fold's after-suite and
#: logged through the door to its own cluster F83, OPEN). MEASURED TWICE,
#: identically: 279 active CL issuances, 45 without a disposition.
#: ~~UNFOLDED_CL_BASELINE = 45~~   # RAISED 2026-10-16 (+1: CL-283 logged OPEN by F10's last fold), measured
#: RAISED 2026-10-16 by the F81 fold (CL-281 folded as L69 CR-US-EQUITY-SPREAD-
#: POINT; session prod-07) by exactly its own net: one row leaves (-1) and the
#: door's CL-284 (F10, a ruling), CL-286 (F85, Hussain's) and CL-287 (F84)
#: arrive (+3). MEASURED with build_index() and this file's own `_cl` filter
#: on the working tree: 48 without a disposition — of which ONE is prod-2f's
#: uncommitted CL-285 row (F29, logged the same hour, its fold's own
#: disposition not yet landed), so this fold's own reading is 47 and HEAD
#: reads 47 once both folds have landed.
#: ~~UNFOLDED_CL_BASELINE = 47~~   # RAISED 2026-10-16 (+2 net: CL-281 folded; CL-284, CL-286, CL-287 logged) by the F81 fold, measured
#: ~~UNFOLDED_CL_BASELINE = 48~~   # MEASURED 2026-10-16 by the F29 fold (prod-2f) on HEAD-plus-mine in a throwaway worktree against the live vault: -1 ("120" folded), +1 (CL-285 logged OPEN through the door), with the peers' door rows on the vault working copy not yet disposed
#: F22 third fold (prod-49, addendum 762): MEASURED with build_index() and this
#: file's own `_cl` filter, twice, identically, on HEAD 8020622 (vault e1baf01)
#: plus exactly this fold's lines (row L48, six Status cells and the door's
#: CL-288, CL-289 and CL-290 rows; HEAD's dispositions plus "233", "234",
#: "236", "244", "288", "290"): 286 active CL issuances, 44 without a
#: disposition. CL-289 is OPEN by design (its own repair).
#: ~~UNFOLDED_CL_BASELINE = 44~~   # LOWERED 2026-10-16 by the F22 third fold (CL-233, -234, -236, -244, CL-288 and CL-290 folded; CL-288..290 logged by it, CL-289 OPEN), measured
#: ~~UNFOLDED_CL_BASELINE = 49~~   # MEASURED 2026-10-16 by the F29 follow-up (prod-2f; CL-292 logged and FIXED in one act, +1 -1) on HEAD-plus-mine in a throwaway worktree against the live vault
#: CL-289's repair (prod-49, F22 third fold, addendum 762): MEASURED with
#: build_index() and this file's own `_cl` filter, twice, identically, on the
#: COMMITTED state - HEAD cf3a9a7 and vault 827cd0d - plus exactly CL-289's two lines
#: (its Status cell and "289"): 291 active, 47 without. HEAD alone, measured the
#: same way, reads 48 against the struck literal 49 above, which was measured
#: against the vault WORKING copy (a peer's uncommitted row); 47 is the
#: committed state's own figure.
#: ~~UNFOLDED_CL_BASELINE = 47~~   # LOWERED 2026-10-16 by CL-289's repair (F22 third fold, cf3a9a7), measured
#: ~~UNFOLDED_CL_BASELINE = 48~~   # RAISED 2026-10-16 (+1: CL-295 logged OPEN through the door, cluster F87; addendum 769), MEASURED with build_index() and this file's own filter on repo HEAD 02690b6 and vault HEAD plus exactly the CL-295 row: 47 before, 48 after; the peers' uncommitted door rows on the vault working copy are not counted
#: ~~UNFOLDED_CL_BASELINE = 52~~   # MEASURED 2026-10-16 by the F70 close (prod-8a; CL-285 folded -1, CL-297 logged OPEN +1 by the same fold; HEAD's 48 already carries prod-e0's CL-295; +1 each for CL-298, CL-299, CL-300 and CL-301, peers' door rows on the vault working copy not yet disposed) on HEAD-plus-mine (ec7346f + these lines) in a throwaway worktree against the live vault working copy
#: ~~UNFOLDED_CL_BASELINE = 53~~   # RAISED 2026-10-16 (+1: CL-302 logged OPEN through the door by the F70 close, prod-8a; cluster F21) MEASURED on HEAD-plus-mine (0e89ce2 + these lines) in a throwaway worktree against the live vault working copy
#: ~~UNFOLDED_CL_BASELINE = 49~~   # LOWERED 2026-10-17 by the F21 second fold (prod-49, addendum 776; -5: CL-155, -238, -241, -275, -302 folded onto L70; CL-303 and CL-304 logged by the same fold and fixed with dispositions, net 0; +1: CL-306, logged by prod-07 and on vault HEAD a17a698 with no disposition at repo HEAD) MEASURED with build_index() and this file's own filter on repo HEAD 7bf5f76 plus exactly this fold's dispositions, against vault HEAD a17a698 plus exactly this fold's rows in a throwaway worktree: 49 without a disposition
#: MEASURED 2026-10-17 by the F10 close's second act (prod-07, CL-306 folded onto L67 as a check repair of the gate's own I9): the value below is UNCHANGED - with build_index() and this file's own filter on HEAD-plus-mine (repo e23404c plus exactly the "306" disposition; vault HEAD 8d2ca9f in a temp copy) the filter reads 48: -1 CL-306 (its disposition line alone removes it), +1 the door rows peers landed in the vault meanwhile. On vault 62c65a4 the same read was 47. The live vault working copy reads 52 (peers' uncommitted door rows, each its own session's to raise). The literal line is HEAD's, untouched.
#: ~~UNFOLDED_CL_BASELINE = 48~~   # LOWERED 2026-10-17 by the F10 close (prod-07; -1: CL-284 folded onto L67, its disposition line alone removes it from this filter; CL-306, logged OPEN by the same fold, was already counted in the 49 above by prod-49 on vault a17a698). MEASURED with build_index() and this file's own filter on HEAD-plus-mine: repo f45fa1b plus exactly the "284" disposition, vault HEAD 62c65a4 in a temp copy: 48; the live vault working copy reads 49 the same way (a peer's uncommitted door row CL-305, its session's to raise)
#: ~~UNFOLDED_CL_BASELINE = 47~~   # LOWERED 2026-10-17 by the F21 second fold's follow-up (prod-49, addendum 776's dated note; -1: CL-309, logged and fixed by the same fold, declared here) MEASURED with build_index() and this file's own filter on repo HEAD bd1f25b plus exactly the "309" disposition, against vault HEAD 5c10c50 in a throwaway worktree
#: ~~UNFOLDED_CL_BASELINE = 48~~   # RAISED 2026-10-17 (+1: CL-307 logged OPEN through the door, cluster F35-SITTING-RULING-ROUTE, prod-f7, addendum 782) MEASURED with build_index() and this file's own filter in a throwaway worktree of repo HEAD 126cf27 against vault HEAD 98ec63d: 47 without the row, 48 with exactly the CL-307 row; peers' uncommitted door rows on the vault working copy are not counted
#: ~~UNFOLDED_CL_BASELINE = 45~~   # LOWERED 2026-10-17 by the F05 fold (prod-2f; -6: CL-42, CL-43, CL-47, CL-56, CL-143 and CL-310 folded onto L71, CL-310 logged OPEN by the same fold and ruled the same day, addendum 779; +1: CL-312 logged OPEN through the door by the same fold, F20's; the rest is peers' rows committed to the vault since the struck literal was measured, CL-313 among them). MEASURED, not derived, with build_index() and this file's own filter on HEAD-plus-mine: repo c282fa9 plus exactly these six dispositions, vault 9bb51c4 as committed (this fold's cells landed there in f28a2f9), in a temp copy; the live vault working copy reads 46 the same way, the +1 being prod-18's uncommitted CL-305 row, its own to raise
#: ~~UNFOLDED_CL_BASELINE = 47~~   # RAISED 2026-10-17 by the F05 fold's last commit (prod-2f; +2: CL-305 and CL-314, prod-18's F91 door rows, committed to the vault after the 45 was measured and not yet disposed — each prod-18's to fold; CL-313, prod-f7's, was already counted in the 45). MEASURED, not derived, with build_index() and this file's own filter on repo 10b9968 against vault d1c5326 as committed, in a temp copy; the live vault working copy reads 47 the same way
#: ~~UNFOLDED_CL_BASELINE = 46~~   # LOWERED 2026-10-17 by the F91 fold (prod-18; -1: CL-305 folded onto L72 CR-SESSION-ACCOUNTABILITY, addendum 785; CL-314, logged OPEN by the same build and Needs a ruling YES, stays counted) MEASURED with build_index() and this file's own filter on repo HEAD plus these lines against the live vault: 46 undeclared, CL-305 the one id that left
#: F20 / CL-312 MEASURED, not reasoned (2026-10-19, prod-2f, twice, identical), with the vault this
#: test's fixture reads — the LIVE working copy, as F86's 49 was measured: `build_index()` and this
#: file's own filter on repo HEAD plus exactly the "312" disposition read **50** (51 without
#: "312"). The committed pair — the same repo HEAD against vault HEAD plus exactly this fold's
#: two cells, in a temp copy — reads 41 (42 without): the +9 are peers' door rows CL-316..CL-324, on
#: disk in the vault and not yet committed, each its own session's. So from the literal before: -1 is
#: CL-312's and the rest is those rows, RAISED and NAMED, never claimed.
#: ~~UNFOLDED_CL_BASELINE = 49   # 2026-10-19 by the F86 fold (prod-8a, addendum 793; -4: CL-291, CL-293, CL-294, CL-296 folded onto L74 CR-WORK-ORDER-RETIREMENT) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (HEAD HEAD plus exactly these four dispositions) against the live vault, which carries peers' door rows not yet disposed (the measurement line in addendum 793 names them)~~
#: ~~UNFOLDED_CL_BASELINE = 50~~
#: ~~UNFOLDED_CL_BASELINE = 46~~   # LOWERED 2026-10-19 by the F14 fold (prod-49; CL-10, CL-16, CL-66, CL-72, CL-214 folded onto L75 CR-VENDOR-FETCH-AND-TIME; and +1 for CL-325, logged through the door by prod-2f at 7480b71 and OPEN, so HEAD's 50 read 51 before this fold) MEASURED with build_index() and this file's own filter against the live vault on the blob committed
#: ~~UNFOLDED_CL_BASELINE = 45~~   # LOWERED 2026-10-19 by the F67 fold (prod-7a, addendum 801; -2: CL-206 and CL-297 folded onto L76 CR-LIBRARY-RULE-FIDELITY; +1 for CL-326, a peer's door row on the vault working copy, uncommitted and not this fold's) MEASURED with build_index() and this file's own filter against the live vault on the blob committed (base 2c2c6f8)
#: ~~UNFOLDED_CL_BASELINE = 44~~   # LOWERED 2026-10-19 by the F35 fourth fold (prod-07; -2: CL-307 and CL-313 DONE with dispositions, no register row) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (8cde48a plus exactly these two dispositions) in a throwaway worktree against the live vault working copy
#: ~~UNFOLDED_CL_BASELINE = 41   # 2026-10-19 by F74 (prod-f7, addendum 805; +7 for CL-316..CL-322 logged OPEN through the door and already counted at 44, -3 for CL-239, CL-316 and CL-319 FOLDED_DONE) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (947729c plus exactly these three dispositions) against the LIVE vault working copy, the vault this test reads: 41 (44 with HEAD's dispositions; HEAD's 44 already counted the seven door rows, on disk since they were logged). Against vault HEAD cdc88ad plus exactly the seven rows, in a temp copy: 39; the difference is peers' uncommitted door rows~~
#: ~~UNFOLDED_CL_BASELINE = 45~~   # MEASURED 2026-10-19 by the F14 second fold (prod-49, addendum 806; -1: CL-327 folded onto L77 CR-FX-ALIGNED-CANDLE; +5: CL-328 (prod-7a, F92) and CL-329..CL-332, peers' door rows on disk in the vault and not yet committed, RAISED and NAMED, never claimed) with build_index() and this file's own filter against the live vault, on HEAD 5d1cb86 plus exactly this disposition
#: ~~UNFOLDED_CL_BASELINE = 44~~   # LOWERED 2026-10-19 by the F88 fold (prod-7a, addendum 807; -1: CL-298 folded onto L78 CR-CREATION-E-FORM; CL-328, logged OPEN by the same fold, was already counted in 45) MEASURED with build_index() and this file's own filter against the live vault on the blob committed (base 6eb6343)
#: ~~UNFOLDED_CL_BASELINE = 43~~   # 2026-10-19 by F74 (prod-f7; CL-318 RULED in addendum 808 and CL-321 fixed at 1847102, both FOLDED_DONE) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (e812066 plus exactly these two dispositions) against the LIVE vault working copy: 43 (45 with HEAD's dispositions)
#: ~~UNFOLDED_CL_BASELINE = 42~~   # superseded 2026-10-19 by the F82 fold below
#: ~~UNFOLDED_CL_BASELINE = 41~~   # LOWERED 2026-10-19 by the F82 fold (prod-e0, addendum 811; CL-282 and CL-300 folded onto L79 CR-NON-US-EQUITY-COST) MEASURED with build_index() and this file's own filter in a throwaway worktree of HEAD-plus-mine against the LIVE vault working copy, the vault this test reads: 41 (43 with HEAD's dispositions); the count includes CL-329..CL-333, logged OPEN through the door by the same build, and peers' uncommitted door rows, which are not this fold's
#: ~~UNFOLDED_CL_BASELINE = 40~~   # LOWERED 2026-10-19 by the F10 / CL-329 fold (prod-07; -1: CL-329 folded onto L67 CR-COST-KNOWLEDGE-AND-BOUNDS) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (b1b2f63 plus exactly the "329" disposition) in a throwaway worktree against the live vault working copy
#: ~~UNFOLDED_CL_BASELINE = 41~~   # RAISED 2026-10-19 (+1: CL-335, F91's door row, prod-18's, logged on the vault working copy after the 40 was measured; no disposition yet) MEASURED with build_index() and this file's own filter on plain HEAD afaa89b in a throwaway worktree against the live vault working copy: 41 undeclared (session prod-07, the CL-329 fold's follow-up)
#: ~~UNFOLDED_CL_BASELINE = 40~~   # LOWERED 2026-10-19 by the F92 fold (prod-7a, addendum 813; -1: CL-328 FOLDED_DONE, RULED by Hussain) MEASURED with build_index() and this file's own filter against the live vault on the blob committed (base 4a9b9c1)
#: ~~UNFOLDED_CL_BASELINE = 39~~   # 2026-10-19 by F74 (prod-f7; CL-317 FOLDED_DONE) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (1e09f73 plus exactly this disposition) against the LIVE vault working copy: 39 (40 with HEAD's dispositions)
#: ~~UNFOLDED_CL_BASELINE = 39~~   # 2026-10-19 by F97 (prod-f7, addendum 817; CL-334 FOLDED_DONE, CL-336 logged OPEN through the door into F98) MEASURED with build_index() and this file's own filter on HEAD-plus-mine (13824ea plus exactly this disposition) against the LIVE vault working copy: 39 (40 with HEAD's dispositions)
#: ~~UNFOLDED_CL_BASELINE = 35~~   # LOWERED 2026-10-19 by the F91 fold (prod-18; -4: CL-314, CL-323, CL-324 and CL-325 folded onto L72 CR-SESSION-ACCOUNTABILITY; CL-335, logged OPEN by the same build into F91, stays counted) MEASURED with build_index() and this file's own filter in a throwaway worktree of HEAD-plus-mine (e33040a plus exactly these four dispositions) against the LIVE vault working copy and against vault HEAD ac1599d plus this fold's rows: 35 both
#: ~~UNFOLDED_CL_BASELINE = 36~~   # 2026-10-19 by F74 (prod-f7, dated note under addendum 805; CL-341 logged OPEN through the door, R-F74-4b on Hussain's queue) MEASURED with build_index() and this file's own filter on badb911 (no disposition changed) against the LIVE vault working copy: 36
#: THE PIN (CL-335, R-CL335-1 RULED by Hussain 2026-10-20, addendum 819, "adopt e."):
#: the vault COMMIT the literal above was measured at. Both ratchet tests read the
#: registers AT THIS COMMIT through git (`id_registry.build_index_at`), never the
#: working copy, so a peer's uncommitted door row cannot turn them RED and the
#: verdict is a function of the repo commit alone. A fold that moves the literal
#: moves the pin IN THE SAME ACT, measured with `tools/ratchet_pin.py measure`
#: (it refuses a pin older than this one). A full 40-hex sha only: a branch name
#: or HEAD would move again, which is the defect. Predecessors are struck, never
#: deleted. 851d0ce reads 36 with HEAD 6f9d548's dispositions, identical to
#: build_index() over an archive of the same commit (704 issuances).
#: ~~UNFOLDED_CL_VAULT = "851d0cee571b7dbd74d4d8927b8f68dd59a7b0cc"~~   # the first pin, struck 2026-10-20 by the F91 fold below
#: ~~UNFOLDED_CL_BASELINE = 36   # 2026-10-20 by the F91 fold (prod-49, CL-335 and CL-343; -1: CL-335 folded onto L72; +1: CL-342 logged OPEN through the door into F100, Needs a ruling YES; CL-343 logged and folded in the same act, net 0) MEASURED with tools/ratchet_pin.py at vault 42d37a3 (the commit carrying this fold's rows) on repo 2f9ca52 plus exactly the "335" and "343" dispositions: left CL-335, arrived CL-342~~   # struck 2026-10-20 by the F95 fold below
#: ~~UNFOLDED_CL_VAULT = "42d37a353a767214765d322cebfbbfe1cf6b2668"~~   # its pin, struck 2026-10-20 by the F95 fold below
#: ~~UNFOLDED_CL_BASELINE = 37~~   # 2026-10-20 by the F95 fold (prod-07, addendum 824; -1: CL-332 folded onto G10 CP-PAPER-SIG; +1: CL-346 logged OPEN through the door into F101, Needs a ruling YES; +1: CL-344, prod-49's door row at vault 87a0d6d, not yet folded by its owner; CL-345 logged and folded in the same act, net 0) MEASURED with tools/ratchet_pin.py at vault 1970c9b (the commit carrying this fold's rows) on repo 26b2775 plus exactly the "332" and "345" dispositions: left CL-332, arrived CL-344 and CL-346   # struck 2026-10-20 by the F83 fold below
#: ~~UNFOLDED_CL_VAULT = "1970c9b08818c7a5d08479d4e08c02470483af3a"~~   # struck 2026-10-20 by the F83 fold below
#: ~~UNFOLDED_CL_BASELINE = 37~~   # 2026-10-20 by the F83 fold (prod-e0; -1: CL-283 folded onto G25 CP-TIER-LADDER; +1: CL-347, prod-49's door row at vault 06b1674, not yet folded at HEA - struck 2026-10-20 by the F98 fold below
#: ~~UNFOLDED_CL_VAULT = "1bdb7fb7f3471196b8cb12b41fcdb5f2f8be124b"~~   # its pin, struck 2026-10-20 by the F98 fold below
#: ~~UNFOLDED_CL_BASELINE = 39~~   # 2026-10-20 by the F98 fold (prod-8a, addendum 832; -1: CL-336 folded FOLDED_DONE; +1: CL-351 logged OPEN through the door into F98; +2: CL-350 and CL-354, peers' door rows not yet folded at HEAD) MEASURED with tools/ratchet_pin.py at vault 71f12b7 in a throwaway worktree of repo HEAD a2de8e6 plus exactly the "336" disposition: left CL-336, arrived CL-350, CL-351, CL-354
#: ~~UNFOLDED_CL_BASELINE = 39~~   # 2026-10-20 by the F90 fold (prod-7a, addendum 834; -1: CL-301 FOLDED_DONE; CL-352 logged and folded in the same act, net 0; +1: CL-355, a peer's door row, at the pin) MEASURED with tools/ratchet_pin.py at vault 434cde7 - struck 2026-10-20 by the F75 door row below
#: ~~UNFOLDED_CL_BASELINE = 40~~   # 2026-10-20 by prod-c5's CL-353 (addendum 835; +1: CL-353 logged through the door into F75 and FIXED in 0f2d6e1, its disposition onto a register row owed) MEASURED with tools/ratchet_pin.py at vault 6a0975d in a throwaway worktree of repo HEAD a8569bd: 39 at 434cde7, 40 at 6a0975d, arrived CL-353, left none
#: ~~UNFOLDED_CL_VAULT = "71f12b72b5059e2a63d488878082c29e4fb8248a"~~
#: ~~UNFOLDED_CL_VAULT = "434cde748f3d57079a8f6c8e5bfaf6aabd827b8e"~~   # struck 2026-10-20 by the F75 door row above
#: ~~UNFOLDED_CL_VAULT = "6a0975d7118264977736deed8ebbdc6e315187b0"~~   # struck 2026-10-20 by the F91 fold below
#: ~~UNFOLDED_CL_BASELINE = 36   # 2026-10-20 by the F91 third fold (prod-49; -4: CL-344, CL-347, CL-350 and CL-355 folded onto L72, all counted at the old pin; CL-356 logged and folded in the window, net 0) MEASURED with tools/ratchet_pin.py at vault 5aa3f41 (the commit carrying this fold's rows) in a throwaway worktree of repo HEAD plus exactly these five dispositions~~   # struck 2026-10-20 by the F101 fold below
#: ~~UNFOLDED_CL_VAULT = "5aa3f4124930a93eb0ee0d43418b5bf6100ab65c"~~   # its pin, struck 2026-10-20 by the F101 fold below
#: ~~UNFOLDED_CL_BASELINE = 35   # 2026-10-20 by the F101 fold (prod-07, addendum 840; -1: CL-346 FOLDED_DONE, the evidence sizer nets the deployed fixed fee as ruled in addendum 837) MEASURED with tools/ratchet_pin.py at vault 186fce2 (the commit carrying this fold's row) on repo 8b5af84 plus exactly the "346" disposition: left CL-346, arrived none~~   # struck 2026-10-20 by the F35 / CL-354 fold below
#: ~~UNFOLDED_CL_VAULT = "186fce275f36616d76b51d1988088f9d65fd8535"~~   # its pin, struck 2026-10-20 by the F35 / CL-354 fold below
#: ~~UNFOLDED_CL_BASELINE = 34   # 2026-10-20 by the F35 / CL-354 fold (prod-07, addendum 842; -1: CL-354 FOLDED_DONE, the sitting test reads the watch block alone) MEASURED with tools/ratchet_pin.py at vault 4bd62ff (the commit carrying this fold's row) on repo 707dded plus exactly the "354" disposition: left CL-354, arrived none~~   # struck 2026-10-20 by the F12 fold below
#: ~~UNFOLDED_CL_VAULT = "4bd62ff2d0fb2d8669d7fc98a5c815d356ff1046"~~   # its pin, struck 2026-10-20 by the F12 fold below
#: ~~UNFOLDED_CL_BASELINE = 33   # 2026-10-20 by the F12 ENSEMBLE-STATION fold (prod-2f, addendum 843; -3: CL-45, CL-51 and CL-326 folded onto L80 CR-ENSEMBLE-STATION; +2: CL-348 and CL-349 logged OPEN through the door by this fold) MEASURED with tools/ratchet_pin.py at vault ce28af0 (the commit carrying this fold's rows, after fa5709f's pipe correction) in a throwaway worktree of repo 73dd934 plus exactly the three dispositions: left CL-45, CL-51, CL-326, arrived CL-348, CL-349~~   # struck 2026-10-22 by the F20 / CL-349 fold below
#: ~~UNFOLDED_CL_VAULT = "ce28af0a8e700cfed9584da9844782b68ae9f9d2"~~   # its pin, struck 2026-10-22 by the F20 / CL-349 fold below
#: ~~UNFOLDED_CL_BASELINE = 36~~   # 2026-10-22 by the F20 / CL-349 fold (prod-07, addendum 846 and its dated note; -1: CL-349 folded onto L14 CR-CHECK-CAN-ANSWER; +4: CL-357, CL-358 and CL-360 logged OPEN through the door by this fold, CL-359 by prod-49's F98 fold in vault e9ff9c9) MEASURED with tools/ratchet_pin.py at vault 3b7979e in a throwaway worktree of repo dd25f05 plus exactly the "349" disposition: left CL-349, arrived CL-357, CL-358, CL-359, CL-360
#: ~~UNFOLDED_CL_VAULT = "3b7979e4a44cd30fe587ef915e3775d796fe12b4"~~   # its pin, struck 2026-10-22 by the F98 / CL-351 fold below
#: ~~UNFOLDED_CL_BASELINE = 35~~   # 2026-10-22 by the F98 / CL-351 fold (prod-49, addendum 847; -1: CL-351 FOLDED_DONE, the cache pair publishes through a redo journal and loop readers share delete; CL-359, logged OPEN through the door by this fold, was already counted at the old pin) MEASURED with tools/ratchet_pin.py at vault 3b7979e with HEAD d1eb798's dispositions plus exactly "351": left CL-351
#: ~~UNFOLDED_CL_VAULT = "3b7979e4a44cd30fe587ef915e3775d796fe12b4"~~   # its pin, struck 2026-10-22 by the F102 / CL-348 fold below
#: ~~UNFOLDED_CL_BASELINE = 36   # 2026-10-22 by the F102 / CL-348 fold (prod-2f, addendum 848; -1 +2: CL-348 folded onto L81 CR-FORWARD-AVERAGED-TRADING, and CL-361 and CL-362 logged OPEN through the door by this fold into F12-ENSEMBLE-STATION) MEASURED with tools/ratchet_pin.py at vault a665f21 with HEAD 1f02712's dispositions plus exactly "348": left CL-348, arrived CL-361, CL-362~~   # struck 2026-10-22 by the F100 / CL-342 fold below
#: ~~UNFOLDED_CL_VAULT = "a665f212506b8e005aed955c55878b0f9b46a02c"~~   # its pin, struck 2026-10-22 by the F100 / CL-342 fold below
#: ~~UNFOLDED_CL_BASELINE = 36   # 2026-10-22 by the F100 / CL-342 fold (prod-8a, RULED addendum 845; -1 +1: CL-342 folded onto L72 CR-SESSION-ACCOUNTABILITY, and CL-363 logged OPEN through the door by this build into F27-FAULT-INTAKE) MEASURED with tools/ratchet_pin.py at vault 474069d with HEAD dbb40bf's dispositions plus exactly "342": left CL-342, arrived CL-363~~   # struck 2026-10-23 by the F27 / CL-363 fold below
#: ~~UNFOLDED_CL_VAULT = "474069d8d28f4c56ecf58b29f67d065f0b45231e"~~   # its pin, struck 2026-10-23 by the F27 / CL-363 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-23 by the F27 / CL-363 fold (prod-49, handed by Hussain in session; -1 +17: CL-363 folded onto L25 CR-FAULT-INTAKE; CL-364 to CL-379 logged OPEN through the door by other sessions since the pin, and CL-380 by this fold into F27-FAULT-INTAKE) MEASURED with tools/ratchet_pin.py at vault a44bacf with HEAD 95e251d's dispositions plus exactly "363": left CL-363, arrived CL-364..CL-380
#: ~~UNFOLDED_CL_VAULT = "a44bacf89dbce4e7134f455087214b5df4046b84"~~   # its pin, struck 2026-10-23 by the F22 fourth fold below
#: ~~UNFOLDED_CL_BASELINE = 49~~   # 2026-10-23 by the F22 fourth fold (prod-2f, handed by Hussain in session, addendum 861; -4 +1: CL-357, CL-358, CL-365 and CL-366 folded onto L48 CR-HARNESS-HYGIENE; CL-381 logged OPEN through the door by this fold into F110-LEARNED-GATE-CR007) MEASURED with tools/ratchet_pin.py at vault 3a0f400: left CL-357, CL-358, CL-365, CL-366, arrived CL-381
#: ~~UNFOLDED_CL_VAULT = "3a0f40038137e62b4b8e5bf04de85c821d457c5b"~~   # its pin, struck 2026-10-23 by the F22 fifth fold below
#: ~~UNFOLDED_CL_BASELINE = 48~~   # 2026-10-23 by the F22 fifth fold (prod-2f, addendum 862; -1 +0: CL-371 folded onto L48 CR-HARNESS-HYGIENE; CL-370 stays OPEN on R-CL244-12) MEASURED with tools/ratchet_pin.py at vault 9037c8d: left CL-371, arrived none
#: ~~UNFOLDED_CL_VAULT = "9037c8decdaff141cbaa4dcb86187f346906f437"~~   # its pin, struck 2026-10-23 by the F105 fold below
#: ~~UNFOLDED_CL_BASELINE = 44~~   # 2026-10-23 by the F105 fold (prod-8a, addendum 865; -4 +0: CL-369, CL-373, CL-374 and CL-375 folded onto L23 CR-LIVE-PATH-RESIDUE) MEASURED with tools/ratchet_pin.py at vault 291c77b (48 against repo HEAD's dispositions, which do not yet carry the four) and by this file's equality test on the fold's own dispositions: 44
#: ~~UNFOLDED_CL_VAULT = "291c77bf1c1f2e3d660d5c89f4a89c6dec632109"~~   # its pin, struck 2026-10-23 by the F107 fold below
#: ~~UNFOLDED_CL_BASELINE = 41~~   # 2026-10-23 by the F107 fold (prod-c5, addendum 866; -3 +0: CL-372, CL-376 and CL-377 folded onto L82 CR-CODE-IDENTITY) MEASURED with tools/ratchet_pin.py at vault b14ee16 from the tree carrying the fold's dispositions: 41 (left since the pin: CL-372, CL-376, CL-377; arrived: none)
#: ~~UNFOLDED_CL_VAULT = "b14ee165208af822188f21f8bb4de8a85a34093a"~~   # its pin, struck 2026-10-23 by the re-pin below
#: ~~UNFOLDED_CL_BASELINE = 42~~   # 2026-10-23 re-pinned by prod-2f after the F22 sixth fold (addendum 867), at prod-07's request: +1: CL-382 logged by prod-07 through the door (F35); CL-383 logged and folded within the window (net 0) MEASURED with tools/ratchet_pin.py at vault c2198c1: left none, arrived CL-382
#: ~~UNFOLDED_CL_VAULT = "c2198c1c4da1a11102fa694946916d7c6fb77ce7"~~   # its pin, struck 2026-10-23 by the F22 seventh fold below
#: ~~UNFOLDED_CL_BASELINE = 42~~   # 2026-10-23 by the F22 seventh fold (prod-2f, addendum 875; -1 +1: CL-370 folded onto L48 CR-HARNESS-HYGIENE; CL-384 logged OPEN by prod-07 through the door, now F111) MEASURED with tools/ratchet_pin.py at vault 8ae7f9b: left CL-370, arrived CL-384
#: ~~UNFOLDED_CL_VAULT = "8ae7f9b1c331beac637df48fb52e88286adb65ca"~~   # its pin, struck 2026-10-23 by the F35 + F104 folds below
#: ~~UNFOLDED_CL_BASELINE = 41~~   # 2026-10-23 by the F35 and F104 folds (prod-07, addenda 876 and 877; -2 +1: CL-382 FIXED in F35 and CL-368 folded onto L52 CR-LIVE-STORES; CL-385 logged OPEN by prod-f7 through the door into F112) MEASURED with tools/ratchet_pin.py at vault f588b1b (43 against repo HEAD's dispositions, which do not yet carry the two) and by this file's equality test on the folds' own dispositions: 41
#: ~~UNFOLDED_CL_VAULT = "f588b1b406049be432598b6ef27a61ce8c3af489"~~   # its pin, struck 2026-10-23 by the F108 fold below
#: ~~UNFOLDED_CL_BASELINE = 40~~   # 2026-10-23 by the F108 fold (prod-f7, addendum 878; -1 +0: CL-379 folded onto L83 CR-ENVIRONMENT-PINS) MEASURED with tools/ratchet_pin.py at vault 56d63a5 on this fold's dispositions: 40
#: ~~UNFOLDED_CL_VAULT = "56d63a5ae5a55e3b2b88a9977aaab564d66f25b0"~~   # its pin, struck 2026-10-23 by the CL-388 re-pin below
#: ~~UNFOLDED_CL_BASELINE = 41~~   # 2026-10-23 re-pinned by prod-07 (+1, no fold: CL-388 logged OPEN through the door into F91, found closing F35) MEASURED with tools/ratchet_pin.py at vault f384b36: left none, arrived CL-388
#: (struck 2026-10-23 by the F106 fold below)
#: ~~UNFOLDED_CL_VAULT = "f384b36758337de8b4614335e27da3a98b674f5f"~~   # its pin, struck 2026-10-23 by the F106 fold below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-23 by the F106 fold (prod-18, addendum 879; -1 +5: CL-378 folded onto L84 CR-SEALED-SUITE; CL-386, CL-387, CL-389 logged OPEN into F96, CL-390 into F66, CL-391 into F22, all found building F106) MEASURED with tools/ratchet_pin.py at vault c348c4c, with the fold's own disposition present
#: ~~UNFOLDED_CL_VAULT = "c348c4c30014ede80479428eeb1cbac9e1a59eb8"~~   # its pin, struck 2026-10-26 by the F22 eighth fold below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-26 by the F22 eighth fold (prod-2f, addendum 880; -1 +1: CL-391 folded onto L48 CR-HARNESS-HYGIENE; CL-392 logged OPEN into F22, found building CL-391) MEASURED with tools/ratchet_pin.py at vault 2759968, with the fold's own disposition present
#: ~~UNFOLDED_CL_VAULT = "2759968dc0a5e795a7343fa3ef6ee27d7be0f568"~~   # its pin, struck 2026-10-26 by the F66 / CL-390 fold below
#: ~~UNFOLDED_CL_BASELINE = 44~~   # 2026-10-26 by the F66 / CL-390 fold (prod-07, addendum 881; -1: CL-390 folded onto L49 CR-ARTIFACT-RECORDS) MEASURED with tools/ratchet_pin.py at vault 6654120: left CL-390, arrived none
#: ~~UNFOLDED_CL_VAULT = "6654120db77e7d02f70e21f48585bc28bff7da3f"~~   # its pin, struck 2026-10-26 by the F91 / CL-388 fold below
#: ~~UNFOLDED_CL_BASELINE = 43~~   # 2026-10-26 by the F91 / CL-388 fold (prod-18; -1: CL-388 folded onto L72 CR-SESSION-ACCOUNTABILITY) MEASURED with tools/ratchet_pin.py at vault ad37fa6: left CL-388, arrived none
#: ~~UNFOLDED_CL_VAULT = "ad37fa665985d3bdeecda45d9be5c7fe187fd9fd"~~   # its pin, struck 2026-10-26 by the F22 ninth fold below
#: ~~UNFOLDED_CL_BASELINE = 47~~   # 2026-10-26 by the F22 ninth fold (prod-2f, addendum 885; -1 +5: CL-392 folded onto L48 CR-HARNESS-HYGIENE; CL-393, CL-394 (prod-c5), CL-395, CL-396 (prod-8a) and CL-397 (prod-07) logged OPEN since the pin) MEASURED with tools/ratchet_pin.py at vault 9ea88d6, with the fold's own disposition present
#: ~~UNFOLDED_CL_VAULT = "9ea88d65e1b24f5d130425653e989c731f03d282"~~   # its pin, struck 2026-10-26 by the F03 / CL-308 fold below
#: ~~UNFOLDED_CL_BASELINE = 46~~   # 2026-10-26 by the F03 / CL-308 fold (prod-8a, addendum 884; -1: CL-308 folded onto L53 CR-DATA-GATE) MEASURED with tools/ratchet_pin.py at vault 4addfc8: left CL-308, arrived none
#: ~~UNFOLDED_CL_VAULT = "4addfc8a61413ab9c1bf970a1aed7d9ed140aa2b"~~   # its pin, struck 2026-10-26 by the F109 fold below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-26 by the F109 / CL-367 fold (prod-c5, addendum 888; -1: CL-367 folded onto L85 CR-ADOPT-AUTHORITY) MEASURED with tools/ratchet_pin.py at vault 32ddb53: left CL-367, arrived none
#: ~~UNFOLDED_CL_VAULT = "32ddb53ab574ea5991edfbc9ebc9344c7bf76d9d"~~   # its pin, struck 2026-10-26 by the F93 / CL-330 fold below
#: ~~UNFOLDED_CL_BASELINE = 49~~   # 2026-10-26 by the F93 / CL-330 fold (prod-7a, addendum 887; -1: CL-330 folded onto L86 CR-FX-CONVERSION; CL-398 and CL-399 logged by this fold, and CL-400, CL-401 and CL-402 logged by peers, all OPEN in this tree's dispositions since prod-c5's pin) MEASURED with tools/ratchet_pin.py at vault 8b2f6ad, with the fold's own disposition present
#: ~~UNFOLDED_CL_VAULT = "8b2f6ad7f906f06325a26cfe3e18425f26189584"~~   # its pin, struck 2026-10-26 by the F15 fold below
#: ~~UNFOLDED_CL_BASELINE = 46~~   # 2026-10-26 by the F15 PREMIUM-AND-BUCKET-ROUTE fold (prod-f7, addendum 892; -3: CL-46, CL-74 and CL-75 folded onto L87 CR-PREMIUM-AND-BUCKET-ROUTE) MEASURED with tools/ratchet_pin.py at vault f0f5b2e: left CL-46, CL-74, CL-75, arrived none
#: ~~UNFOLDED_CL_VAULT = "f0f5b2ecae4a3915b66c1ec17e93583e42e73d65"~~   # its pin, struck 2026-10-26 by the F27 / CL-380 + CL-402 fold below
#: ~~UNFOLDED_CL_BASELINE = 44~~   # 2026-10-26 by the F27 / CL-380 + CL-402 fold (prod-49, addendum 897; -2: CL-380 and CL-402 folded onto L25 CR-FAULT-INTAKE) MEASURED with tools/ratchet_pin.py at vault f0f5b2e: left CL-380, CL-402, arrived none
#: ~~UNFOLDED_CL_VAULT = "f0f5b2ecae4a3915b66c1ec17e93583e42e73d65"~~   # its pin, struck 2026-10-26 by the F93 rebuild after ruling 908 below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-26 by the F93 rebuild after ruling 908 (prod-7a; +1: CL-403 logged OPEN through the door, AutoFX's coverage of an fx-cross or metal buy, Needs a ruling YES) MEASURED with tools/ratchet_pin.py at vault 272dc51: left none, arrived CL-403
#: ~~UNFOLDED_CL_VAULT = "272dc51c855df5cbd89e98153025e9e53e6f99b9"~~   # its pin, struck 2026-10-26 by the F91 / CL-400 fold below
#: ~~UNFOLDED_CL_BASELINE = 44~~   # 2026-10-26 by the F91 / CL-400 fold (prod-18; -1: CL-400 folded onto L72 CR-SESSION-ACCOUNTABILITY) MEASURED with tools/ratchet_pin.py at vault 272dc51: left CL-400, arrived none
#: ~~UNFOLDED_CL_VAULT = "272dc51c855df5cbd89e98153025e9e53e6f99b9"~~   # its pin, struck 2026-10-26 by the F93 / CL-403 fold below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-26 by the F93 / CL-403 fold (prod-7a, addendum 915; -1 +2: CL-403 folded onto L86 CR-FX-CONVERSION, RULED 914; CL-404 and CL-405 logged OPEN by prod-2f) MEASURED with tools/ratchet_pin.py at vault 58ef793: left CL-403, arrived CL-404, CL-405
#: ~~UNFOLDED_CL_VAULT = "58ef793aeaa8d1a157e47329ab76e5c2f9ff7869"~~   # its pin, struck 2026-10-26 by the F50 / CL-395 fold below
#: ~~UNFOLDED_CL_BASELINE = 44~~   # 2026-10-26 by the F50 / CL-395 fold (prod-18; -1: CL-395 folded onto L40 CR-FORWARD-JUDGE) MEASURED with tools/ratchet_pin.py at vault fc70160: left CL-395, arrived none
#: ~~UNFOLDED_CL_VAULT = "fc70160fa85fe8e2c79138455719949335f5a1db"~~   # its pin, struck 2026-10-26 by the F113 / CL-393 fold below
#: ~~UNFOLDED_CL_BASELINE = 43~~   # 2026-10-26 by the F113 / CL-393 fold (prod-2f, addendum 916; -1: CL-393 folded onto L85 CR-ADOPT-AUTHORITY) MEASURED with tools/ratchet_pin.py at vault fc70160: left CL-393, arrived none
#: ~~UNFOLDED_CL_VAULT = "fc70160fa85fe8e2c79138455719949335f5a1db"~~   # its pin, struck 2026-10-26 by the F02 / CL-396 + CL-408 fold below
#: ~~UNFOLDED_CL_BASELINE = 46~~   # 2026-10-26 by the F02 / CL-396 + CL-408 fold (prod-49; -1 +4: CL-396 folded onto L39 CR-GATES-CAN-FAIL, CL-408 logged and folded in the same act; CL-406 and CL-407 logged OPEN by prod-8a, CL-409 and CL-410 logged OPEN by this fold: left CL-396, arrived CL-406, CL-407, CL-409, CL-410) MEASURED with tools/ratchet_pin.py at vault 021f6cd
#: ~~UNFOLDED_CL_VAULT = "021f6cdb94c057a08213a39cb79fc9826c89e599"~~   # its pin, struck 2026-10-26 by the F35 / CL-394 fold below
#: ~~UNFOLDED_CL_BASELINE = 47~~   # 2026-10-26 by the F35 / CL-394 fold (prod-8a, addendum 919; CL-394 folded, no register row; CL-411 logged OPEN by prod-2f and CL-412 by prod-8a since the pin) MEASURED with tools/ratchet_pin.py at vault 67a79c1
#: ~~UNFOLDED_CL_VAULT = "67a79c1ba8eeb0c1001775730699e80da1552e65"~~   # its pin, struck 2026-10-26 by the F93 / CL-398 fold below
#: ~~UNFOLDED_CL_BASELINE = 46~~   # 2026-10-26 by the F93 / CL-398 fold (prod-7a, addendum 921; -1: CL-398 folded onto L86 CR-FX-CONVERSION, RULED 920) MEASURED with tools/ratchet_pin.py at vault 2a07b06: left CL-398, arrived none
#: ~~UNFOLDED_CL_BASELINE = 46~~   # 2026-10-27 by the F109 / CL-406 + CL-407 fold (prod-c5; -2 +2: CL-406 and CL-407 folded onto L85 CR-ADOPT-AUTHORITY; CL-413 logged OPEN by this fold into F35, CL-414 logged OPEN by prod-2f) MEASURED with tools/ratchet_pin.py at vault 8c9ce65: left CL-406, CL-407, arrived CL-413, CL-414
#: ~~UNFOLDED_CL_VAULT = "8c9ce6514883a54e0eb0dda2585e92d3f3838c43"~~   # its pin, struck 2026-10-27 by the F58 / CL-404 fold below
#: ~~UNFOLDED_CL_BASELINE = 45~~   # 2026-10-27 by the F58 / CL-404 fold (prod-2f, addendum 924; -1: CL-404 folded onto L52 CR-LIVE-STORES) MEASURED with tools/ratchet_pin.py at vault 6766b4b, counting HEAD's FOLDED_CL_IDS plus "404": left CL-404, arrived none (the working copy then also carried prod-8a's uncommitted "410", not counted here)
#: ~~UNFOLDED_CL_VAULT = "6766b4bfe5a2cdc1811db43ccf9b6a91a351d70b"~~   # its pin, struck 2026-10-27 by the F106 / CL-411 + CL-412 fold below
#: ~~UNFOLDED_CL_BASELINE = 47~~   # 2026-10-27 by the F106 / CL-411 + CL-412 fold (prod-18, addendum 925; -2 +4: CL-411 and CL-412 folded onto L84 CR-SEALED-SUITE; CL-415 and CL-416 logged OPEN by prod-8a and carried in this session's vault commit, CL-417 logged OPEN by this fold into F22, CL-418 logged OPEN by this fold into F117) MEASURED with tools/ratchet_pin.py at vault 4656da8 in a throwaway worktree of HEAD-plus-mine, counting HEAD's FOLDED_CL_IDS plus "411" and "412" (prod-8a's uncommitted "410" in the working copy is not counted)
#: ~~UNFOLDED_CL_VAULT = "4656da8b1c9f6e5be721bbac37917c3adfadbf21"~~   # its pin, struck 2026-10-27 by the F58 / CL-418 fold below
#: ~~UNFOLDED_CL_BASELINE = 47~~   # 2026-10-27 by the F58 / CL-418 fold (prod-2f, note under addendum 924; -1 +1: CL-418 folded onto L52 CR-LIVE-STORES, CL-419 logged OPEN by this fold into F117) MEASURED with tools/ratchet_pin.py at vault 4cf385e, counting HEAD's FOLDED_CL_IDS plus "418": left CL-418, arrived CL-419 (prod-8a's uncommitted "410" not counted)
#: ~~UNFOLDED_CL_VAULT = "4cf385e60c743228ad97381a4b144096fed14264"~~   # its pin, struck 2026-10-27 by CL-420's logging below
#: ~~UNFOLDED_CL_BASELINE = 48~~   # 2026-10-27 RAISED by CL-420's logging (prod-18, note under addendum 925; +1: CL-420 logged OPEN through the door into F91, the hand-off check reading a dangling proof commit as a stray code commit) MEASURED with tools/ratchet_pin.py at vault efe5f9f in a throwaway worktree of HEAD: left none, arrived CL-420
#: ~~UNFOLDED_CL_VAULT = "efe5f9f1f2359978d7ff9034385815044890fd22"~~   # its pin, struck 2026-10-27 by the F02 / CL-409 fold below
#: ~~UNFOLDED_CL_BASELINE = 47~~   # 2026-10-27 by the F02 / CL-409 fold (prod-49, addendum 926; CL-409 folded onto L39 CR-GATES-CAN-FAIL) MEASURED with tools/ratchet_pin.py at vault 81bf5f9 in a throwaway worktree of HEAD-plus-mine, counting HEAD's FOLDED_CL_IDS plus "409": left CL-409, arrived none (prod-8a's uncommitted "410" not counted)
#: ~~UNFOLDED_CL_VAULT = "81bf5f9909e4d008f2002d60435c0153006440bf"~~   # its pin, struck 2026-10-28 by the F14 / CL-410 fold below
#: ~~UNFOLDED_CL_BASELINE = 51~~   # 2026-10-28 by the F14 / CL-410 fold (prod-8a, addendum 945; -1 +5: CL-410 folded onto L88 CR-SERIES-CLOCK; CL-421..CL-425 logged OPEN by prod-07 into F118 at vault 82ce31d without moving the literal) MEASURED with tools/ratchet_pin.py at vault 9dde62b, counting HEAD's FOLDED_CL_IDS plus "410": left CL-410, arrived CL-421, CL-422, CL-423, CL-424, CL-425
#: ~~UNFOLDED_CL_VAULT = "9dde62bb7ccced037117258d06551221e8357fc7"~~   # its pin, struck 2026-10-28 by the F22 / CL-417 fold below
#: ~~UNFOLDED_CL_BASELINE = 55~~   # 2026-10-28 by the F22 / CL-417 fold (prod-f7, addendum 946; -1 +5: CL-417 folded onto L48 CR-HARNESS-HYGIENE; CL-426..CL-430 logged OPEN by other sessions since the pin, recorded here, not this fold's rows) MEASURED with tools/ratchet_pin.py at vault 9be1e8c, counting HEAD's FOLDED_CL_IDS plus "417": left CL-417, arrived CL-426, CL-427, CL-428, CL-429, CL-430
#: ~~UNFOLDED_CL_BASELINE = 54~~   # 2026-10-28 by the F91 / CL-420 fold (prod-18, addendum of this date; -1: CL-420 folded onto L72 CR-SESSION-ACCOUNTABILITY; arrived none) MEASURED with tools/ratchet_pin.py at vault 9be1e8c in a shared scratch clone of HEAD-plus-mine, counting HEAD's FOLDED_CL_IDS plus "420" (CL-431, uncommitted in the vault, is not counted)
#: ~~UNFOLDED_CL_BASELINE = 53~~   # 2026-10-28 by the F35 / CL-413 fold (prod-e0, addendum 948; -1: CL-413 folded FOLDED_DONE, no register row; arrived none) MEASURED with tools/ratchet_pin.py at vault 4f283de, counting HEAD's FOLDED_CL_IDS plus "413": left CL-413, arrived none (CL-431 and CL-432, uncommitted in the vault, not counted)
#: ~~UNFOLDED_CL_BASELINE = 57~~   # 2026-10-28 by the F03 / CL-415 fold (prod-c5, addendum 958; -1 +5: CL-415 folded onto L53 CR-DATA-GATE) MEASURED with tools/ratchet_pin.py's measure_pin at vault 487c309, counting HEAD's CL_DISPOSITION plus "415": left CL-415, arrived CL-431, CL-432, CL-433, CL-434, CL-435 (CL-431 logged and FIXED by prod-18 without a disposition, CL-432..CL-434 logged by prod-07 and prod-2f, CL-435 logged OPEN by this fold into F02; prod-7a's uncommitted "405" in the working copy is not counted)
#: ~~UNFOLDED_CL_VAULT = "9be1e8ccec33a2be3fe911c4197ad71fcd605f66"~~
#: ~~UNFOLDED_CL_VAULT = "4f283de247448c2af7e779b49d12f5db4fa04287"~~   # its pin, struck 2026-10-28 by the F03 / CL-415 fold above
#: ~~UNFOLDED_CL_VAULT = "487c3098a88e4724194e02542f819dc57205df52"~~   # its pin, struck 2026-10-28 by the F116 / CL-405 fold below
#: ~~UNFOLDED_CL_BASELINE = 56~~   # 2026-10-28 by the F116 / CL-405 fold (prod-7a, addendum 955; -1: CL-405 folded onto L89 CR-RECEIPT-CHAIN-WATCH; arrived none) MEASURED with tools/ratchet_pin.py at vault d20fd5b, counting HEAD's FOLDED_CL_IDS plus "405": left CL-405, arrived none
#: ~~UNFOLDED_CL_VAULT = "d20fd5b7e606c9f1aba927cdba4819c4677949e7"~~   # its pin, struck 2026-10-28 by the F119 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-28 by the F119 / CL-426..429 fold (prod-2f, addendum 964; -4: CL-426..429 folded onto L90 CR-S28-RELEASE-FLOW; arrived none) MEASURED with tools/ratchet_pin.py at vault ad0304d, counting HEAD's CL_DISPOSITION plus "426"-"429" in a throwaway worktree at plain HEAD: left CL-426..429, arrived none
#: ~~UNFOLDED_CL_BASELINE = 51~~   # 2026-10-28 by the F91 / CL-431 fold (prod-18, addendum of this date; CL-431 folded onto L72 CR-SESSION-ACCOUNTABILITY) MEASURED with tools/ratchet_pin.py at vault ad0304d in a shared scratch clone of plain HEAD 20838572 plus these lines, counting HEAD's FOLDED_CL_IDS plus "431"
#: ~~UNFOLDED_CL_VAULT = "ad0304d825f5e8d1f05bf409e1919e641e46626f"~~   # its pin, struck 2026-10-28 by the F02 / CL-430 fold below
#: ~~UNFOLDED_CL_BASELINE = 50~~   # 2026-10-28 by the F02 / CL-430 fold (prod-49, ledger addendum 967 ruling, note under 959; -1: CL-430 CLOSED, answered, folded onto L39 CR-GATES-CAN-FAIL) MEASURED with tools/ratchet_pin.py at vault a6b61fc in a scratch clone of plain HEAD 4861bd09 plus these lines, counting HEAD's FOLDED_CL_IDS plus "430": left CL-430, arrived none
#: ~~UNFOLDED_CL_VAULT = "a6b61fca3c44c6a3ef92deb544235ec05b6d56d9"~~   # its pin, struck 2026-10-28 by the F10 / CL-433 fold below
#: ~~UNFOLDED_CL_BASELINE = 53~~   # 2026-10-28 by the F10 / CL-433 fold (prod-e0, ledger addendum 969; CL-433 folded onto L67 CR-COST-KNOWLEDGE-AND-BOUNDS, CL-439 logged OPEN into F10 by the same session) MEASURED with tools/ratchet_pin.py at vault a5f067b in a scratch clone of plain HEAD plus these lines, counting HEAD's FOLDED_CL_IDS plus "433": left CL-433 and CL-440 (logged and FIXED by this fold), arrived CL-436, CL-437, CL-438 (peer door rows since the pin) and CL-439
#: ~~UNFOLDED_CL_VAULT = "a5f067bdf7817bb013b7483f86f0ea916cfa8d3e"~~   # its pin, struck 2026-10-28 by the F91 / CL-437 fold below
#: ~~UNFOLDED_CL_BASELINE = 53~~   # 2026-10-28 by the F91 / CL-437 fold (prod-18, addendum of this date; CL-437 folded onto L72 CR-SESSION-ACCOUNTABILITY; arrived CL-441, this fold's door row: 52 at vault 7d7b449 before it) MEASURED with tools/ratchet_pin.py at vault 74bfd99 in a shared scratch clone of plain HEAD 6a3a4d14 plus these lines, counting HEAD's FOLDED_CL_IDS plus "437"
#: ~~UNFOLDED_CL_VAULT = "74bfd99216666e7d0351a6d538e512c418e5d40b"~~   # its pin, struck 2026-10-28 by the F14 / CL-416 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-28 by the F14 / CL-416 fold (prod-8a, addendum 972; -1: CL-416 folded onto L88 CR-SERIES-CLOCK; arrived none) MEASURED with tools/ratchet_pin.py at vault 74bf43b in a scratch clone of plain HEAD ddd605d1 plus these lines, counting HEAD's FOLDED_CL_IDS plus "416"
#: ~~UNFOLDED_CL_VAULT = "74bf43b6e5327bc21f087b9adecda9dcc99a886a"~~   # its pin, struck 2026-10-28 by the F75 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-28 by the F75 / CL-245 + CL-353 fold (prod-c5, addendum 974; -2 +2: CL-245 folded onto L48 CR-HARNESS-HYGIENE and CL-353 onto L73 CR-RELEASE-MODEL; arrived CL-442 and CL-443, logged by prod-e0 into F10) MEASURED with tools/ratchet_pin.py at vault 9bfa8fb, counting HEAD's FOLDED_CL_IDS plus "245" and "353"
#: ~~UNFOLDED_CL_VAULT = "9bfa8fb0d65a045612abbb033554f8044c87c75c"~~   # its pin, struck 2026-10-28 by the F120 / CL-434 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-28 by the F120 / CL-434 fold (prod-18, ledger addendum 976; CL-434 folded onto L91 CR-NIGHTLY-TASK-RESULT; arrived CL-444, prod-c5's door row) MEASURED with tools/ratchet_pin.py at vault 802cc07 in a shared scratch clone of plain HEAD 2d2f0da5 plus these lines, counting HEAD's FOLDED_CL_IDS plus "434"
#: ~~UNFOLDED_CL_VAULT = "802cc07e80275108c92d4dc504478ef7d91413ea"~~   # its pin, struck 2026-10-28 by the F10 / CL-439 + CL-442 + CL-443 fold below
#: ~~UNFOLDED_CL_BASELINE = 49~~   # 2026-10-28 by the F10 / CL-439 + CL-442 + CL-443 fold (prod-e0, ledger addendum 978; -3: CL-439, CL-442 and CL-443 folded onto L67 CR-COST-KNOWLEDGE-AND-BOUNDS; none arrived) MEASURED with tools/ratchet_pin.py at vault 5293739 in a scratch clone of plain HEAD 7835c336 plus these lines, counting HEAD's FOLDED_CL_IDS plus "439", "442" and "443"
#: ~~UNFOLDED_CL_BASELINE = 48~~   # 2026-10-28 by the F02 / CL-435 fold (prod-49, ledger addendum 977; -1: CL-435 folded onto L39 CR-GATES-CAN-FAIL; arrived none) MEASURED with tools/ratchet_pin.py at vault 5293739 in a scratch clone of plain HEAD 436e28de plus these lines, counting HEAD's FOLDED_CL_IDS plus "435"; the vault pin below is unchanged
#: ~~UNFOLDED_CL_VAULT = "5293739d6a45f4a10696647da74005a5188fd7ed"~~   # its pin, struck 2026-10-28 by the F121 fold below
#: ~~UNFOLDED_CL_BASELINE = 49~~   # 2026-10-28 by the F121 / CL-446..448 fold (prod-2f, ledger addendum 980; -3: CL-446, CL-447 and CL-448 folded onto L92 CR-AGENT-LAW-HOOKS; +4 arrived since the pin: CL-445, prod-07's door row, and these three) MEASURED with tools/ratchet_pin.py at vault d7cd147, counting HEAD's FOLDED_CL_IDS plus "446", "447" and "448"
#: ~~UNFOLDED_CL_VAULT = "d7cd14701114b9e78a8945dd9d4e696eda79750c"~~   # its pin, struck 2026-10-29 by the F98 / CL-438 fold below
#: ~~UNFOLDED_CL_BASELINE = 50~~   # 2026-10-29 by the F98 / CL-438 fold (prod-49, ledger addendum 987; -1: CL-438 FOLDED_DONE; +2 arrived since the pin: CL-449 and CL-450, peers' door rows not yet folded) MEASURED with tools/ratchet_pin.py at vault 409f8a1 in a scratch clone of plain HEAD 9201ee39 plus these lines, counting HEAD's FOLDED_CL_IDS plus "438"
#: ~~UNFOLDED_CL_VAULT = "409f8a1127e73b273ee4d9b7948b935c4c97a673"~~   # its pin, struck 2026-10-29 by the F10 / CL-455 fold below
#: ~~UNFOLDED_CL_BASELINE = 54~~   # 2026-10-29 by the F10 / CL-455 fold (prod-e0, ledger addendum of this date; -1 +4: CL-455 folded onto L67 CR-COST-KNOWLEDGE-AND-BOUNDS; arrived CL-452, CL-453 and CL-454, peers' door rows not yet folded, and CL-456, the drift watch, logged OPEN into F10 by this fold) MEASURED with tools/ratchet_pin.py at vault a4b3e0e, counting HEAD's FOLDED_CL_IDS plus "455"
#: ~~UNFOLDED_CL_VAULT = "a4b3e0e8b2d3d092933a69e03acf12f9a619c31f"~~   # its pin, struck 2026-10-29 by the F103 / CL-359 fold below
#: ~~UNFOLDED_CL_BASELINE = 53~~   # 2026-10-29 by the F103 / CL-359 fold (prod-18, ledger addendum 998; CL-359 and CL-457 folded onto L93 CR-CACHE-PAIR-JOINT-READ; -2 +1: CL-457 arrived, logged by this fold through the door and folded with it) MEASURED with tools/ratchet_pin.py at vault 63624ce in a shared scratch clone of plain HEAD cf5f014c plus these lines, counting HEAD's FOLDED_CL_IDS plus "359" and "457"
#: ~~UNFOLDED_CL_VAULT = "63624ce8fb20072950f3a7b233fc71d4b5a845be"~~   # its pin, struck 2026-10-29 by the F91 / CL-452 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # 2026-10-29 by the F91 / CL-452 fold (prod-18, ledger addendum 999; CL-452 folded onto L94 CR-HANDOFF-KEY; -1: none arrived) MEASURED with tools/ratchet_pin.py at vault 8798c53 in a shared scratch clone of plain HEAD bb3e2603 plus these lines, counting HEAD's FOLDED_CL_IDS plus "452"
#: ~~UNFOLDED_CL_VAULT = "8798c53ce1098905d504658f2dd192b9bd271531"~~
#: ~~UNFOLDED_CL_BASELINE = 65~~   # 2026-10-29 by the F44 / CL-454 fold (prod-2f, ledger addendum 1001; -1 +14: CL-454 folded onto L10 CR-GOV-READINGS; arrived CL-458, prod-2f's door row into F121, and CL-459..CL-471, peers' door rows not yet folded) MEASURED with tools/ratchet_pin.py at vault fb5e43c, counting HEAD's FOLDED_CL_IDS plus "454"
#: ~~UNFOLDED_CL_VAULT = "fb5e43c12de154536fb31c5d99e621ff0068b5df"~~   # its pin, struck 2026-10-29 by the F15 / CL-459 fold below
#: ~~UNFOLDED_CL_BASELINE = 64~~   # 2026-10-29 by the F15 / CL-459 fold (prod-f7, ledger addendum 1002; -1 +0: CL-459 folded onto L87 CR-PREMIUM-AND-BUCKET-ROUTE) MEASURED with tools/ratchet_pin.py at vault 5104af2, counting HEAD's FOLDED_CL_IDS plus "459"
#: ~~UNFOLDED_CL_VAULT = "5104af2db08c3ef73b9d393b45118957f73e5f55"~~
#: ~~UNFOLDED_CL_BASELINE = 63~~   # 2026-10-29 by the F121 / CL-458 fold (prod-2f, ledger addendum 1003; -1 +0: CL-458 folded onto L92 CR-AGENT-LAW-HOOKS) MEASURED with tools/ratchet_pin.py at vault 5104af2, counting HEAD's FOLDED_CL_IDS plus "458"
#: ~~UNFOLDED_CL_VAULT = "5104af2db08c3ef73b9d393b45118957f73e5f55"~~
#: ~~UNFOLDED_CL_BASELINE = 68~~   # 2026-10-30 by the F111 / CL-384 fold (prod-07, ledger addendum 1009; -1 +6: CL-384 folded, no register row; CL-472..CL-477 logged OPEN since the pin by prod-07 and amos-assistant without moving the literal) MEASURED with tools/ratchet_pin.py at vault 9a17d2f, counting HEAD's FOLDED_CL_IDS plus "384"
#: ~~UNFOLDED_CL_VAULT = "9a17d2fa7a52599414b3d75c2c548f486fada7f0"~~
#: ~~UNFOLDED_CL_BASELINE = 67~~   # 2026-10-30 by the F118 / CL-474 fold (prod-07, ledger addendum 1014; -1 +0: CL-474 folded, no register row) MEASURED with tools/ratchet_pin.py at vault 74dab10, counting HEAD's FOLDED_CL_IDS plus "474"
#: ~~UNFOLDED_CL_VAULT = "74dab109034e234bafb4f2a035714770103a3e42"~~   # its pin, struck 2026-11-02 by the F28 / CL-479 fold below
#: ~~UNFOLDED_CL_BASELINE = 70~~   # 2026-11-02 by the F28 / CL-479 fold (prod-7a, ledger addendum 1016; CL-479 folded onto L23 CR-LIVE-PATH-RESIDUE; arrived CL-478, CL-480 and CL-481, peers' door rows not yet folded; against 74dab10's 67 the arithmetic does not close by one, NAMED here, not explained) MEASURED with tools/ratchet_pin.py at vault c11b907 with "479" already in this tree's CL_DISPOSITION, and confirmed by this test's own count
#: ~~UNFOLDED_CL_VAULT = "c11b9070417949a766c50ea651261907168d5431"~~   # its pin, struck 2026-11-02 by the F07 fold below
#: ~~UNFOLDED_CL_BASELINE = 66~~   # 2026-11-02 by the F07 fold (prod-2f, ledger addendum 1017; CL-24, CL-48, CL-53, CL-82 folded onto L95 CR-HUNT-ALLOCATOR-LEARNER; CL-479 left with its vault cell FIXED at c11b907; CL-482..488 are on the vault working copy only, not at this pin) MEASURED with tools/ratchet_pin.py at vault c9a575e against repo HEAD's CL_DISPOSITION
#: ~~UNFOLDED_CL_VAULT = "c9a575ec594f5e1028d64281516603843ad32d44"~~   # its pin, struck 2026-11-02 by the F04 / CL-473 fold below
#: ~~UNFOLDED_CL_BASELINE = 73~~   # 2026-11-02 by the F04 / CL-473 fold (prod-c5, ledger addendum 1018; -1 +8: CL-473 folded onto L57 CR-SHAPE-MAP; CL-482..489 logged through the door since the pin) MEASURED with tools/ratchet_pin.py at vault b96e0e5 with "473" in this tree's CL_DISPOSITION, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "b96e0e57f5ad94382d92e28d387d80b28c411209"~~   # its pin, struck 2026-11-02 by the F15 / CL-481 fold below
#: ~~UNFOLDED_CL_BASELINE = 72~~   # 2026-11-02 by the F15 / CL-481 fold (prod-8a, ledger addendum 1020; -1 +0: CL-481 folded onto L87 CR-PREMIUM-AND-BUCKET-ROUTE, nothing logged since the pin) MEASURED with tools/ratchet_pin.py at vault a4fb3a2 with "481" in this tree's CL_DISPOSITION, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "a4fb3a231bce2f082435b69159dc8f426e9c1cf9"~~   # its pin, struck 2026-11-02 by the F16 / CL-480 fold below
#: ~~UNFOLDED_CL_BASELINE = 72~~   # 2026-11-02 by the F16 / CL-480 fold (prod-e0, ledger addendum 1025; -1 +1: CL-480 folded onto L12 CR-FORWARD-EXPOSURE, CL-490 logged through the door) MEASURED with tools/ratchet_pin.py's measure_pin at vault 5b9d62a with "480" added to repo HEAD's CL_DISPOSITION (not the working copy's, which carries prod-f7's uncommitted "476"), and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "5b9d62af321a5b0bdb5120ea5486cb7b1a3ff677"~~   # its pin, struck 2026-11-02 by the F07 second fold below
#: ~~UNFOLDED_CL_BASELINE = 71~~   # 2026-11-02 by the F07 second fold (prod-2f, ledger addendum 1027; -2 +1: CL-475 and CL-488 folded onto L95 CR-HUNT-ALLOCATOR-LEARNER, CL-491 logged since the pin) MEASURED with id_registry.measure_pin at vault 82079fc with "475" and "488" added to repo HEAD's CL_DISPOSITION (not the working copy's, which carries prod-f7's uncommitted "476")
#: ~~UNFOLDED_CL_VAULT = "82079fcc7124a8adc423f87f81668917cd1f6c6d"~~   # its pin, struck 2026-11-02 by the F01 / CL-476 fold below
#: ~~UNFOLDED_CL_BASELINE = 70~~   # 2026-11-02 by the F01 / CL-476 fold (prod-f7, ledger addendum 1022; -1 +0: CL-476 folded onto L96 CR-JUDGE-FILL, nothing logged since the pin) MEASURED with tools/ratchet_pin.py at vault c980c7f with "476" in this tree's CL_DISPOSITION, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "c980c7fb56bcce825168664e6c2c6bc28a1fb722"~~   # its pin, struck 2026-11-02 by the F28 / R-CL479-2 fold below
#: ~~UNFOLDED_CL_BASELINE = 73~~   # 2026-11-02 by the F28 / R-CL479-2 fold (prod-7a, ledger addendum 1031; -3 +6: CL-492, CL-493 and CL-497 logged and folded onto L23 CR-LIVE-PATH-RESIDUE in the same window, net zero; CL-494, CL-495 and CL-496 logged OPEN by peers since the pin) MEASURED with tools/ratchet_pin.py at vault a4c5979 with "492", "493" and "497" in this tree's CL_DISPOSITION, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "a4c59794d183389cdc2088d899b330e9d2731369"~~   # its pin, struck 2026-11-03 by the F10 / CL-456 + CL-491 fold below
#: ~~UNFOLDED_CL_BASELINE = 78~~   # 2026-11-03 by the F10 / CL-456 + CL-491 fold (prod-49, ledger addendum 1036; left since the pin: CL-456, CL-491; arrived: CL-498, CL-499, CL-500, CL-501, CL-502, CL-503, CL-504) MEASURED with id_registry.measure_pin at vault 931fdb6 on HEAD's CL_DISPOSITION plus "456" and "491" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "931fdb6377ab2079d7594d965450f3e0f39064bd"~~   # its pin, struck 2026-11-03 by the F35 fold below
#: ~~UNFOLDED_CL_BASELINE = 74~~   # 2026-11-03 by the F35 / CL-460 + CL-498..500 fold (prod-e0, ledger addendum 1038; -4 +0: CL-460, CL-498, CL-499, CL-500 FIXED, disposed FOLDED_DONE; arrived none since the pin) MEASURED with tools/ratchet_pin.py at vault efcaffd: 72 with this tree's CL_DISPOSITION, which also carries the uncommitted CL-472 and CL-484 of peers; HEAD plus this fold reads 74, and the arithmetic closes (78 - 4)
#: ~~UNFOLDED_CL_VAULT = "efcaffd5d529c5a1ca303c100894f57884c86802"~~   # its pin, struck 2026-11-03 by the F104 / CL-472 fold below
#: ~~UNFOLDED_CL_BASELINE = 72~~   # 2026-11-03 by the F26 / CL-465 fold (prod-8a, ledger addendum 1034's dated note; -1 +0: CL-465 FIXED, disposed FOLDED_DONE, nothing logged since the pin) MEASURED at vault efcaffd5 on HEAD's dispositions plus "465": 73 without, 72 with, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "efcaffd5d529c5a1ca303c100894f57884c86802"~~   # its pin, struck 2026-11-03 by the F10 / CL-506 fold below
#: ~~UNFOLDED_CL_BASELINE = 73   # 2026-11-03 by the F10 / CL-506 fold (prod-49, dated note under ledger addendum 1036; left since the pin: ; arrived: CL-505) MEASURED with id_registry.measure_pin at vault e0ab064 on HEAD's CL_DISPOSITION plus "506" only, and the arithmetic closes~~
#: ~~UNFOLDED_CL_VAULT = "e0ab0642c7480b6abba0338213ca6911ec259f0d"~~   # its pin, struck 2026-11-03 by the F29 / CL-484 fold below
#: ~~UNFOLDED_CL_BASELINE = 73~~   # 2026-11-03 by the F29 / CL-484 fold (prod-f7, ledger addendum 1033; -1 +1: CL-484 folded onto L68 CR-RESTATED-CACHES; CL-507 arrived since the pin, logged by prod-7a and not yet in repo HEAD's CL_DISPOSITION) MEASURED with id_registry.measure_pin at vault f173546 on repo HEAD 0b9b79e's CL_DISPOSITION plus "484" only, and the arithmetic closes
#: ~~UNFOLDED_CL_BASELINE = 71~~   # 2026-11-03 by the F22 / CL-464 + CL-507 fold (prod-7a, ledger addendum 1041; -2 +0 at the SAME pin: CL-464 folded onto L48 CR-HARNESS-HYGIENE, and CL-507, which the pin read as arrived OPEN, folded onto L48 too) MEASURED with id_registry.measure_pin at vault f173546 on HEAD's CL_DISPOSITION plus "464" and "507" only: left CL-464, CL-507, arrived none. The pin is kept: CL-508 to CL-514 arrived OPEN at later vault commits and are not this fold's to count
#: ~~UNFOLDED_CL_VAULT = "f173546af91aa5e72a31ae801238501fa6f11a6d"~~   # its pin, struck 2026-11-03 by the F10 / CL-503 fold below
#: ~~UNFOLDED_CL_BASELINE = 77~~   # 2026-11-03 by the F10 / CL-503 fold (prod-49, dated note under ledger addendum 1036; left since the pin: CL-503; arrived: CL-508, CL-509, CL-510, CL-511, CL-512, CL-513, CL-514) MEASURED with id_registry.measure_pin at vault 9a0fbea on HEAD's CL_DISPOSITION plus "503" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "9a0fbeae7379a4a624756d02f6b7c6a4a922b760"~~   # its pin, struck 2026-11-03 by the F43 / CL-482 fold below
#: ~~UNFOLDED_CL_BASELINE = 76~~   # 2026-11-03 by the F43 / CL-482 fold (prod-c5, ledger addendum 1048; -1 +0: CL-482 folded onto L31 CR-TRUSTED-PREFIX; nothing arrived since the pin) MEASURED with tools/ratchet_pin.py at vault fd21d90 from a working copy that is repo HEAD's CL_DISPOSITION plus "482" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "fd21d90a273d923aa2e5712372ae6cc849af4e8d"~~   # its pin, struck 2026-11-03 by the F14 / CL-487 fold below
#: ~~UNFOLDED_CL_BASELINE = 75~~   # 2026-11-03 by the F14 / CL-487 fold (prod-e0, ledger addendum 1049; -1 +0: CL-487 FOLDED_DONE; nothing arrived since the pin) MEASURED with id_registry.measure_pin at vault ce8b240 on repo HEAD's CL_DISPOSITION plus "487" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "ce8b240e111cafdaa73c39e9b322244bd1c960a5"~~   # its pin, struck by the fold below
#: ~~UNFOLDED_CL_BASELINE = 75~~   # 2026-11-03 by the F16 / CL-501 fold (prod-c5, ledger addendum 1051; -1 +1: CL-501 folded onto L12 CR-FORWARD-EXPOSURE; CL-515 arrived since the pin, logged by amos-assistant) MEASURED with tools/ratchet_pin.py at vault 7d7784e from a working copy that is repo HEAD's CL_DISPOSITION plus "501" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "7d7784e877fce74bd9602fdf09e2497a3e1b311d"~~   # its pin, struck by the fold below
#: ~~UNFOLDED_CL_BASELINE = 74~~   # 2026-11-03 by the F16 / CL-490 fold (prod-c5, ledger addendum 1053; -1 +0: CL-490 folded onto L12 CR-FORWARD-EXPOSURE as R-CL490-2 was ruled; nothing arrived since the pin) MEASURED with tools/ratchet_pin.py at vault 2218283 from a working copy that is repo HEAD's CL_DISPOSITION plus "490" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "2218283c48518e9d4969c2aa930638c47776c784"~~   # its pin, struck 2026-11-03 by the F65 / CL-203 fold below
#: ~~UNFOLDED_CL_BASELINE = 74~~   # 2026-11-03 by the F65 / CL-203 fold (prod-8a, ledger addendum 1054; -1 +1: CL-203 FIXED, disposed FOLDED_DONE, as R-CL203-1 was ruled (1046); CL-516 arrived since the pin, logged through the door by this fold into F130) MEASURED with id_registry.measure_pin at vault 01d3adc6 on HEAD's dispositions: 75 without "203", 74 with, left none, arrived [516]
#: ~~UNFOLDED_CL_VAULT = "01d3adc62043cd040b83274f38aaf0483b91260d"~~   # its pin, struck by the fold below
#: ~~UNFOLDED_CL_BASELINE = 72~~   # 2026-11-03 by the F124 / CL-485 + CL-496 fold (prod-c5, ledger addendum 1055; -2 +0: CL-485 and CL-496 FOLDED_DONE; nothing arrived since the pin) MEASURED with tools/ratchet_pin.py at vault a098700 from a working copy that is repo HEAD's CL_DISPOSITION plus "485" and "496" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "a098700ac036abd5807824054588997a632bf31d"~~   # its pin, struck 2026-11-03 by the F131 / CL-517 fold below
#: ~~UNFOLDED_CL_BASELINE = 75~~   # 2026-11-03 by the F131 / CL-517 + CL-519 fold (prod-e0, ledger addendum 1059; CL-517 and CL-519 FOLDED_DONE, CL-518, CL-520 and CL-521 logged through the door) MEASURED with id_registry.measure_pin at vault 1b2aa49 on repo HEAD's CL_DISPOSITION plus "517" and "519" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "1b2aa4979f63b2650315b95dd92a5ffedd4586a9"~~   # its pin, struck 2026-11-04 by the F27 / CL-505 fold below
#: ~~UNFOLDED_CL_BASELINE = 86~~   # 2026-11-04 by the F27 / CL-505 fold (prod-c5, ledger addendum 1061; CL-505 onto L34, CL-533 logged through the door into F21; CL-522 to CL-532 arrived from peers since the pin) MEASURED with id_registry.measure_pin at vault 0cf2170 on repo HEAD's CL_DISPOSITION plus "505" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "0cf2170fcf5ccca5fd7c9cd4116d78b6ecb8dc85"~~   # its pin, struck 2026-11-04 by the F09 / CL-502 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # 2026-11-04 by the F09 / CL-502 fold (prod-2f, ledger addendum 1062; -1 +0: CL-502 folded onto L56 CR-LOOP-RECORD; nothing arrived since the pin) MEASURED with id_registry.measure_pin at vault becac2b on HEAD's CL_DISPOSITION plus "502" only
#: ~~UNFOLDED_CL_VAULT = "becac2b378e8b359fa708e244e706d6455937390"~~   # its pin, struck 2026-11-04 by the F16 / CL-523 + CL-525 fold below
#: ~~UNFOLDED_CL_BASELINE = 84~~   # 2026-11-04 by the F16 / CL-523 + CL-525 fold (prod-49, ledger addendum 1067; left since the pin: CL-523, CL-525; arrived: CL-534) MEASURED with id_registry.measure_pin at vault aaecbea on HEAD's CL_DISPOSITION plus "523" and "525" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "aaecbeaa091b3176d8b52f6f27cb2da7e311959d"~~   # its pin, struck 2026-11-04 by the F129 / CL-514 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # 2026-11-04 by the F129 / CL-514 fold (prod-18, ledger addendum 1069; left since the pin: CL-514; arrived: CL-535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551) MEASURED with id_registry.measure_pin at vault e3c3a0e on HEAD's CL_DISPOSITION plus "514" only
#: ~~UNFOLDED_CL_VAULT = "e3c3a0ed5be46b786a3511b0dd301a4c6f120412"~~   # its pin, struck 2026-11-04 by the F16 / CL-545 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # 2026-11-04 by the F16 / CL-545 fold (prod-49, note under ledger addendum 1067; left since the pin: CL-545; arrived: CL-552, CL-553, CL-554) MEASURED with id_registry.measure_pin at vault 947bdb0 on HEAD's CL_DISPOSITION plus "545" only, and the arithmetic closes
#: ~~UNFOLDED_CL_VAULT = "947bdb016d42dd006208fdd00d68fdc2cf90ce20"~~   # its pin, struck 2026-11-04 by the F132 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # 2026-11-04 by the F132 / CL-522 + CL-524 fold (prod-8a, ledger addendum 1074; left since the pin: []; arrived: []) MEASURED with id_registry.measure_pin at vault a7a4c4d on HEAD's CL_DISPOSITION plus "522" and "524"
#: ~~UNFOLDED_CL_VAULT = "a7a4c4d4020d449b1065af350606fd195155790a"~~   # its pin, struck 2026-11-04 by the F17 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # 2026-11-04 by the F17 fold (prod-92, ledger addendum 1078; left since the pin: 07, 50; arrived: 556, 557, 558, 559) MEASURED with id_registry.measure_pin at vault 0191cae on HEAD's CL_DISPOSITION plus "07", "50" and "555"
#: ~~UNFOLDED_CL_VAULT = "0191cae4031ddbcdee9dbd40a3e43922cb4ab996"~~   # its pin, struck 2026-11-04 by the F128 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # 2026-11-04 by the F128 / CL-504 fold (prod-e0, ledger addendum 1077; left since the pin: 504; arrived: none) MEASURED with tools/ratchet_pin.py at vault fae84c9 on HEAD's CL_DISPOSITION plus "504"
#: ~~UNFOLDED_CL_VAULT = "fae84c98d1b302779b8aa2bd88cf6b1279d5eaa3"~~   # its pin, struck 2026-11-04 by the F129 / CL-539 + CL-540 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # 2026-11-04 by the F129 / CL-539 + CL-540 fold (prod-18, ledger addendum 1076; left since the pin: CL-539, CL-540; arrived: CL-560) MEASURED with id_registry.measure_pin at vault ef267a6 on HEAD's CL_DISPOSITION plus "539" and "540" only
#: ~~UNFOLDED_CL_VAULT = "ef267a6fa915a91be119756960781ad2ddc2629c"~~   # its pin, struck 2026-11-04 by the F139 / CL-554 fold below
#: ~~UNFOLDED_CL_BASELINE = 100   # 2026-11-04 by the F139 / CL-554 fold (prod-2f, ledger addendum 1079; CL-554 FOLDED_DONE; arrived since the pin: CL-561) MEASURED with id_registry.measure_pin at vault b8c4529 on HEAD's CL_DISPOSITION plus "554" only~~
#: ~~UNFOLDED_CL_VAULT = "b8c4529a38e33f7dedecf7d7d25da5103ce0899a"~~   # its pin, struck 2026-11-04 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 77~~   # 2026-11-04 by the F118 fold (prod-f7, ledger addendum 1080; 27 rows FOLDED_DONE; arrived since the pin: 562, 565) MEASURED with id_registry.measure_pin at vault 9a19644 on HEAD's CL_DISPOSITION plus F118's rows only
#: ~~UNFOLDED_CL_VAULT = "9a19644493e3a10734211a305f548cc0acb19e10"~~   # its pin, struck 2026-11-04 by the F14 / CL-518 + CL-532 + CL-552 + CL-558 fold below
#: ~~UNFOLDED_CL_BASELINE = 73   # 2026-11-04 by the F14 / CL-518 + CL-532 + CL-552 + CL-558 fold (prod-18, ledger addendum 1081; left since the pin: CL-518, CL-532, CL-552, CL-558; arrived: none) MEASURED with id_registry.measure_pin at vault cf583bf on HEAD's CL_DISPOSITION plus the four rows only~~
#: ~~UNFOLDED_CL_VAULT = "cf583bf4d6e34c0970c4438b8d05ed51b16f6fd5"~~   # its pin, struck 2026-11-06 by CL-567's fold below
#: ~~UNFOLDED_CL_BASELINE = 74~~   # 2026-11-06 by the F118 / CL-567 fold (prod-f7, dated note under ledger addendum 1080; arrived since the pin: 566) MEASURED with id_registry.measure_pin at vault ced714f on HEAD's CL_DISPOSITION plus "567" only
#: ~~UNFOLDED_CL_VAULT = "ced714fe902e62a50371448c720ff36663195e65"~~   # its pin, struck 2026-11-06 by the F140 / CL-572 + CL-573 fold below
#: ~~UNFOLDED_CL_BASELINE = 79~~   # 2026-11-06 by the F140 / CL-572 + CL-573 fold (prod-18; arrived since the pin: 568, 569, 570, 571, 574) MEASURED with id_registry.measure_pin at vault 74c89a3
#: ~~UNFOLDED_CL_VAULT = "74c89a3c32d18fb2d2bae1baac2f43d77359655b"~~   # its pin, struck 2026-11-06 by the F04 / CL-570 + CL-571 fold below
#: ~~UNFOLDED_CL_BASELINE = 80~~   # 2026-11-06 by the F04 / CL-570 + CL-571 fold (prod-49, ledger addendum 1092; left since the pin: CL-570, CL-571; arrived: 575, 576, 577) MEASURED with id_registry.measure_pin at vault a2f9c8d
#: ~~UNFOLDED_CL_VAULT = "a2f9c8dff2fb9b36f0c873e6c60f47d48a5f3bf2"~~   # its pin, struck 2026-11-06 by the F89 / CL-299 + CL-569 fold below
#: ~~UNFOLDED_CL_BASELINE = 78~~   # 2026-11-06 by the F89 / CL-299 + CL-569 fold (prod-55, ledger addendum 1090; left since the pin: CL-299, CL-569; arrived: none) MEASURED with tools/ratchet_pin.py at vault 293305d
#: ~~UNFOLDED_CL_VAULT = "293305da1f30f9bca40c61d6a251356b8ac91f2e"~~   # its pin, struck 2026-11-09 by the F142 / CL-576 + CL-577 fold below
#: ~~UNFOLDED_CL_BASELINE = 78~~   # 2026-11-09 by the F142 / CL-576 + CL-577 fold (prod-53, ledger addendum 1100; left since the pin: CL-576, CL-577; arrived: CL-578, CL-579) MEASURED with tools/ratchet_pin.py at vault ad414cf
#: ~~UNFOLDED_CL_VAULT = "ad414cf056d7787ae8bda9d7c7fef4703e1e2579"~~   # its pin, struck 2026-11-09 by the F119 / CL-580 fold below
#: ~~UNFOLDED_CL_BASELINE = 80~~   # 2026-11-09 by the F119 / CL-580 fold (amos-assistant, ledger addendum 1101; left since the pin: CL-580; arrived: CL-580, CL-581, CL-582) MEASURED with tools/ratchet_pin.py at vault 48a6bee
#: ~~UNFOLDED_CL_VAULT = "48a6bee3059f1348226d66368f94037d7e8e00b9"~~   # its pin, struck 2026-11-09 by the F10 / CL-529 + CL-531 + CL-553 + CL-561 fold below
#: ~~UNFOLDED_CL_BASELINE = 76~~   # 2026-11-09 by the F10 / CL-529 + CL-531 + CL-553 + CL-561 fold (prod-8a closing codex-f10-20261106's build, ledger addendum 1094; left since the pin: CL-529, CL-531, CL-553, CL-561; arrived: none) MEASURED with tools/ratchet_pin.py at vault 48a6bee
#: ~~UNFOLDED_CL_VAULT = "48a6bee3059f1348226d66368f94037d7e8e00b9"~~   # its pin, struck 2026-11-09 by the F144 / CL-583 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-09 by the F144 / CL-583 fold (prod-8a, ledger addendum 1102; left since the pin: none, CL-583 arrived and left after it; arrived: CL-584 to CL-594) MEASURED with tools/ratchet_pin.py at vault aaefd2a
#: ~~UNFOLDED_CL_VAULT = "aaefd2a0d3fae216e6afe7880a494dc88f8bb389"~~   # its pin, struck 2026-11-09 by the F140 / CL-591 + CL-592 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # 2026-11-09 by the F140 / CL-591 + CL-592 fold (prod-6c, ledger addendum 1103; left since the pin: CL-591, CL-592; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9a5b6f1
#: ~~UNFOLDED_CL_VAULT = "9a5b6f1def765599e734b36006e402f1ebb1fd0d"~~   # its pin, struck 2026-11-09 by the F145 / CL-593 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-09 by the F145 / CL-593 fold (prod-8a, ledger addendum 1104; left since the pin: CL-593; arrived: CL-595, CL-596, CL-597) MEASURED with tools/ratchet_pin.py at vault 2a261ef
#: ~~UNFOLDED_CL_VAULT = "2a261ef9ddc623905a5a592edf33a7d8f5c55a5e"~~   # its pin, struck 2026-11-10 by the F140 / CL-598 + CL-599 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-10 by the F140 / CL-598 + CL-599 fold (prod-6c, ledger addendum 1105; left since the pin: none, CL-598 and CL-599 arrived and left after it; arrived: none) MEASURED with tools/ratchet_pin.py at vault 49f9b23
#: ~~UNFOLDED_CL_VAULT = "49f9b235daf1e2d5ed389c90daaa79021772e1ac"~~   # its pin, struck 2026-11-10 by the F140 / CL-600 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-10 by the F140 / CL-600 fold (prod-6c, ledger addendum 1106; left since the pin: none, CL-600 arrived and left after it; arrived: none) MEASURED with tools/ratchet_pin.py at vault c6ce57a
#: ~~UNFOLDED_CL_VAULT = "c6ce57a2fa3a2e50b34d474ded43559857958e6f"~~   # its pin, struck 2026-11-10 by the F140 / CL-601 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-10 by the F140 / CL-601 fold (prod-6c, ledger addendum 1108; left since the pin: none, CL-601 arrived and left after it; arrived: none) MEASURED with tools/ratchet_pin.py at vault 119ee0d
#: ~~UNFOLDED_CL_VAULT = "119ee0dee1631465d374359125267139140366a1"~~   # its pin, struck 2026-11-10 by the F140 / CL-602 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-10 by the F140 / CL-602 fold (prod-6c, ledger addendum 1109; left since the pin: none, CL-602 arrived and left after it; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5c7d74f
#: ~~UNFOLDED_CL_VAULT = "5c7d74f119ac721ae885ff6d9fb63ef0b4692328"~~   # its pin, struck 2026-11-10 by the F146 / CL-603 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # 2026-11-10 by the F146 / CL-603 fold (prod-8a, ledger addendum 1111; left since the pin: none, CL-603 arrived and left after it; arrived: CL-604 to CL-611) MEASURED with tools/ratchet_pin.py at vault bc0334f
#: ~~UNFOLDED_CL_VAULT = "bc0334f4a4860d3018e0a6845aaf907cdb3bb1ee"~~   # its pin, struck 2026-11-10 by the F140 / CL-606 + CL-608..611 fold below
#: ~~UNFOLDED_CL_BASELINE = 91~~   # 2026-11-10 by the F140 / CL-606 + CL-608..611 fold (prod-6c, ledger addendum 1112; left since the pin: CL-606, CL-608, CL-609, CL-610, CL-611; arrived: CL-612) MEASURED with tools/ratchet_pin.py at vault c8285e8
#: ~~UNFOLDED_CL_VAULT = "c8285e8532a341a53a8a0e525d31d6ad45400a70"~~   # its pin, struck 2026-11-10 by the F140 / CL-604 fold below
#: ~~UNFOLDED_CL_BASELINE = 90~~   # 2026-11-10 by the F140 / CL-604 fold (prod-6c, ledger addendum 1115; left since the pin: CL-604; arrived: none) MEASURED with tools/ratchet_pin.py at vault f7e938a
#: ~~UNFOLDED_CL_VAULT = "f7e938abfb4218e498b490e14bc4b5412bfcc9f2"~~   # its pin, struck 2026-11-10 by the F140 / CL-607 fold below
#: ~~UNFOLDED_CL_BASELINE = 89~~   # 2026-11-10 by the F140 / CL-607 fold (prod-6c, ledger addendum 1117; left since the pin: CL-607; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9aa0126
#: ~~UNFOLDED_CL_VAULT = "9aa012625278ae592fdcc4bb1e387c18274c89ff"~~   # its pin, struck 2026-11-10 by the F119 / CL-594 + CL-605 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-10 by the F119 / CL-594 + CL-605 fold (prod-8a, ledger addendum 1118; left since the pin: CL-594, CL-605; arrived: none) MEASURED with tools/ratchet_pin.py at vault e1ae76a
#: ~~UNFOLDED_CL_VAULT = "e1ae76a8ff6efdbeb7f8665ec7ea057cbdf7e7cd"~~   # its pin, struck 2026-11-10 by the F140 / CL-617 fold below
#: ~~UNFOLDED_CL_BASELINE = 91~~   # 2026-11-10 by the F140 / CL-617 fold (prod-6c, ledger addendum 1120; left since the pin: CL-617; arrived: CL-613, CL-614, CL-615, CL-616, CL-617) MEASURED with tools/ratchet_pin.py at vault 2e0f7bf
#: ~~UNFOLDED_CL_VAULT = "2e0f7bf59b58ff9c66d16a972b325f4c58027547"~~   # its pin, struck 2026-11-10 by the F147 / CL-584 fold below
#: ~~UNFOLDED_CL_BASELINE = 94~~   # 2026-11-10 by the F147 / CL-584 fold (prod-3c, ledger addendum 1119; left since the pin: CL-584; arrived: CL-618, CL-619, CL-620, CL-621) MEASURED with tools/ratchet_pin.py at vault bd9e161
#: ~~UNFOLDED_CL_VAULT = "bd9e16175868bcefe9a490e4c2981d57bf0cd71c"~~   # its pin, struck 2026-11-10 by the F147 / CL-614 fold below
#: ~~UNFOLDED_CL_BASELINE = 94~~   # 2026-11-10 by the F147 / CL-614 fold (prod-3c, ledger ~~addendum 1123~~ addendum 1124, corrected 2026-11-10: 1123 is prod-db's F150; left since the pin: CL-614; arrived: CL-622) MEASURED with tools/ratchet_pin.py at vault f3a06ba
#: ~~UNFOLDED_CL_VAULT = "f3a06ba2eec47b9542655e970afa651343c877de"~~   # its pin, struck 2026-11-10 by the F148 / CL-615 fold below
#: ~~UNFOLDED_CL_BASELINE = 94~~   # 2026-11-10 by the F148 / CL-615 fold (prod-6c, ledger addendum 1121; left since the pin: CL-615; arrived: CL-623) MEASURED with tools/ratchet_pin.py at vault 9d1e02d
#: ~~UNFOLDED_CL_VAULT = "9d1e02d8bb8b8d037bd29ef17a522a00614d0098"~~   # its pin, struck 2026-11-10 by the F150 / CL-620 + CL-621 fold below
#: ~~UNFOLDED_CL_BASELINE = 92   # 2026-11-10 by the F150 / CL-620 + CL-621 fold (prod-db, ledger addendum 1123; left since the pin: CL-620, CL-621; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9397ba7~~
#: ~~UNFOLDED_CL_VAULT = "9397ba75366c2b39e743a9a92b967dae3c5e5bec"~~   # its pin, struck 2026-11-10 by the F139 hand #2 fold below
#: ~~UNFOLDED_CL_BASELINE = 91~~   # 2026-11-10 by the F139 hand #2 fold (prod-0d, ledger addendum 1126; left since the pin: CL-560, CL-574, CL-623; arrived: CL-624, CL-625) MEASURED with tools/ratchet_pin.py at vault 93156ba
#: ~~UNFOLDED_CL_VAULT = "93156ba3903dfde0ca599047d85f81409807a451"~~   # its pin, struck 2026-11-11 by the F140 / CL-628 fold below
#: ~~UNFOLDED_CL_BASELINE = 94   # 2026-11-11 by the F140 / CL-628 fold (prod-6c, a note under ledger addendum 1120; left since the pin: CL-628; arrived: CL-626, CL-627, CL-628, CL-629) MEASURED with tools/ratchet_pin.py at vault a3f97dd~~
#: ~~UNFOLDED_CL_VAULT = "a3f97dd4cd3a0356a91e21661c0c0c3a6eff8a57"~~   # its pin, struck 2026-11-11 by the F139 / CL-625 fold below
#: ~~UNFOLDED_CL_BASELINE = 93   # 2026-11-11 by the F139 / CL-625 fold (prod-0d, ledger addendum 1128; left since the pin: CL-625; arrived: none) MEASURED with tools/ratchet_pin.py at vault a96cbc0~~
#: ~~UNFOLDED_CL_VAULT = "a96cbc0f4f0329d6ae446e4c2cacbdd80610d835"~~   # its pin, struck 2026-11-11 by the F131 / CL-568 + CL-578 fold below
#: ~~UNFOLDED_CL_BASELINE = 97   # 2026-11-11 by the F131 / CL-568 + CL-578 fold (prod-a1, F131 closing addendum; left since the pin: CL-568, CL-578; arrived: CL-630, CL-631, CL-632, CL-633, CL-634, CL-635) MEASURED with tools/ratchet_pin.py at vault 874fc2c~~
#: ~~UNFOLDED_CL_VAULT = "874fc2cce588739b546650b2c27d1c65d8262c3a"~~   # its pin, struck 2026-11-11 by the F152 / CL-635 fold below
#: ~~UNFOLDED_CL_BASELINE = 98   # 2026-11-11 by the F152 / CL-635 fold (A6, ledger addendum 1132; left since the pin: CL-635; arrived: CL-636, CL-637) MEASURED with tools/ratchet_pin.py at vault 28e6845~~
#: ~~UNFOLDED_CL_VAULT = "28e6845084322cf8e08172f5aa1cde766aa67137"~~   # its pin, struck 2026-11-11 by the F150 / CL-624 fold below
#: ~~UNFOLDED_CL_BASELINE = 105   # 2026-11-11 by the F150 / CL-624 fold (prod-db, ledger addendum 1136; left since the pin: CL-624; arrived: CL-638, CL-639, CL-640, CL-641, CL-642, CL-643, CL-644, CL-645) MEASURED with tools/ratchet_pin.py at vault 83ccdca~~
#: ~~UNFOLDED_CL_VAULT = "83ccdca786ff1d034c863c660aba511a31443014"~~   # its pin, struck 2026-11-11 by the F151 / CL-632..634 fold below
#: ~~UNFOLDED_CL_BASELINE = 103   # 2026-11-11 by the F151 / CL-632, CL-633, CL-634 fold (A7, ledger addendum 1135; left since the pin: CL-632, CL-633, CL-634; arrived: CL-646) MEASURED with tools/ratchet_pin.py at vault ab718e9~~
#: ~~UNFOLDED_CL_VAULT = "ab718e906460cbb442734d87628966192c70af3e"~~   # its pin, struck 2026-11-11 by the F154 / CL-646 + CL-647 fold below
#: ~~UNFOLDED_CL_BASELINE = 108   # 2026-11-11 by the F154 / CL-646 + CL-647 fold (A6, ledger addendum 1137; left since the pin: CL-646, and CL-647 logged and folded inside the window; arrived: CL-648, CL-649, CL-650, CL-651, CL-652, CL-653) MEASURED with tools/ratchet_pin.py at vault 6354542~~
#: ~~UNFOLDED_CL_VAULT = "63545421f97788d6daa33fc2be0ec426353e2672"~~   # its pin, struck 2026-11-11 by the F133 / CL-527, CL-528 fold below
#: ~~UNFOLDED_CL_BASELINE = 106   # 2026-11-11 by the F133 / CL-527, CL-528 fold (A5, ledger addendum 1138; left since the pin: CL-527, CL-528; arrived: none) MEASURED with tools/ratchet_pin.py at vault 6354542~~
#: ~~UNFOLDED_CL_VAULT = "63545421f97788d6daa33fc2be0ec426353e2672"~~   # its pin, struck 2026-11-11 by the F35 / CL-638 fold below
#: ~~UNFOLDED_CL_BASELINE = 105   # 2026-11-11 by the F35 / CL-638 fold (A8, ledger addendum 1140; left since the pin: CL-638; arrived: none) MEASURED with tools/ratchet_pin.py at vault 32102cd~~
#: ~~UNFOLDED_CL_VAULT = "32102cde9bcb18ea587a90bcaf477e798dca732a"~~   # its pin, struck 2026-11-11 by the F72 / CL-530 fold below
#: ~~UNFOLDED_CL_BASELINE = 104   # 2026-11-11 by the F72 / CL-530 fold (A9, ledger addendum 1139; left since the pin: CL-530; arrived: none) MEASURED with tools/ratchet_pin.py at vault 32102cd~~
#: ~~UNFOLDED_CL_VAULT = "32102cde9bcb18ea587a90bcaf477e798dca732a"~~   # its pin, struck 2026-11-11 by the F134 / CL-534, CL-651 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # 2026-11-11 by the F134 / CL-534, CL-651 fold (A7, ledger addendum 1142; left since the pin: CL-534, CL-651; arrived: none) MEASURED with tools/ratchet_pin.py at vault b122c13
#: ~~UNFOLDED_CL_VAULT = "b122c13a5fab9471c69ffcc73dc04697b3c1f7b9"~~   # its pin, struck 2026-11-11 by the F20 / CL-556 + CL-650 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # 2026-11-11 by the F20 / CL-556 + CL-650 fold (A4, ledger addendum 1141; left since the pin: CL-556, CL-650; arrived: none) MEASURED with tools/ratchet_pin.py at vault 43b29a8
#: ~~UNFOLDED_CL_VAULT = "43b29a8d6a658ca4afb16bef6348e289170ed905"~~   # its pin, struck 2026-11-11 by the F132 / CL-557, CL-595 fold below
#: ~~UNFOLDED_CL_BASELINE = 99   # 2026-11-11 by the F132 / CL-557 + CL-595 fold (A2, ledger addendum 1145; left since the pin: CL-557, CL-595; arrived: CL-654) MEASURED with tools/ratchet_pin.py at vault a6857e5~~
#: ~~UNFOLDED_CL_VAULT = "a6857e50aa22bff65ab639cd63cb47c2182d5ad9"~~   # its pin, struck 2026-11-11 by the F155 / CL-648 fold below
#: ~~UNFOLDED_CL_BASELINE = 99   # 2026-11-11 by the F155 / CL-648 fold (A10, ledger addendum 1144; left since the pin: CL-648; arrived: CL-655) MEASURED with tools/ratchet_pin.py at vault 32e8082~~
#: ~~UNFOLDED_CL_VAULT = "32e8082b1a35428b7be4fb5cace6df47c67f95ad"~~   # its pin, struck 2026-11-11 by the F125 / CL-486 fold below
#: ~~UNFOLDED_CL_BASELINE = 98   # 2026-11-11 by the F125 / CL-486 fold (A3, ledger addendum 1146; left since the pin: CL-486; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5154ccf~~   # struck 2026-11-11 by the F119 / CL-643 + CL-649 fold below
#: ~~UNFOLDED_CL_VAULT = "5154ccfef9b1e6c8cba276ed77df82525cb91406"~~   # its pin, struck 2026-11-11 by the F119 / CL-643 + CL-649 fold below
#: ~~UNFOLDED_CL_BASELINE = 97   # 2026-11-11 by the F119 / CL-643 + CL-649 fold (A1, ledger addendum 1143; left since the pin: CL-643, CL-649; arrived: CL-656) MEASURED with tools/ratchet_pin.py at vault a39ff5a~~
#: ~~UNFOLDED_CL_BASELINE = 96   # 2026-11-11 by the F153 / CL-541 + CL-654 fold (A6; left since the pin: CL-541, CL-654; arrived: CL-657) MEASURED with tools/ratchet_pin.py at vault 01df20c~~   # struck 2026-11-11 by the F157 / CL-653 fold below
#: ~~UNFOLDED_CL_VAULT = "01df20cadd0231df78664534c9bc330659becf57"~~   # its pin, struck 2026-11-11 by the F157 / CL-653 fold below
#: ~~UNFOLDED_CL_BASELINE = 97   # 2026-11-11 by the F157 / CL-653 fold (A5, ~~ledger addendum 1148~~ ledger addendum 1150; left since the pin: CL-653; arrived: CL-658, CL-659) MEASURED with tools/ratchet_pin.py at vault 2f278c8~~   # struck 2026-11-11 by the F135 / CL-536 fold below
#: ~~UNFOLDED_CL_VAULT = "2f278c882ae8b4fad02704744d0048361ba3e33e"~~   # its pin, struck 2026-11-11 by the F135 / CL-536 fold below
#: ~~UNFOLDED_CL_BASELINE = 98   # 2026-11-11 by the F135 / CL-536 fold (A8, ledger addendum 1152; left since the pin: CL-536; arrived: CL-660, CL-661) MEASURED with tools/ratchet_pin.py at vault a491389~~   # struck 2026-11-11 by the F91 / CL-639 + CL-640 fold below
#: ~~UNFOLDED_CL_VAULT = "a491389ac41f7b3cc7f6230cd5ce9bf21951fd79"~~   # its pin, struck 2026-11-11 by the F91 / CL-639 + CL-640 fold below
#: ~~UNFOLDED_CL_BASELINE = 96   # 2026-11-11 by the F91 / CL-639 + CL-640 fold (A2, ledger addendum 1153; left since the pin: CL-639, CL-640; arrived: none) MEASURED with tools/ratchet_pin.py at vault e3c81f0~~
#: ~~UNFOLDED_CL_VAULT = "e3c81f0807016f01fb02d1e6c478be5c13f7d1b4"~~   # its pin, struck 2026-11-11 by the F160 / CL-658 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # 2026-11-11 by the F160 / CL-658 fold (A10, ledger addendum 1151; left since the pin: CL-658; arrived: none) MEASURED with tools/ratchet_pin.py at vault e3c81f0
#: ~~UNFOLDED_CL_VAULT = "e3c81f0807016f01fb02d1e6c478be5c13f7d1b4"~~   # its pin, struck 2026-11-11 by the F27 / CL-641, CL-642, CL-645, CL-657 fold below
#: ~~UNFOLDED_CL_BASELINE = 91   # 2026-11-11 by the F27 / CL-641 + CL-642 + CL-645 + CL-657 fold (A4, ledger addendum 1154; left since the pin: CL-641, CL-642, CL-645, CL-657; arrived: none) MEASURED with tools/ratchet_pin.py at vault ae13bbd~~   # struck 2026-11-11 by the F159 / CL-656 fold below
#: ~~UNFOLDED_CL_VAULT = "ae13bbd33f41691df46095fdda721689c7e131c1"~~   # its pin, struck 2026-11-11 by the F159 / CL-656 fold below
#: ~~UNFOLDED_CL_BASELINE = 90   # 2026-11-11 by the F159 / CL-656 fold (A1, ledger addendum 1149; left since the pin: CL-656; arrived: none) MEASURED with tools/ratchet_pin.py at vault ae13bbd~~   # struck 2026-11-11 by the F106 / CL-566 + CL-660 fold below
#: ~~UNFOLDED_CL_VAULT = "ae13bbd33f41691df46095fdda721689c7e131c1"~~   # its pin, struck 2026-11-11 by the F106 / CL-566 + CL-660 fold below
#: ~~UNFOLDED_CL_BASELINE = 88~~   # 2026-11-11 by the F106 / CL-566 + CL-660 fold (A9, ledger addendum 1156; left since the pin: CL-566, CL-660; arrived: none) MEASURED with tools/ratchet_pin.py at vault c376187
#: ~~UNFOLDED_CL_VAULT = "c3761873c927cb5137fae26dfbded8a7aaa047c2"~~   # its pin, struck 2026-11-11 by the F100 / CL-462 fold below
#: ~~UNFOLDED_CL_BASELINE = 87   # 2026-11-11 by the F100 / CL-462 fold (A5, ledger addendum 1157; left since the pin: CL-462; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4a215ca~~   # struck 2026-11-11 by the F142 / CL-622 + CL-662 fold below
#: ~~UNFOLDED_CL_VAULT = "4a215ca9ab1f6dfe214b7f888f39e99864d35c18"~~   # its pin, struck 2026-11-11 by the F142 / CL-622 + CL-662 fold below
#: ~~UNFOLDED_CL_BASELINE = 87~~   # 2026-11-11 by the F142 / CL-622 + CL-662 fold (A3, ledger addendum 1158; left since the pin: CL-622, CL-662; arrived: CL-662, CL-663) MEASURED with tools/ratchet_pin.py at vault d018edf
#: ~~UNFOLDED_CL_VAULT = "d018edf4b87c9b2c28cc9fa76ffc7c85f7a233bc"~~   # its pin, struck 2026-11-11 by the F109 / CL-463 fold below
#: ~~UNFOLDED_CL_BASELINE = 87   # 2026-11-11 by the F109 / CL-463 + CL-665 fold (A4, ledger addendum 1160; left since the pin: CL-463, CL-665; arrived: CL-664, CL-665) MEASURED with tools/ratchet_pin.py at vault d29bbc3~~   # struck 2026-11-11 by the F156 / CL-652 fold below
#: ~~UNFOLDED_CL_VAULT = "d29bbc38ba35e20bb02809210fba3a117e28f16c"~~   # its pin, struck 2026-11-11 by the F156 / CL-652 fold below
#: ~~UNFOLDED_CL_BASELINE = 86   # 2026-11-11 by the F156 / CL-652 fold (A8, ledger addendum 1161; left since the pin: CL-652; arrived: none) MEASURED with tools/ratchet_pin.py at vault fc92bb3~~   # struck 2026-11-11 by the F149 / CL-618 + CL-619 + CL-630 fold below
#: ~~UNFOLDED_CL_VAULT = "fc92bb348c02e5708356abfacf1393b9e764d878"~~   # its pin, struck 2026-11-11 by the F149 / CL-618 + CL-619 + CL-630 fold below
#: ~~UNFOLDED_CL_BASELINE = 83~~   # 2026-11-11 by the F149 / CL-618 + CL-619 + CL-630 fold (A1, ledger addendum 1162; left since the pin: CL-618, CL-619, CL-630; arrived: none) MEASURED with tools/ratchet_pin.py at vault 96375c8
#: ~~UNFOLDED_CL_VAULT = "96375c831c2d1d6038ab71e8925a315ec1620ff7"~~   # its pin, struck 2026-11-11 by the F22 / CL-546, CL-644, CL-659, CL-661 fold below
#: ~~UNFOLDED_CL_BASELINE = 79~~   # 2026-11-11 by the F22 / CL-546 + CL-644 + CL-659 + CL-661 fold (A2, ledger addendum 1163; left since the pin: CL-546, CL-644, CL-659, CL-661; arrived: none) MEASURED with tools/ratchet_pin.py at vault ae4639e
#: ~~UNFOLDED_CL_VAULT = "ae4639edfb944264dd5d22afd216a448042af57a"~~   # its pin, struck 2026-11-11 by the F153 / CL-520, CL-521, CL-629 fold below
#: ~~UNFOLDED_CL_BASELINE = 77   # 2026-11-11 by the F153 / CL-520 + CL-521 + CL-629 fold (A6, ledger addendum 1164; left since the pin: CL-520, CL-521, CL-629; arrived: CL-666) MEASURED with tools/ratchet_pin.py at vault 57249c1~~   # struck 2026-11-11 by the F158 / CL-655 fold below
#: ~~UNFOLDED_CL_VAULT = "57249c1a1598eca8030b2264480b726340c43ae1"~~   # its pin, struck 2026-11-11 by the F158 / CL-655 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-11 by the F158 / CL-655 fold (A9, ledger addendum 1165; left since the pin: CL-655; arrived: none) MEASURED with tools/ratchet_pin.py at vault c710469~~   # struck 2026-11-12 by the F160 / CL-667 fold below
#: ~~UNFOLDED_CL_VAULT = "c7104693942373a7ce63f2d0e38a563a49760316"~~   # its pin, struck 2026-11-12 by the F160 / CL-667 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-12 by the F160 / CL-667 fold (A10, ledger addendum 1166; CL-667 arrived and left since the pin; nothing else) MEASURED with tools/ratchet_pin.py at vault c1cda40~~   # struck 2026-11-12 by the F160 / CL-668 fold below
#: ~~UNFOLDED_CL_VAULT = "c1cda408466df31f8e53a884decc734746b8869f"~~   # its pin, struck 2026-11-12 by the F160 / CL-668 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-12 by the F160 / CL-668 fold (A10, ledger addendum 1168; CL-668 arrived and left since the pin; nothing else) MEASURED with tools/ratchet_pin.py at vault 4919207~~   # struck 2026-11-12 by the F160 / CL-669 + CL-670 fold below
#: ~~UNFOLDED_CL_VAULT = "4919207b258e458aaab04fa2ffd0254e3d302063"~~   # its pin, struck 2026-11-12 by the F160 / CL-669 + CL-670 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-12 by the F160 / CL-669 + CL-670 fold (A10, ledger addendum 1169; CL-669 and CL-670 arrived and left since the pin; nothing else) MEASURED with tools/ratchet_pin.py at vault 483ab1c~~   # struck 2026-11-12 by the F140 / CL-673 + CL-674 + CL-675 fold below
#: ~~UNFOLDED_CL_VAULT = "483ab1cba0e6e896186e88d97f6e96b72c4a559e"~~   # its pin, struck 2026-11-12 by the F140 / CL-673 + CL-674 + CL-675 fold below
#: ~~UNFOLDED_CL_BASELINE = 81   # 2026-11-12 by the F140 / CL-673 + CL-674 + CL-675 fold (A10, ledger addendum 1171; CL-673, CL-674 and CL-675 arrived and left since the pin; arrived: CL-671, CL-672, CL-676, CL-677, CL-678) MEASURED with tools/ratchet_pin.py at vault 7cd42b9~~   # struck 2026-11-12 by the F125 / CL-663 fold below
#: ~~UNFOLDED_CL_VAULT = "7cd42b95cdd4964ffb225a745dde2f9ce7213403"~~   # its pin, struck 2026-11-12 by the F125 / CL-663 fold below
#: ~~UNFOLDED_CL_BASELINE = 80   # 2026-11-12 by the F125 / CL-663 fold (A3, ledger addendum 1173; CL-663 left since the pin; nothing arrived) MEASURED with tools/ratchet_pin.py at vault 3074e6b~~   # struck 2026-11-12 by the F140 / CL-677 + CL-678 fold below
#: ~~UNFOLDED_CL_VAULT = "3074e6bcbac19c6f1e99e615cced54b4b104495f"~~   # its pin, struck 2026-11-12 by the F140 / CL-677 + CL-678 fold below
#: ~~UNFOLDED_CL_BASELINE = 79   # 2026-11-12 by the F140 / CL-677 + CL-678 fold (A10, ledger addendum of this date; left since the pin: CL-677, CL-678; arrived: CL-679) MEASURED with tools/ratchet_pin.py at vault dbd4611~~   # struck 2026-11-12 by the F58 / CL-636 + CL-637 fold below
#: ~~UNFOLDED_CL_VAULT = "dbd4611034c684227be8fe917d1eb24ce7fc32d2"~~   # its pin, struck 2026-11-12 by the F58 / CL-636 + CL-637 fold below
#: ~~UNFOLDED_CL_BASELINE = 77   # 2026-11-12 by the F58 / CL-636 + CL-637 fold (A4, ledger addendum ~~1175~~ 1176 (1175 is A10's F140); CL-636 and CL-637 left since the pin; nothing arrived) MEASURED with tools/ratchet_pin.py at vault dbd4611~~   # struck 2026-11-12 by the F138 / CL-538 fold below
#: ~~UNFOLDED_CL_VAULT = "dbd4611034c684227be8fe917d1eb24ce7fc32d2"~~   # its pin, struck 2026-11-12 by the F138 / CL-538 fold below
#: ~~UNFOLDED_CL_BASELINE = 77   # 2026-11-12 by the F138 / CL-538 fold (A9, ledger addendum of this date; since the old pin dbd4611: left CL-538, arrived CL-680) MEASURED with tools/ratchet_pin.py at vault aaf0067~~   # struck 2026-11-12 by the F138 / CL-680 fold below
#: ~~UNFOLDED_CL_VAULT = "aaf0067d5e21b7f43774ced85a93eb86aaf0b1e3"~~   # its pin, struck 2026-11-12 by the F138 / CL-680 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-12 by the F138 / CL-680 fold (A9, ledger addendum of this date; since the pin aaf0067: left CL-680, nothing arrived) MEASURED with tools/ratchet_pin.py at vault 784c0f1~~   # struck 2026-11-12 by the F160 / CL-681 fold below
#: ~~UNFOLDED_CL_VAULT = "784c0f1caf3c2a1463b544bb41f053ffcce70a6a"~~   # its pin, struck 2026-11-12 by the F160 / CL-681 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-12 by the F160 / CL-681 fold (A10, ledger addendum of this date; CL-681 arrived and left since the pin; nothing else) MEASURED with tools/ratchet_pin.py at vault 4a71807~~   # struck 2026-11-12 by the F98 / CL-544 + CL-672 fold below
#: ~~UNFOLDED_CL_VAULT = "4a71807eeedd97c94f63b91bf14bcbd899664e6f"~~   # its pin, struck 2026-11-12 by the F98 / CL-544 + CL-672 fold below
#: ~~UNFOLDED_CL_BASELINE = 74   # 2026-11-12 by the F98 / CL-544 + CL-672 fold (A2, ledger addendum 1179; CL-544 and CL-672 left since the pin; nothing arrived) MEASURED with tools/ratchet_pin.py at vault 614c0d4~~   # struck 2026-11-12 by the F96 / CL-333 + CL-483 fold below
#: ~~UNFOLDED_CL_VAULT = "614c0d4dbff5155cf07e6da181025d0fa7493230"~~   # its pin, struck 2026-11-12 by the F96 / CL-333 + CL-483 fold below
#: ~~UNFOLDED_CL_BASELINE = 78   # 2026-11-12 by the F96 / CL-333 + CL-483 fold (A3, ledger addendum 1180; CL-333 and CL-483 left since the pin; arrived: CL-682, CL-683, CL-684, CL-685, CL-686, CL-687) MEASURED with tools/ratchet_pin.py at vault 91f1349~~   # struck 2026-11-13 by the F110 / CL-381 fold below
#: ~~UNFOLDED_CL_VAULT = "91f1349c252a72c746b6fe4d854fd72cf3304087"~~   # its pin, struck 2026-11-13 by the F110 / CL-381 fold below
#: ~~UNFOLDED_CL_BASELINE = 79   # 2026-11-13 by the F110 / CL-381 fold (A4, ledger addendum 1182; CL-381 left since the pin; arrived: CL-688, CL-689) MEASURED with tools/ratchet_pin.py at vault fd30564~~   # struck 2026-11-13 by the F164 / CL-679 fold below
#: ~~UNFOLDED_CL_VAULT = "fd30564d48922f28c3d27adc19469a1a03e2ae62"~~   # its pin, struck 2026-11-13 by the F164 / CL-679 fold below
#: ~~UNFOLDED_CL_BASELINE = 80   # 2026-11-13 by the F164 / CL-679 fold (A7, ledger addendum 1181; CL-679 left since the pin fd30564; arrived: CL-690, CL-691) MEASURED with tools/ratchet_pin.py at vault 4dcaf51~~   # struck 2026-11-13 by the F114 / CL-399 + CL-688 fold below
#: ~~UNFOLDED_CL_VAULT = "4dcaf51086d261617c1a9d6ea5f229e89b49d334"~~   # its pin, struck 2026-11-13 by the F114 / CL-399 + CL-688 fold below
#: ~~UNFOLDED_CL_BASELINE = 84   # 2026-11-13 by the F114 / CL-399 + CL-688 fold (A9, ledger addendum 1183; CL-399 and CL-688 left since the pin 4dcaf51; arrived: CL-692, CL-693, CL-694, CL-695, CL-696, CL-697) MEASURED with tools/ratchet_pin.py at vault f45acc3~~   # struck 2026-11-13 by the F21 / CL-360 + CL-453 + CL-533 fold below
#: ~~UNFOLDED_CL_VAULT = "f45acc370e785775f6c60020e253ab303dc97f42"~~   # its pin, struck 2026-11-13 by the F21 fold below
#: ~~UNFOLDED_CL_BASELINE = 85   # 2026-11-13 by the F21 / CL-360 + CL-453 + CL-533 fold (A5, ledger addendum 1184; CL-360, CL-453 and CL-533 left since the pin f45acc3; arrived: CL-698, CL-699, CL-700, CL-701) MEASURED with tools/ratchet_pin.py at vault 02e6d7b~~   # struck 2026-11-13 by the F165 / CL-386 fold below
#: ~~UNFOLDED_CL_VAULT = "02e6d7b38276c5038d59583d14b0c6660fb16d24"~~   # its pin, struck 2026-11-13 by the F165 / CL-386 fold below
#: ~~UNFOLDED_CL_BASELINE = 89   # 2026-11-13 by the F165 / CL-386 fold (A7, ledger addendum 1186; CL-386 left since the pin 02e6d7b; arrived: CL-702, CL-703, CL-704, CL-705, CL-706) MEASURED with tools/ratchet_pin.py at vault aa6838c~~   # struck 2026-11-13 by the F126 / CL-489 fold below
#: ~~UNFOLDED_CL_VAULT = "aa6838ca0fb50fbe88b99cbc637bb28f4c082cb5"~~   # its pin, struck 2026-11-13 by the F126 / CL-489 fold below
#: ~~UNFOLDED_CL_BASELINE = 88   # 2026-11-13 by the F126 / CL-489 fold (A8, ledger addendum 1187; left since the pin: CL-489; arrived: none) MEASURED with tools/ratchet_pin.py at vault aa6838c~~   # struck 2026-11-13 by the F17 / CL-671 fold below
#: ~~UNFOLDED_CL_VAULT = "aa6838ca0fb50fbe88b99cbc637bb28f4c082cb5"~~   # its pin, struck 2026-11-13 by the F17 / CL-671 fold below
#: ~~UNFOLDED_CL_BASELINE = 87   # 2026-11-13 by the F17 / CL-671 fold (A6, ledger addendum 1188; left since the pin: CL-671; arrived: none) MEASURED with tools/ratchet_pin.py at vault aa6838c~~   #
#: ~~UNFOLDED_CL_VAULT = "aa6838ca0fb50fbe88b99cbc637bb28f4c082cb5"~~   # its pin, struck 2026-11-13 by the F117 / CL-414 + CL-419 and F169 / CL-686 fold below
#: ~~UNFOLDED_CL_BASELINE = 84   # 2026-11-13 by the F117 / CL-414 + CL-419 and F169 / CL-686 fold (A2, ledger addendum 1191; left since the pin: CL-414, CL-419, CL-686; arrived: none) MEASURED with tools/ratchet_pin.py at vault a1117b9~~   # struck 2026-11-13 by the F161 / CL-664 fold below
#: ~~UNFOLDED_CL_VAULT = "a1117b9a1658df81e3572b2672b89ed465664925"~~   # its pin, struck 2026-11-13 by the F161 / CL-664 fold below
#: ~~UNFOLDED_CL_BASELINE = 85   # 2026-11-13 by the F161 / CL-664 fold (A4, ledger addendum 1190; CL-664 left since the pin a1117b9; arrived: CL-707, CL-708) MEASURED with tools/ratchet_pin.py at vault 482b52a~~   # struck 2026-11-13 by the F141 / CL-575 fold below
#: ~~UNFOLDED_CL_VAULT = "482b52a1e084c7312c8cc684e21e9b5f3abcbfbc"~~   # its pin, struck 2026-11-13 by the F141 / CL-575 fold below
#: ~~UNFOLDED_CL_BASELINE = 84   # 2026-11-13 by the F141 / CL-575 fold (A6, ledger addendum 1193; left since the pin: CL-575; arrived: none) MEASURED with tools/ratchet_pin.py at vault 60ba40b~~   # struck 2026-11-13 by the F22 fold below
#: ~~UNFOLDED_CL_VAULT = "60ba40be347bcfdcd830ce085934ebd146e7651d"~~   # its pin, struck 2026-11-13 by the F22 / CL-698 + CL-699 + CL-700 fold below
#: ~~UNFOLDED_CL_BASELINE = 81   # 2026-11-13 by the F22 / CL-698 + CL-699 + CL-700 fold (A5, ledger addendum 1194; left since the pin: CL-698, CL-699, CL-700; arrived: none) MEASURED with tools/ratchet_pin.py at vault 60ba40b~~   # struck 2026-11-13 by the F122 / CL-466 fold below
#: ~~UNFOLDED_CL_VAULT = "60ba40be347bcfdcd830ce085934ebd146e7651d"~~   # its pin, struck 2026-11-13 by the F122 / CL-466 fold below
#: ~~UNFOLDED_CL_BASELINE = 80   # 2026-11-13 by the F122 / CL-466 fold (A8; left since the pin: CL-466; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7ab4563~~
#: ~~UNFOLDED_CL_VAULT = "7ab45638ade414036f39825b80a3194b99ccdccf"~~   # its pin, struck 2026-11-13 by the F162 / CL-666 fold below
#: ~~UNFOLDED_CL_BASELINE = 81   # 2026-11-13 by the F162 / CL-666 fold (A3, ledger addendum 1185; CL-666 left since the pin 7ab4563; arrived: CL-709, CL-710) MEASURED with tools/ratchet_pin.py at vault d3aac96~~   # struck 2026-11-13 by the F84 / CL-287 fold below
#: ~~UNFOLDED_CL_VAULT = "d3aac96517c207c1bd10888ede07542dc89cecbe"~~   # its pin, struck 2026-11-13 by the F84 / CL-287 fold below
#: ~~UNFOLDED_CL_BASELINE = 80   # 2026-11-13 by the F84 / CL-287 fold (A7, ledger addendum 1192; left since the pin: CL-287; arrived: none) MEASURED with tools/ratchet_pin.py at vault d3aac96~~   # struck 2026-11-13 by the F35 / CL-703, CL-707 fold below
#: ~~UNFOLDED_CL_VAULT = "d3aac96517c207c1bd10888ede07542dc89cecbe"~~   # its pin, struck 2026-11-13 by the F35 / CL-703, CL-707 fold below
#: ~~UNFOLDED_CL_BASELINE = 78   # 2026-11-13 by the F35 / CL-703, CL-707 fold (A9, ledger addenda 1189 and 1195; left since the pin: CL-703, CL-707; arrived: none) MEASURED with tools/ratchet_pin.py at vault d3aac96~~   # struck 2026-11-13 by the F150 / CL-708 fold below
#: ~~UNFOLDED_CL_VAULT = "d3aac96517c207c1bd10888ede07542dc89cecbe"~~   # its pin, struck 2026-11-13 by the F150 / CL-708 fold below
#: ~~UNFOLDED_CL_BASELINE = 78   # 2026-11-13 by the F150 / CL-708 fold (A2, ledger addendum 1196; left since the pin d3aac96: CL-708; arrived: CL-711) MEASURED with tools/ratchet_pin.py at vault 8455e49~~   # struck 2026-11-13 by the F127 / CL-494 + CL-495 fold below
#: ~~UNFOLDED_CL_VAULT = "8455e4900831584b181af8c2b05179ea794b02b6"~~   # its pin, struck 2026-11-13 by the F127 / CL-494 + CL-495 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-13 by the F127 / CL-494 + CL-495 fold (A4, ledger addendum 1198; left since the pin 8455e49: CL-494, CL-495; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3d629e3~~   # struck 2026-11-13 by the F79 / CL-277 fold below
#: ~~UNFOLDED_CL_VAULT = "3d629e312af25a681761c7f6276bf610436df1d2"~~   # its pin, struck 2026-11-13 by the F79 / CL-277 fold below
#: ~~UNFOLDED_CL_BASELINE = 75   # 2026-11-13 by the F79 / CL-277 fold (A5; left since the pin 3d629e3: CL-277; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3d629e3~~   # struck 2026-11-13 by the F87 / CL-295 + CL-714 fold below
#: ~~UNFOLDED_CL_VAULT = "3d629e312af25a681761c7f6276bf610436df1d2"~~   # its pin, struck 2026-11-13 by the F87 / CL-295 + CL-714 fold below
#: ~~UNFOLDED_CL_BASELINE = 76   # 2026-11-13 by the F87 / CL-295 + CL-714 fold (A8; left since the pin 3d629e3: CL-295; arrived: CL-712, CL-713, and CL-714 logged and folded in this act) MEASURED with tools/ratchet_pin.py at vault a5b3ec5~~   # struck 2026-11-13 by the F80 / CL-280, CL-712 fold
#: ~~UNFOLDED_CL_VAULT = "a5b3ec582d81bfb00150f589125efaf99e641341"~~   # its pin, struck 2026-11-13 by the F80 / CL-280, CL-712 fold below
#: ~~UNFOLDED_CL_BASELINE = 74   # 2026-11-13 by the F80 / CL-280, CL-712 fold (A9, ledger addendum 1201; left since the pin: CL-280, CL-712; arrived: none) MEASURED with tools/ratchet_pin.py at vault a35d754~~   # struck 2026-11-13 by the F179 / CL-709 fold below
#: ~~UNFOLDED_CL_VAULT = "a35d75486e1e4a87f73e381322d61aafe2ffb99c"~~   # its pin, struck 2026-11-13 by the F179 / CL-709 fold below
#: ~~UNFOLDED_CL_BASELINE = 73   # 2026-11-13 by the F179 / CL-709 fold (A4, ledger addendum 1204; left since the pin a35d754: CL-709; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4138db1~~   # struck 2026-11-13 by the F79 / CL-713 fold below
#: ~~UNFOLDED_CL_VAULT = "4138db19ef3f82878c459d0b08f6856a358d2e22"~~   # its pin, struck 2026-11-13 by the F79 / CL-713 fold below
#: ~~UNFOLDED_CL_BASELINE = 72   # 2026-11-13 by the F79 / CL-713 fold (A5; left since the pin 4138db1: CL-713; arrived: none) MEASURED with tools/ratchet_pin.py at vault 6e55984~~   # struck 2026-11-13 by the F76 / CL-247 fold
#: ~~UNFOLDED_CL_VAULT = "6e559846956091f41db80a2c657c3e77220523c7"~~   # its pin, struck 2026-11-13 by the F76 / CL-247 fold below
#: ~~UNFOLDED_CL_BASELINE = 71   # 2026-11-13 by the F76 / CL-247 fold (A6, ledger addendum 1205; left since the pin 6e55984: CL-247; arrived: none) MEASURED with tools/ratchet_pin.py at vault 6e55984~~   # struck 2026-11-13 by the F178 / CL-704 fold
#: ~~UNFOLDED_CL_VAULT = "6e559846956091f41db80a2c657c3e77220523c7"~~   # its pin, struck 2026-11-13 by the F178 / CL-704 fold below
#: ~~UNFOLDED_CL_BASELINE = 71   # 2026-11-13 by the F178 / CL-704 fold (A3, ledger addendum 1203; left since the pin 6e55984: CL-704; arrived: CL-715, logged by A2 through the door) MEASURED with tools/ratchet_pin.py at vault 864624d~~   # struck 2026-11-13 by the F38 / CL-135 fold below
#: ~~UNFOLDED_CL_VAULT = "864624d31afe64335878290e730c360f30103e01"~~   # its pin, struck 2026-11-13 by the F38 / CL-135 fold below
#: ~~UNFOLDED_CL_BASELINE = 71   # 2026-11-13 by the F38 / CL-135 fold (A2, ledger addendum 1214; left since the pin 864624d: CL-135; arrived: CL-716, logged by A8) MEASURED with tools/ratchet_pin.py at vault a0ad2b4~~   # struck 2026-11-13 by the F180 / CL-710 fold below
#: ~~UNFOLDED_CL_VAULT = "a0ad2b4f41fb11d0c3a10c7169f634a757ca02e6"~~   # its pin, struck 2026-11-13 by the F180 / CL-710 fold below
#: ~~UNFOLDED_CL_BASELINE = 70   # 2026-11-13 by the F180 / CL-710 fold (A4, ledger addendum 1208; left since the pin a0ad2b4: CL-710; arrived: none) MEASURED with tools/ratchet_pin.py at vault 114ced2~~   # struck 2026-11-13 by the F48 / CL-173 fold below
#: ~~UNFOLDED_CL_VAULT = "114ced292061f46354a74c79de26dde534924b2f"~~   # its pin, struck 2026-11-13 by the F48 / CL-173 fold below
#: ~~UNFOLDED_CL_BASELINE = 69   # 2026-11-13 by the F48 / CL-173 fold (A8, ledger addendum 1212; left since the pin 114ced2: CL-173; arrived: none) MEASURED with tools/ratchet_pin.py at vault 114ced2~~   # struck 2026-11-13 by the F27 / CL-705 fold below
#: ~~UNFOLDED_CL_VAULT = "114ced292061f46354a74c79de26dde534924b2f"~~   # its pin, struck 2026-11-13 by the F27 / CL-705 fold below
#: ~~UNFOLDED_CL_BASELINE = 68   # 2026-11-13 by the F27 / CL-705 fold (A9, ledger addendum 1211; left since the pin 114ced2: CL-705; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7d2aeaa~~   # struck 2026-11-13 by the F167 / CL-682 fold below
#: ~~UNFOLDED_CL_VAULT = "7d2aeaa5ecbd466665c0decbfe6f2e4b17a533a6"~~   # its pin, struck 2026-11-13 by the F167 / CL-682 fold below
#: ~~UNFOLDED_CL_BASELINE = 68   # 2026-11-13 by the F167 / CL-682 fold (A5, ledger addendum 1213; left since the pin 7d2aeaa: CL-682; arrived: CL-717) MEASURED with tools/ratchet_pin.py at vault 4f1fa80~~   # struck 2026-11-13 by the F166 / CL-387, CL-389 fold below
#: ~~UNFOLDED_CL_VAULT = "4f1fa801c03dd3102e954a840ba7d59c332ba8a7"~~   # its pin, struck 2026-11-13 by the F166 / CL-387, CL-389 fold below
#: ~~UNFOLDED_CL_BASELINE = 66   # 2026-11-13 by the F166 / CL-387, CL-389 fold (A7, ledger addendum 1215; left since the pin 4f1fa80: CL-387, CL-389; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4f1fa80~~   # struck 2026-11-13 by the F137 / CL-537 fold below
#: ~~UNFOLDED_CL_VAULT = "4f1fa801c03dd3102e954a840ba7d59c332ba8a7"~~   # its pin, struck 2026-11-13 by the F137 / CL-537 fold below
#: ~~UNFOLDED_CL_BASELINE = 65   # 2026-11-13 by the F137 / CL-537 fold (A3, ledger addendum 1216; left since the pin 4f1fa80: CL-537; arrived: none) MEASURED with tools/ratchet_pin.py at vault 8f8c706~~   # struck 2026-11-13 by the F170 / CL-687 fold below
#: ~~UNFOLDED_CL_VAULT = "8f8c706091b0fb191a33b9c373633bee2fe656c1"~~   # its pin, struck 2026-11-13 by the F170 / CL-687 fold below
#: ~~UNFOLDED_CL_BASELINE = 64   # 2026-11-13 by the F170 / CL-687 fold (A8, ledger addendum 1221; left since the pin 8f8c706: CL-687; arrived: none) MEASURED with tools/ratchet_pin.py at vault 899a744~~   # struck 2026-11-13 by the F85 / CL-711 fold below
#: ~~UNFOLDED_CL_VAULT = "899a74462226b6922457f09562848139785ec539"~~   # its pin, struck 2026-11-13 by the F85 / CL-711 fold below
#: ~~UNFOLDED_CL_BASELINE = 64   # 2026-11-13 by the F85 / CL-711 fold (A7, ledger addendum 1219; left since the pin 899a744: CL-711; arrived: CL-718) MEASURED with tools/ratchet_pin.py at vault de1a929~~   # struck 2026-11-13 by the F182 / CL-717 fold below
#: ~~UNFOLDED_CL_VAULT = "de1a929a814ce7c319abc83a8bff742fd4f28b26"~~   # its pin, struck 2026-11-13 by the F182 / CL-717 fold below
#: ~~UNFOLDED_CL_BASELINE = 63   # 2026-11-13 by the F182 / CL-717 fold (A5, ledger addendum 1218; CL-717 folded at the pin de1a929, whose cell was already FIXED at 4f44ab6; arrived: none) MEASURED with tools/ratchet_pin.py at vault de1a929~~   # struck 2026-11-13 by the F91 / CL-701 fold below
#: ~~UNFOLDED_CL_VAULT = "de1a929a814ce7c319abc83a8bff742fd4f28b26"~~   # its pin, struck 2026-11-13 by the F91 / CL-701 fold below
#: ~~UNFOLDED_CL_BASELINE = 62   # 2026-11-13 by the F91 / CL-701 fold (A2, ledger addendum 1220; left since the pin de1a929: CL-701; arrived: none) MEASURED with tools/ratchet_pin.py at vault de88563~~   # struck 2026-11-13 by the F175 / CL-696 fold below
#: ~~UNFOLDED_CL_VAULT = "de885632c28e6a3828e32b788a381b653e6c7145"~~   # its pin, struck 2026-11-13 by the F175 / CL-696 fold below
#: ~~UNFOLDED_CL_BASELINE = 61   # 2026-11-13 by the F175 / CL-696 fold (A4, ledger addendum 1217; left since the pin de88563: CL-696; arrived: none) MEASURED with tools/ratchet_pin.py at vault de88563~~   # struck 2026-11-16 by the F104 / CL-727 fold below
#: ~~UNFOLDED_CL_VAULT = "de885632c28e6a3828e32b788a381b653e6c7145"~~   # its pin, struck 2026-11-16 by the F104 / CL-727 fold below
#: ~~UNFOLDED_CL_BASELINE = 70   # 2026-11-16 by the F104 / CL-727 fold (A4, ledger addendum 1225; left since the pin de88563: CL-727, logged and folded inside the window; arrived: CL-719 to CL-726 and CL-728) MEASURED with tools/ratchet_pin.py at vault e2da9a7~~   # struck 2026-11-16 by the F01 / CL-719 and CL-715 fold below
#: ~~UNFOLDED_CL_VAULT = "e2da9a7d248b34d90dd48553ad808eecf322b728"~~   # its pin, struck 2026-11-16 by the F01 / CL-719 and CL-715 fold below
#: ~~UNFOLDED_CL_BASELINE = 70   # 2026-11-16 by the F01 / CL-719 and CL-715 fold (A2, ledger addendum 1223; left since the pin e2da9a7: CL-715, CL-719; arrived: CL-729, CL-730) MEASURED with tools/ratchet_pin.py at vault 79f7fb8~~
#: ~~UNFOLDED_CL_VAULT = "79f7fb8d6cf03b3b51ea00b25e1703e0e722a02b"~~   # its pin, struck 2026-11-16 by the F181 / CL-716 fold below
#: ~~UNFOLDED_CL_BASELINE = 70   # 2026-11-16 by the F181 / CL-716 fold (A3, ledger addendum 1232; left since the pin 79f7fb8: CL-716; arrived: CL-731) MEASURED with tools/ratchet_pin.py at vault 2b28a5f~~   # struck 2026-11-16 by the F11 / CL-725 fold below
#: ~~UNFOLDED_CL_VAULT = "2b28a5f807b494303fb3bfa783aa8a2d1363fdca"~~   # its pin, struck 2026-11-16 by the F11 / CL-725 fold below
#: ~~UNFOLDED_CL_BASELINE = 69   # 2026-11-16 by the F11 / CL-725 fold (A5, ledger addendum 1234; left since the pin 2b28a5f: CL-725; arrived: none) MEASURED with tools/ratchet_pin.py at vault 96d28b0~~   # struck 2026-11-16 by the F01 / CL-721 fold below
#: ~~UNFOLDED_CL_VAULT = "96d28b0b840f671b7f8dc3feecbd8c4ad44969ba"~~   # its pin, struck 2026-11-16 by the F01 / CL-721 fold below
#: ~~UNFOLDED_CL_BASELINE = 68   # 2026-11-16 by the F01 / CL-721 fold (A2, ledger addendum 1231; left since the pin 96d28b0: CL-721; arrived: none) MEASURED with tools/ratchet_pin.py at vault ae98734~~   # struck 2026-11-16 by the F173 / CL-693 fold below
#: ~~UNFOLDED_CL_VAULT = "ae9873471c4624542178c0a7411fa01b13152879"~~   # its pin, struck 2026-11-16 by the F173 / CL-693 fold below
#: ~~UNFOLDED_CL_BASELINE = 67   # 2026-11-16 by the F173 / CL-693 fold (A4, ledger addendum 1239; left since the pin ae98734: CL-693; arrived: none) MEASURED with tools/ratchet_pin.py at vault 8613642~~   # struck 2026-11-16 by the F38 / CL-724 fold below
#: ~~UNFOLDED_CL_VAULT = "86136423fc43f5438faab4c9269f85ca112ac47e"~~   # its pin, struck 2026-11-16 by the F38 / CL-724 fold below
#: ~~UNFOLDED_CL_BASELINE = 66   # 2026-11-16 by the F38 / CL-724 fold (A2, ledger addendum 1237; left since the pin 8613642: CL-724; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9e5fe29~~   # struck 2026-11-16 by the F34 / CL-723 fold below
#: ~~UNFOLDED_CL_VAULT = "9e5fe29bc69afe30a59d87c82f087abc8a46cf90"~~   # its pin, struck 2026-11-16 by the F34 / CL-723 fold below
#: ~~UNFOLDED_CL_BASELINE = 65   # 2026-11-16 by the F34 / CL-723 fold (A5, ledger addendum 1238; left since the pin 9e5fe29: CL-723; arrived: none) MEASURED with tools/ratchet_pin.py at vault 102f84f~~   # struck 2026-11-16 by the F191 / CL-730 fold below
#: ~~UNFOLDED_CL_VAULT = "102f84f7a9817e822c2c209bdc6e71910430d1b3"~~   # its pin, struck 2026-11-16 by the F191 / CL-730 fold below
#: ~~UNFOLDED_CL_BASELINE = 64   # 2026-11-16 by the F191 / CL-730 fold (A3, ledger addendum 1240; left since the pin 102f84f: CL-730; arrived: none) MEASURED with tools/ratchet_pin.py at vault 102f84f~~   # struck 2026-11-16 by the F172 / CL-692 fold below
#: ~~UNFOLDED_CL_VAULT = "102f84f7a9817e822c2c209bdc6e71910430d1b3"~~   # its pin, struck 2026-11-16 by the F172 / CL-692 fold below
#: ~~UNFOLDED_CL_BASELINE = 63   # 2026-11-16 by the F172 / CL-692 fold (A10, ledger addendum 1241; left since the pin 102f84f: CL-692; arrived: none) MEASURED with tools/ratchet_pin.py at vault 102f84f~~   # struck 2026-11-16 by the F120 / CL-726 fold below
#: ~~UNFOLDED_CL_VAULT = "102f84f7a9817e822c2c209bdc6e71910430d1b3"~~   # its pin, struck 2026-11-16 by the F120 / CL-726 fold below
#: ~~UNFOLDED_CL_BASELINE = 62   # 2026-11-16 by the F120 / CL-726 fold (A6, ledger addendum 1242; left since the pin a328caf: CL-726; arrived: none) MEASURED with tools/ratchet_pin.py at vault a328caf~~   # struck 2026-11-16 by the F76 / CL-246 fold below
#: ~~UNFOLDED_CL_VAULT = "a328cafe3f3b1981b7a42f5e40d909d5f30044dc"~~   # its pin, struck 2026-11-16 by the F76 / CL-246 fold below
#: ~~UNFOLDED_CL_BASELINE = 62   # 2026-11-16 by the F76 / CL-246 fold (A4, ledger addendum 1244; left since the pin a328caf: CL-246; arrived: CL-732) MEASURED with tools/ratchet_pin.py at vault 8a35287~~   # struck 2026-11-16 by the F98 / CL-732 fold below
#: ~~UNFOLDED_CL_VAULT = "8a35287e5aa3456e3660015f6a53f1bca45761c5"~~   # its pin, struck 2026-11-16 by the F98 / CL-732 fold below
#: ~~UNFOLDED_CL_BASELINE = 61   # 2026-11-16 by the F98 / CL-732 fold (A2, ledger addendum 1246; left since the pin 8a35287: CL-732; arrived: none) MEASURED with tools/ratchet_pin.py at vault d3a3a2e~~   # struck 2026-11-16 by the F49 / CL-582 fold below
#: ~~UNFOLDED_CL_VAULT = "d3a3a2eb6508a5c3bb1a7ffcb54a30fdc2e1093a"~~   # its pin, struck 2026-11-16 by the F49 / CL-582 fold below
#: ~~UNFOLDED_CL_BASELINE = 61   # 2026-11-16 by the F49 / CL-582 fold (A6, ledger addendum 1245; left since the pin d3a3a2e: CL-582; arrived: CL-733) MEASURED with tools/ratchet_pin.py at vault 79ce2eb~~   # struck 2026-11-16 by the F45 / CL-397, CL-581 fold below
#: ~~UNFOLDED_CL_VAULT = "79ce2ebdd1b230f53ec9529f99d1ffa150404986"~~   # its pin, struck 2026-11-16 by the F45 / CL-397, CL-581 fold below
#: ~~UNFOLDED_CL_BASELINE = 59   # 2026-11-16 by the F45 / CL-397, CL-581 fold (A10, ledger addendum 1247; left since the pin 79ce2eb: CL-397, CL-581; arrived: none) MEASURED with tools/ratchet_pin.py at vault 79ce2eb~~   # struck 2026-11-16 by the F128 / CL-694 fold below
#: ~~UNFOLDED_CL_VAULT = "79ce2ebdd1b230f53ec9529f99d1ffa150404986"~~   # its pin, struck 2026-11-16 by the F128 / CL-694 fold below
#: ~~UNFOLDED_CL_BASELINE = 62   # 2026-11-16 by the F128 / CL-694 fold (A4, ledger addendum 1252; left since the pin 79ce2eb: CL-694; arrived: CL-734, CL-735, CL-736, CL-737) MEASURED with tools/ratchet_pin.py at vault 8fdb55a~~   # struck 2026-11-16 by the F118 fold below
#: ~~UNFOLDED_CL_VAULT = "8fdb55a2f3ee5ae2f4032fe24c57e888f2daa89a"~~   # its pin, struck 2026-11-16 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 48   # 2026-11-16 by the F118 fold (A7, ledger addenda 1250 and 1255; left since the pin 8fdb55a: CL-547, CL-551, CL-562, CL-565, CL-579, CL-585, CL-586, CL-589, CL-590, CL-596, CL-597, CL-613, CL-626, CL-735; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4be0d19~~   # struck 2026-11-16 by the F112 / CL-734 fold below
#: ~~UNFOLDED_CL_VAULT = "4be0d190dd1143078446860164df6d9021d1a734"~~   # its pin, struck 2026-11-16 by the F112 / CL-734 fold below
#: ~~UNFOLDED_CL_BASELINE = 47   # 2026-11-16 by the F112 / CL-734 fold (A2, ledger addendum 1256; left since the pin 4be0d19: CL-734; arrived: none) MEASURED with tools/ratchet_pin.py at vault b9dfa62~~   # struck 2026-11-16 by the F112 / CL-385 fold below
#: ~~UNFOLDED_CL_VAULT = "b9dfa62ce57249f8bad02e8d33627d42a1b971e2"~~   # its pin, struck 2026-11-16 by the F112 / CL-385 fold below
#: ~~UNFOLDED_CL_BASELINE = 47   # 2026-11-16 by the F112 / CL-385 fold (A2, ledger addenda 1257 and 1258; left since the pin b9dfa62: CL-385; arrived: CL-738) MEASURED with tools/ratchet_pin.py at vault d8e9a0d~~   # struck 2026-11-16 by the F190 / CL-728 fold below
#: ~~UNFOLDED_CL_VAULT = "d8e9a0ddd0d51a1ae1fd1429a428097e40577478"~~   # its pin, struck 2026-11-16 by the F190 / CL-728 fold below
#: ~~UNFOLDED_CL_BASELINE = 46   # 2026-11-16 by the F190 / CL-728 fold (A10, ledger addendum 1259; left since the pin d8e9a0d: CL-728; arrived: none) MEASURED with tools/ratchet_pin.py at vault 1feb772~~   # struck 2026-11-16 by the F184 / CL-722 fold below
#: ~~UNFOLDED_CL_VAULT = "1feb772398dff46e3da4c220a9dd87a64d5c222c"~~   # its pin, struck 2026-11-16 by the F184 / CL-722 fold below
#: ~~UNFOLDED_CL_BASELINE = 45   # 2026-11-16 by the F184 / CL-722 fold (A6, ledger addendum 1260; left since the pin 1feb772: CL-722; arrived: none) MEASURED with tools/ratchet_pin.py at vault abf23d4~~   # struck 2026-11-16 by the F15 / CL-744 fold below
#: ~~UNFOLDED_CL_VAULT = "abf23d47e2802ca8671a42b06109c30a2946eede"~~   # its pin, struck 2026-11-16 by the F15 / CL-744 fold below
#: ~~UNFOLDED_CL_BASELINE = 56   # 2026-11-16 by the F15 / CL-744 fold (A10, ledger addendum 1264; left since the pin abf23d4: none net, CL-744 logged and folded inside the window; arrived: CL-739, CL-740, CL-741, CL-742, CL-743, CL-745 to CL-750, other sessions' rows) MEASURED with tools/ratchet_pin.py at vault 34c00ff~~   # struck 2026-11-16 by the F32 / CL-733, CL-739 fold below
#: ~~UNFOLDED_CL_VAULT = "34c00fffe5a7ccf07f90c83e9489c7a0103166a9"~~   # its pin, struck 2026-11-16 by the F32 / CL-733, CL-739 fold below
#: ~~UNFOLDED_CL_BASELINE = 56   # 2026-11-16 by the F32 / CL-733, CL-739 fold (A4, ledger addendum 1265; left since the pin 34c00ff: CL-733, CL-739; arrived: CL-751, CL-752) MEASURED with tools/ratchet_pin.py at vault ef1744f~~   # struck 2026-11-17 by the F118 fold below
#: ~~UNFOLDED_CL_VAULT = "ef1744fe8102802ae5b1414e39fc0b4776929b7b"~~   # its pin, struck 2026-11-17 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 55   # 2026-11-17 by the F118 fold (A7, ledger addendum 1266; left since the pin ef1744f: CL-469, CL-612; arrived: CL-754; CL-753 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault 751a46f~~   # struck 2026-11-17 by the F168 fold below
#: ~~UNFOLDED_CL_VAULT = "751a46f01d5799bef1a73cf2fd65eb84fe5b9676"~~   # its pin, struck 2026-11-17 by the F168 fold below
#: ~~UNFOLDED_CL_BASELINE = 52   # 2026-11-17 by the F168 fold (A5, ledger addendum 1268; left since the pin 751a46f: CL-683, CL-684, CL-685; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7c56b85~~   # struck 2026-11-17 by the F53 fold below
#: ~~UNFOLDED_CL_VAULT = "7c56b855f2fa4fb2e923914694689c7771a961aa"~~   # its pin, struck 2026-11-17 by the F53 fold below
#: ~~UNFOLDED_CL_BASELINE = 51   # 2026-11-17 by the F53 fold (A10, ledger addendum 1269; left since the pin 7c56b85: CL-740, CL-745, CL-747; arrived: CL-755, CL-756) MEASURED with tools/ratchet_pin.py at vault 9b90107~~
#: ~~UNFOLDED_CL_VAULT = "9b90107559f8c1dee9cc96af4193e90d9b379d13"~~   # its pin, struck 2026-11-17 by the F06 fold below
#: ~~UNFOLDED_CL_BASELINE = 50   # 2026-11-17 by the F06 fold (A8, ledger addendum 1273; left since the pin 9b90107: CL-738; arrived: none) MEASURED with tools/ratchet_pin.py at vault bd4bcd5~~   # struck 2026-11-17 by the F91 / CL-750 fold below
#: ~~UNFOLDED_CL_VAULT = "bd4bcd58fcea6eef41e7fc6fe7921208cdc66ed8"~~   # its pin, struck 2026-11-17 by the F91 / CL-750 fold below
#: ~~UNFOLDED_CL_BASELINE = 49   # 2026-11-17 by the F91 / CL-750 fold (A2, ledger addendum 1272; left since the pin bd4bcd5: CL-750; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7220412~~   # struck 2026-11-17 by the F104 / CL-749 fold below
#: ~~UNFOLDED_CL_VAULT = "7220412d672f731f8414b70e16c6d001e904021e"~~   # its pin, struck 2026-11-17 by the F104 / CL-749 fold below
#: ~~UNFOLDED_CL_BASELINE = 49   # 2026-11-17 by the F104 / CL-749 fold (A4, ledger addendum 1274; left since the pin 7220412: CL-749; arrived: CL-757) MEASURED with tools/ratchet_pin.py at vault d6b5aa6~~   # struck 2026-11-17 by the F53 / CL-746 fold below
#: ~~UNFOLDED_CL_VAULT = "d6b5aa67f607e3f03ca84ade12eca88fe71ebd75"~~   # its pin, struck 2026-11-17 by the F53 / CL-746 fold below
#: ~~UNFOLDED_CL_BASELINE = 48   # 2026-11-17 by the F53 / CL-746 fold (A10, ledger addendum 1276; left since the pin d6b5aa6: CL-746; arrived: none) MEASURED with tools/ratchet_pin.py at vault 8edcefa~~   # struck 2026-11-17 by the F21 / CL-755 fold below
#: ~~UNFOLDED_CL_VAULT = "8edcefa67ef24f78945f2b4a051bda233a56b48e"~~   # its pin, struck 2026-11-17 by the F21 / CL-755 fold below
#: ~~UNFOLDED_CL_BASELINE = 48   # 2026-11-17 by the F21 / CL-755 fold (A5, ledger addendum 1278; left since the pin 8edcefa: CL-755; arrived: CL-758) MEASURED with tools/ratchet_pin.py at vault 791a2e0~~   # struck 2026-11-17 by the F21 / CL-764 fold below
#: ~~UNFOLDED_CL_VAULT = "791a2e03104f99e4ac3325c633bcd612fedfb218"~~   # its pin, struck 2026-11-17 by the F21 / CL-764 fold below
#: ~~UNFOLDED_CL_BASELINE = 53   # 2026-11-17 by the F21 / CL-764 fold (A5, ledger addendum 1279; left since the pin 791a2e0: none; arrived: CL-759, CL-760, CL-761, CL-762, CL-763; CL-764 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault 3bdd859~~   # struck 2026-11-17 by the F182 / CL-742 fold below
#: ~~UNFOLDED_CL_VAULT = "3bdd859445736734ccadee9201fce0fb454ee7f6"~~   # its pin, struck 2026-11-17 by the F182 / CL-742 fold below
#: ~~UNFOLDED_CL_BASELINE = 54~~   # 2026-11-17 by the F182 / CL-742 fold (A5, ledger addendum 1280; left since the pin 3bdd859: CL-742; arrived: CL-765, CL-766) MEASURED with tools/ratchet_pin.py at vault 34c67eb
#: ~~UNFOLDED_CL_VAULT = "34c67eb0d7037c0d45d687b75e7aa4c6c4003b30"~~   # its pin, struck 2026-11-17 by the F140 fold below
#: ~~UNFOLDED_CL_BASELINE = 52~~   # struck 2026-11-17 by the F91 / CL-770 fold below; was: 2026-11-17 by the F140 fold (A9, ledger addendum 1281; left since the pin 34c67eb: CL-754, CL-756; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9686b36
#: ~~UNFOLDED_CL_VAULT = "9686b36ab04e69a8985854ef0699f6853439f34c"~~   # its pin, struck 2026-11-17 by the F91 / CL-770 fold below
#: ~~UNFOLDED_CL_BASELINE = 55   # 2026-11-17 by the F91 / CL-770 fold (A2, ledger addendum 1288; left since the pin 9686b36: none; arrived: CL-767, CL-768, CL-769) MEASURED with tools/ratchet_pin.py at vault 8c3b193~~
#: ~~UNFOLDED_CL_VAULT = "8c3b193a0fe5539e1fdb9377303a2990feaf20d5"~~   # its pin, struck 2026-11-17 by the F06 / CL-758 fold below
#: ~~UNFOLDED_CL_BASELINE = 54   # 2026-11-17 by the F06 / CL-758 fold (A8, ledger addendum 1285; left since the pin 8c3b193: CL-758; arrived: none) MEASURED with tools/ratchet_pin.py at vault 8c3b193~~   # struck 2026-11-17 by the F202 / CL-771 fold below
#: ~~UNFOLDED_CL_VAULT = "8c3b193a0fe5539e1fdb9377303a2990feaf20d5"~~   # its pin, struck 2026-11-17 by the F202 / CL-771 fold below
#: ~~UNFOLDED_CL_BASELINE = 99   # 2026-11-17 by the F202 / CL-771 fold (A1, ledger addendum 1290; left since the pin 8c3b193: none, CL-771 arrived and folded; arrived: CL-772..CL-816, the 45 rows F202 gave the unowned items) MEASURED with tools/ratchet_pin.py at vault 56492ba~~   # struck 2026-11-17 by the F21 / CL-820 fold below
#: ~~UNFOLDED_CL_VAULT = "56492ba47b1aaaf81f97a790f729671f88ebbab4"~~   # its pin, struck 2026-11-17 by the F21 / CL-820 fold below
#: ~~UNFOLDED_CL_BASELINE = 104   # 2026-11-17 by the F21 / CL-820 fold (A5, ledger addendum 1292; left since the pin 56492ba: none, CL-820 arrived and folded inside the window; arrived: CL-817, CL-818, CL-819, CL-821, CL-823) MEASURED with tools/ratchet_pin.py at vault e66994f~~   # struck 2026-11-17 by the F32 / CL-821 fold below
#: ~~UNFOLDED_CL_VAULT = "e66994ff53a54d44d9351718d782a7d9338b9bab"~~   # its pin, struck 2026-11-17 by the F32 / CL-821 fold below
#: ~~UNFOLDED_CL_BASELINE = 105   # 2026-11-17 by the F32 / CL-821 fold (A4, ledger addendum 1294; left since the pin e66994f: CL-821; arrived: CL-822, CL-824) MEASURED with tools/ratchet_pin.py at vault 21f8e8a~~
#: ~~UNFOLDED_CL_VAULT = "21f8e8a6c3ef0d0b06cd122b0945e7f5bb49bb4a"~~   # its pin, struck 2026-11-17 by the F12 fold below
#: ~~UNFOLDED_CL_BASELINE = 105~~   # struck 2026-11-17 by the F183 / CL-718 fold below; was: 2026-11-17 by the F12 fold of CL-361, CL-362, CL-559, CL-783 (A8, ledger addendum 1291; left since the pin 21f8e8a: CL-361, CL-362, CL-559, CL-783; arrived: CL-825, CL-826, CL-827, CL-828) MEASURED with tools/ratchet_pin.py at vault 7b30e74
#: ~~UNFOLDED_CL_VAULT = "7b30e744771bdfb8415a81fd8593ddc209d64667"~~   # its pin, struck 2026-11-17 by the F183 / CL-718 fold below
#: ~~UNFOLDED_CL_BASELINE = 104~~   # struck 2026-11-17 by the F176 / F96 fold of CL-829 and CL-776 below; was: 2026-11-17 by the F183 / CL-718 fold (A2, ledger addendum 1295; left since the pin 7b30e74: CL-718; arrived: none) MEASURED with tools/ratchet_pin.py at vault 18f677f
#: ~~UNFOLDED_CL_VAULT = "18f677f8e33d4656093529c102ba2566e3c1ee40"~~   # its pin, struck 2026-11-17 by the F176 / F96 fold below
#: ~~UNFOLDED_CL_BASELINE = 105~~   # struck 2026-11-17 by the F74 / CL-512, CL-757 fold below; was: 2026-11-17 by the F176 / F96 fold of CL-829 and CL-776 (A3, ledger addendum 1296; left since the pin 18f677f: CL-776; arrived: CL-830, CL-831; CL-829 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault 30a1921
#: ~~UNFOLDED_CL_VAULT = "30a19210aa3f98275c1c3b8081bf522092631edd"~~   # its pin, struck 2026-11-17 by the F74 fold below
#: ~~UNFOLDED_CL_BASELINE = 104~~   # struck 2026-11-17 by the F74 / CL-752, CL-833 fold below; was: 2026-11-17 by the F74 / CL-512, CL-757 fold (A6, ledger addendum 1277; left since the pin 30a1921: CL-512, CL-757; arrived: CL-832) MEASURED with tools/ratchet_pin.py at vault 6852f05
#: ~~UNFOLDED_CL_VAULT = "6852f05c189d2783473bab22a389f79c2bda467c"~~   # its pin, struck 2026-11-17 by the F74 / CL-752, CL-833 fold below
#: ~~UNFOLDED_CL_BASELINE = 104~~   # struck 2026-11-18 by the F74 / CL-322, CL-835 fold below; was: 2026-11-17 by the F74 / CL-752, CL-833 fold (A6; left since the pin 6852f05: CL-752; arrived: CL-834; CL-833 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault 3545b2e
#: ~~UNFOLDED_CL_VAULT = "3545b2efbba77de3b5e889e96a8657087aac82a3"~~   # its pin, struck 2026-11-18 by the F74 / CL-322, CL-835 fold below
#: ~~UNFOLDED_CL_BASELINE = 103~~   # struck 2026-11-18 by the F128 / CL-823 fold below; was: 2026-11-18 by the F74 / CL-322, CL-835 fold (A6; left since the pin 3545b2e: CL-322; arrived: none; CL-835 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault fd2fb54
#: ~~UNFOLDED_CL_VAULT = "fd2fb543261e2db333de4ae7e0e785632dca51c7"~~   # its pin, struck 2026-11-18 by the F128 / CL-823 fold below
#: ~~UNFOLDED_CL_BASELINE = 104~~   # struck 2026-11-18 by the F10 / CL-802, CL-839 fold below; was: 2026-11-18 by the F128 / CL-823 fold (A4; left since the pin fd2fb54: CL-823; arrived: CL-836, CL-837) MEASURED with tools/ratchet_pin.py at vault ea1a796
#: ~~UNFOLDED_CL_VAULT = "ea1a79644f01f0528a029293ec7a2a7006644de1"~~   # its pin, struck 2026-11-18 by the F10 / CL-802, CL-839 fold below
#: ~~UNFOLDED_CL_BASELINE = 113   # 2026-11-18 by the F10 / CL-802, CL-839 fold (A8; left since the pin ea1a796: CL-802; arrived: CL-838, CL-840, CL-841, CL-842, CL-843, CL-844, CL-845, CL-846, CL-847, CL-848; CL-839 arrived and folded inside the window) MEASURED with tools/ratchet_pin.py at vault e283185~~   # struck 2026-11-18 by the F118 fold below
#: ~~UNFOLDED_CL_VAULT = "e283185cf38bed8faf919f4ef3a5aadaaf062c74"~~   # its pin, struck 2026-11-18 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 111~~   # struck 2026-11-18 by the F91 / CL-772, CL-773 fold below; was: 2026-11-18 by the F118 / CL-550, CL-627, CL-587 fold (A7; left since the pin e283185: CL-550, CL-587, CL-627; arrived: CL-849) MEASURED with tools/ratchet_pin.py at vault 948ca37
#: ~~UNFOLDED_CL_VAULT = "948ca37da1dd639d1a047945052d66d9dfdca278"~~   # its pin, struck 2026-11-18 by the F91 / CL-772, CL-773 fold below
#: ~~UNFOLDED_CL_BASELINE = 109~~   # struck 2026-11-18 by the F10 / CL-845 fold below; was:   # 2026-11-18 by the F91 / CL-772, CL-773 fold (A2, ledger addendum 1306; left since the pin 948ca37: CL-772, CL-773; arrived: none) MEASURED with tools/ratchet_pin.py at vault eabcf28
#: ~~UNFOLDED_CL_VAULT = "eabcf284b7f9fe261ef4ff99e48d4b80a2f88160"~~   # its pin, struck 2026-11-18 by the F10 / CL-845 fold below
#: ~~UNFOLDED_CL_BASELINE = 108~~   # struck 2026-11-18 by the F214 / CL-831 fold below; was:   # 2026-11-18 by the F10 / CL-845 fold (A8, ledger addendum 1308; left since the pin eabcf28: CL-845; arrived: none) MEASURED with tools/ratchet_pin.py at vault f2873c0
#: ~~UNFOLDED_CL_VAULT = "f2873c07e4f3ce0c61a5310ea393e10f434849c3"~~   # its pin, struck 2026-11-18 by the F214 / CL-831 fold below
#: ~~UNFOLDED_CL_BASELINE = 107~~   # struck 2026-11-18 by the F91 / CL-818, CL-826 fold below; was: 2026-11-18 by the F214 / CL-831 fold (A5, ledger addendum 1307; left since the pin f2873c0: CL-831; arrived: none) MEASURED with tools/ratchet_pin.py at vault f2873c0
#: ~~UNFOLDED_CL_VAULT = "f2873c07e4f3ce0c61a5310ea393e10f434849c3"~~   # its pin, struck 2026-11-18 by the F91 / CL-818, CL-826 fold below
#: ~~UNFOLDED_CL_BASELINE = 105~~   # struck 2026-11-18 by the F142 / CL-840 fold below; was: 2026-11-18 by the F91 / CL-818, CL-826 fold (A2, ledger addenda 1309 and 1312; left since the pin f2873c0: CL-818, CL-826; arrived: none) MEASURED with tools/ratchet_pin.py at vault 603078f
#: ~~UNFOLDED_CL_VAULT = "603078fd3043ff7e46ea37f412cf86544f317a64"~~   # its pin, struck 2026-11-18 by the F142 / CL-840 fold below
#: ~~UNFOLDED_CL_BASELINE = 104~~   # struck 2026-11-18 by the F74 / CL-832 fold below; was: 2026-11-18 by the F142 / CL-840 fold (A3; left since the pin 603078f: CL-840; arrived: none) MEASURED with tools/ratchet_pin.py at vault a796aff
#: ~~UNFOLDED_CL_VAULT = "a796aff78ed6ce2fd0f80a59cf3752d519fe332c"~~   # its pin, struck 2026-11-18 by the F74 / CL-832 fold below
#: ~~UNFOLDED_CL_BASELINE = 103~~   # struck 2026-11-18 by the F91 / CL-843 fold below; was: 2026-11-18 by the F74 / CL-832 fold (A6, ledger addenda 1311 and 1313; left since the pin a796aff: CL-832; arrived: none) MEASURED with tools/ratchet_pin.py at vault a8ee109
#: ~~UNFOLDED_CL_VAULT = "a8ee1096a0e7d3827e0016e29b7593bfdd73214e"~~   # its pin, struck 2026-11-18 by the F91 / CL-843 fold below
#: ~~UNFOLDED_CL_BASELINE = 103~~   # struck 2026-11-18 by the F22 / CL-830, CL-848, CL-849 fold below; was: 2026-11-18 by the F91 / CL-843 fold (A2, closed by ruling R-CL843-1 (A), ledger note 57e33e0c; left since the pin a8ee109: CL-843; arrived: CL-850) MEASURED with tools/ratchet_pin.py at vault 37d8736
#: ~~UNFOLDED_CL_VAULT = "37d8736a1dbece6f58b466fabb99f1410fa50b13"~~   # its pin, struck 2026-11-18 by the F22 / CL-830, CL-848, CL-849 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-18 by the F74 / CL-341, 364, 508, 509, 510, 513 fold below; was: 2026-11-18 by the F22 / CL-830, CL-848, CL-849 fold (A5, ledger addendum 1314; left since the pin 37d8736: CL-830, CL-848, CL-849; arrived: CL-851, CL-852) MEASURED with tools/ratchet_pin.py at vault d09fa9c
#: ~~UNFOLDED_CL_VAULT = "d09fa9cdaa99e51af73c3dcd873126cb5d4d1d91"~~   # its pin, struck 2026-11-18 by the F74 fold below
#: ~~UNFOLDED_CL_BASELINE = 97   # 2026-11-18 by the F74 / CL-341, CL-364, CL-508, CL-509, CL-510, CL-513 fold (A6; left since the pin d09fa9c: those six; arrived: CL-853) MEASURED with tools/ratchet_pin.py at vault 01d1d91~~   # struck 2026-11-18 by the F164 / CL-819 fold below
#: ~~UNFOLDED_CL_VAULT = "01d1d91eab0ae32a391fec0e9747729deed0387a"~~   # its pin, struck 2026-11-18 by the F164 / CL-819 fold below
#: ~~UNFOLDED_CL_BASELINE = 98~~   # struck 2026-11-18 by the F21 / CL-852, CL-853 fold below; was: 2026-11-18 by the F164 / CL-819 fold (A7; left since the pin 01d1d91: CL-819; arrived: CL-854, CL-855) MEASURED with tools/ratchet_pin.py at vault adee307
#: ~~UNFOLDED_CL_VAULT = "adee30729f9e6bf7f5b11364ba4d4b435fd5fa29"~~   # its pin, struck 2026-11-18 by the F21 / CL-852, CL-853 fold below
#: ~~UNFOLDED_CL_BASELINE = 96~~   # struck 2026-11-18 by the F01 / CL-775 fold below; was: 2026-11-18 by the F21 / CL-852, CL-853 fold (A5, ledger addendum 1317) MEASURED with tools/ratchet_pin.py at vault 5150786
#: ~~UNFOLDED_CL_VAULT = "515078617cd13d76ebf46b9e64467c1b734cf911"~~   # its pin, struck 2026-11-18 by the F01 / CL-775 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # struck 2026-11-18 by the F118 / CL-841, CL-842 fold below; was: 2026-11-18 by the F01 / CL-775 fold (A2, ledger addendum 1318) MEASURED with tools/ratchet_pin.py at vault f3d4271
#: ~~UNFOLDED_CL_VAULT = "f3d427118256c18e7c53d43064811d67a560fb78"~~   # its pin, struck 2026-11-18 by the F118 / CL-841, CL-842 fold below
#: ~~UNFOLDED_CL_BASELINE = 93~~   # struck 2026-11-18 by the F160 / CL-751, CL-822 fold below; was: 2026-11-18 by the F118 / CL-841, CL-842 fold (A7, ledger addendum 1319; left since the pin f3d4271: CL-841, CL-842; arrived: none) MEASURED with tools/ratchet_pin.py at vault 08b034b
#: ~~UNFOLDED_CL_VAULT = "08b034b7642ddc5247041331e3ce7a8c86bdfd86"~~   # its pin, struck 2026-11-18 by the F160 / CL-751, CL-822 fold below
#: ~~UNFOLDED_CL_BASELINE = 93~~   # struck 2026-11-18 by the F16 / CL-808 fold below; was: 2026-11-18 by the F160 / CL-751, CL-822 fold (A5, ledger addendum 1322; left since the pin 08b034b: CL-751, CL-822; arrived: CL-856, CL-857) MEASURED with tools/ratchet_pin.py at vault bf93668
#: ~~UNFOLDED_CL_VAULT = "bf93668a0516ef43470fdcb9103e9e1d197df3c5"~~   # its pin, struck 2026-11-18 by the F16 / CL-808 fold below
#: ~~UNFOLDED_CL_BASELINE = 92   # 2026-11-18 by the F16 / CL-808 fold (A2, ledger addendum 1323; left since the pin bf93668: CL-808; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7adbbd1~~   # struck 2026-11-18 by the F119 fold below
#: ~~UNFOLDED_CL_VAULT = "7adbbd19790e013c3e239dc565ffcbaff45bb681"~~   # its pin, struck 2026-11-18 by the F119 fold below
#: ~~UNFOLDED_CL_BASELINE = 89~~   # struck 2026-11-18 by the F199 / CL-851 fold below; was: 2026-11-18 by the F119 / CL-737, CL-767, CL-836 fold (A10, ledger addenda 1304, 1315, 1324; left since the pin 7adbbd1: CL-737, CL-767, CL-836; arrived: none) MEASURED with tools/ratchet_pin.py at vault 7adbbd1
#: ~~UNFOLDED_CL_VAULT = "7adbbd19790e013c3e239dc565ffcbaff45bb681"~~   # its pin, struck 2026-11-18 by the F199 / CL-851 fold below
#: ~~UNFOLDED_CL_BASELINE = 89~~   # struck 2026-11-19 by the F215 / CL-844 fold below; was: 2026-11-18 by the F199 / CL-851 fold (A1, ledger addendum 1325; left since the pin 7adbbd1: CL-851; arrived: CL-858) MEASURED with tools/ratchet_pin.py at vault 4633b4b
#: ~~UNFOLDED_CL_VAULT = "4633b4b23c6b95c7cb7a5215a26e152303fdc330"~~   # its pin, struck 2026-11-19 by the F215 / CL-844 fold below
#: ~~UNFOLDED_CL_BASELINE = 90~~   # struck 2026-11-19 by the F13 / CL-799 fold below; was: 2026-11-19 by the F215 / CL-844 fold (A4, ledger addendum 1326; left since the pin 4633b4b: CL-844; arrived: CL-859, CL-860) MEASURED with tools/ratchet_pin.py at vault ed0a902
#: ~~UNFOLDED_CL_VAULT = "ed0a902f44c2a14615cd3abbb8d064e33ca18f21"~~   # its pin, struck 2026-11-19 by the F13 / CL-799 fold below
#: ~~UNFOLDED_CL_BASELINE = 92~~   # struck 2026-11-19 by the F121 / CL-768 fold below; was: 2026-11-19 by the F13 / CL-799 fold (A10, ledger addendum 1327; left since the pin ed0a902: CL-799; arrived: CL-861, CL-862, CL-863) MEASURED with tools/ratchet_pin.py at vault e765288
#: ~~UNFOLDED_CL_VAULT = "e765288c2b5ef1baeab4b45909dd66317a15ce8c"~~   # its pin, struck 2026-11-19 by the F121 / CL-768 fold below
#: ~~UNFOLDED_CL_BASELINE = 93~~   # struck 2026-11-19 by the F193 / CL-748, CL-781 fold below; was: 2026-11-19 by the F121 / CL-768 fold (A5, ledger addendum 1328; left since the pin e765288: CL-768; arrived: CL-864, CL-865) MEASURED with tools/ratchet_pin.py at vault 2688613
#: ~~UNFOLDED_CL_VAULT = "2688613ed17228e468b912d505e3618627e78582"~~   # its pin, struck 2026-11-19 by the F193 / CL-748, CL-781 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-19 by the F72 / CL-798 fold below; was: 2026-11-19 by the F193 / CL-748, CL-781 fold (A11, the F193 ledger addendum; left since the pin 2688613: CL-748, CL-781; arrived: CL-866, CL-867, CL-868, CL-869, CL-870, CL-871, CL-872, CL-873, CL-874, CL-875) MEASURED with tools/ratchet_pin.py at vault 4e7b4c3
#: ~~UNFOLDED_CL_VAULT = "4e7b4c35ab1d5ec864a31721d18f8e705a5aa7ef"~~   # its pin, struck 2026-11-19 by the F72 / CL-798 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-19 by the F03 / CL-846, CL-850, CL-854 fold below; was: 2026-11-19 by the F72 / CL-798 fold (A12, ledger addendum 1331; left since the pin 4e7b4c3: CL-798; arrived: CL-876, CL-877) MEASURED with tools/ratchet_pin.py at vault aa97345
#: ~~UNFOLDED_CL_VAULT = "aa973458f99c5f80114044520ee1b549df4cf1b3"~~   # its pin, struck 2026-11-19 by the F03 / CL-846, CL-850, CL-854 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-19 by the F196 / CL-762 fold below; was: 2026-11-19 by the F03 / CL-846, CL-850, CL-854 fold (A2, ledger addendum 1339; left since the pin aa97345: CL-846, CL-850, CL-854; arrived: CL-878) MEASURED with tools/ratchet_pin.py at vault 03552ff
#: ~~UNFOLDED_CL_VAULT = "03552ffeb2c538b8186cfd424d3d4aaf327ced6f"~~   # its pin, struck 2026-11-19 by the F196 / CL-762 fold below
#: ~~UNFOLDED_CL_BASELINE = 103~~   # struck 2026-11-19 by the F06 / CL-766 fold below; was: 2026-11-19 by the F196 / CL-762 fold (A5, ledger addendum 1335; left since the pin 03552ff: CL-762; arrived: CL-879, CL-880, CL-881, CL-882) MEASURED with tools/ratchet_pin.py at vault 1ad60d5
#: ~~UNFOLDED_CL_VAULT = "1ad60d5a501715f8210704b81efed3c0b6a2ea7f"~~   # its pin, struck 2026-11-19 by the F06 / CL-766 fold below
#: ~~UNFOLDED_CL_BASELINE = 103~~   # struck 2026-11-19 by the F173 / CL-743 fold below; was: 2026-11-19 by the F06 / CL-766 fold (A13, ledger addendum 1330; left since the pin 1ad60d5: CL-766; arrived: CL-883) MEASURED with tools/ratchet_pin.py at vault a7a31f3
#: ~~UNFOLDED_CL_VAULT = "a7a31f3d3fff286b0d56e8b05c34ab4bfd37f13e"~~   # its pin, struck 2026-11-19 by the F173 / CL-743 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-19 by the F192 / CL-736, CL-866, CL-867 fold below; was: 2026-11-19 by the F173 / CL-743 fold (A14, ledger addendum 1329; left since the pin a7a31f3: CL-743; arrived: none) MEASURED with tools/ratchet_pin.py at vault 50017e7
#: ~~UNFOLDED_CL_VAULT = "50017e79163d974c8466545217065395cd7bc59f"~~   # its pin, struck 2026-11-19 by the F192 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-19 by the F131 / CL-815 fold below; was: 2026-11-19 by the F192 / CL-736, CL-866, CL-867 fold (A15, ledger addendum 1336; left since the pin 50017e7: CL-736, CL-866, CL-867; arrived: CL-884) MEASURED with tools/ratchet_pin.py at vault df07dad
#: ~~UNFOLDED_CL_VAULT = "df07dadd3b43af9949049bde2f662f2faf1997e2"~~   # its pin, struck 2026-11-19 by the F131 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-19 by the F232 / CL-874 fold below; was: 2026-11-19 by the F131 / CL-815 fold (A4, ledger addendum 1337; left since the pin df07dad: CL-815; arrived: none) MEASURED with tools/ratchet_pin.py at vault 0f18064
#: ~~UNFOLDED_CL_VAULT = "0f1806447c1d04192ec71475ea7e54986239b078"~~   # its pin, struck 2026-11-19 by the F232 fold below
#: ~~UNFOLDED_CL_BASELINE = 98~~   # struck 2026-11-19 by the F176 / CL-697, CL-759, CL-765, CL-838 fold below; was: 2026-11-19 by the F232 / CL-874 fold (A12, ledger addendum 1350; left since the pin 0f18064: CL-874; arrived: none) MEASURED with tools/ratchet_pin.py at vault 2573aaa
#: ~~UNFOLDED_CL_VAULT = "2573aaaea7ea8035d2eeb179ba4fd73e9644c74c"~~   # its pin, struck 2026-11-19 by the F176 fold below
#: ~~UNFOLDED_CL_BASELINE = 94~~   # struck 2026-11-19 by the F194 / CL-760 fold below; was: 2026-11-19 by the F176 / CL-697, CL-759, CL-765, CL-838 fold (A3, ledger addendum 1344; left since the pin 2573aaa: CL-697, CL-759, CL-765, CL-838; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5eabeee
#: ~~UNFOLDED_CL_VAULT = "5eabeeec49855e38d0aa80a9785501933ac3cedf"~~   # its pin, struck 2026-11-19 by the F194 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # struck 2026-11-19 by the F43 / CL-864, CL-873 fold below; was: 2026-11-19 by the F194 / CL-760 fold (A10, ledger addendum 1347; left since the pin 5eabeee: CL-760; arrived: CL-885, CL-886) MEASURED with tools/ratchet_pin.py at vault ebe925e
#: ~~UNFOLDED_CL_VAULT = "ebe925e72072bef8f360fb2a82b9933bea17cedf"~~   # its pin, struck 2026-11-19 by the F43 fold below
#: ~~UNFOLDED_CL_BASELINE = 96~~   # struck 2026-11-19 by the F74 / CL-511, 855, 863, 868, 870, 871, 884 fold below; was: 2026-11-19 by the F43 / CL-864, CL-873 fold (A1, ledger addenda 1334, 1338, 1345; left since the pin ebe925e: CL-864, CL-873; arrived: CL-887, CL-888, CL-889) MEASURED with tools/ratchet_pin.py at vault 2cf0838
#: ~~UNFOLDED_CL_VAULT = "2cf08385742d243f8ecaaa3f428014cc456d50b1"~~   # its pin, struck 2026-11-19 by the F74 fold below
#: ~~UNFOLDED_CL_BASELINE = 89~~   # struck 2026-11-19 by the F118 / CL-631, CL-860, CL-877 fold below; was: 2026-11-19 by the F74 / CL-511, CL-855, CL-863, CL-868, CL-870, CL-871, CL-884 fold (A6, ledger addendum 1349; left since the pin 2cf0838: those seven; arrived: none) MEASURED with tools/ratchet_pin.py at vault 2cf0838
#: ~~UNFOLDED_CL_VAULT = "2cf08385742d243f8ecaaa3f428014cc456d50b1"~~   # its pin, struck 2026-11-19 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 86~~   # struck 2026-11-19 by the F03 / CL-847 fold below; was: 2026-11-19 by the F118 / CL-631, CL-860, CL-877 fold (A7, ledger addenda 1300, 1340, 1346; left since the pin 2cf0838: CL-631, CL-860, CL-877; arrived: none) MEASURED with tools/ratchet_pin.py at vault 2cf0838
#: ~~UNFOLDED_CL_VAULT = "2cf08385742d243f8ecaaa3f428014cc456d50b1"~~   # its pin, struck 2026-11-19 by the F03 / CL-847 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # struck 2026-11-19 by the F207 / CL-806 fold below; was: 2026-11-19 by the F03 / CL-847 fold (A2, ledger addendum 1339; left since the pin 2cf0838: CL-847; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5a49a5a
#: ~~UNFOLDED_CL_VAULT = "5a49a5a823cf6b3e2a90c17aa0955e57c16467cf"~~   # its pin, struck 2026-11-19 by the F207 fold below
#: ~~UNFOLDED_CL_BASELINE = 84~~   # struck 2026-11-19 by the F195 / CL-761 fold below; was: 2026-11-19 by the F207 / CL-806 fold (A12, ledger addendum 1352; left since the pin 5a49a5a: CL-806; arrived: none) MEASURED with tools/ratchet_pin.py at vault 2d8a7a8
#: ~~UNFOLDED_CL_VAULT = "2d8a7a8a3f86872ae0dfc2fd5b1ad2f36963e187"~~   # its pin, struck 2026-11-19 by the F195 / CL-761 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # struck 2026-11-19 by the F200 / CL-893 fold below; was: 2026-11-19 by the F195 / CL-761 fold (A5, ledger addendum 1357; left since the pin 2d8a7a8: CL-761; arrived: CL-890, CL-891) MEASURED with tools/ratchet_pin.py at vault f3865dd
#: ~~UNFOLDED_CL_VAULT = "f3865ddff0041f94498148286d2ed7978938e992"~~   # its pin, struck 2026-11-19 by the F200 fold below
#: ~~UNFOLDED_CL_BASELINE = 86~~   # struck 2026-11-19 by the F197 / CL-769 fold below; was: 2026-11-19 by the F200 / CL-893 fold (A15, ledger addendum 1359; left since the pin f3865dd: none by the measure, CL-893 logged and folded inside the window; arrived: CL-892) MEASURED with tools/ratchet_pin.py at vault 4038a38
#: ~~UNFOLDED_CL_VAULT = "4038a38264094872f62171872dfdfacc16a9b775"~~   # its pin, struck 2026-11-19 by the F197 fold below
#: ~~UNFOLDED_CL_BASELINE = 86~~   # struck 2026-11-19 by the F09 / CL-827 fold below; was: 2026-11-19 by the F197 / CL-769 fold (A6, ledger addendum 1361; left since the pin 4038a38: CL-769; arrived: CL-894) MEASURED with tools/ratchet_pin.py at vault d8d98f9
#: ~~UNFOLDED_CL_VAULT = "d8d98f94da52ad3d45e9f4d6e1d52f42308e1d53"~~   # its pin, struck 2026-11-19 by the F09 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # struck 2026-11-19 by the F168 / CL-817, CL-892 fold below; was: 2026-11-19 by the F09 / CL-827 fold (A10, ledger addendum 1360; left since the pin d8d98f9: CL-827; arrived: none) MEASURED with tools/ratchet_pin.py at vault b55e899
#: ~~UNFOLDED_CL_VAULT = "b55e899781dbc66394b8b2cf4c9fdc7c616ac823"~~   # its pin, struck 2026-11-19 by the F168 fold below
#: ~~UNFOLDED_CL_BASELINE = 83~~   # struck 2026-11-19 by the F198 / CL-786 fold below; was: 2026-11-19 by the F168 / CL-817, CL-892 fold (A12, ledger addendum 1362; left since the pin b55e899: CL-817, CL-892; arrived: none) MEASURED with tools/ratchet_pin.py at vault be797cf
#: ~~UNFOLDED_CL_VAULT = "be797cfda598ae4a556751c172f02931a2dacaf5"~~   # its pin, struck 2026-11-19 by the F198 / CL-786 fold below
#: ~~UNFOLDED_CL_BASELINE = 83~~   # struck 2026-11-20 by the F156 / CL-804 fold below; was: 2026-11-19 by the F198 / CL-786 fold (A1, ledger addendum 1367; left since the pin be797cf: CL-786; arrived: CL-895, the F240 door row) MEASURED with tools/ratchet_pin.py at vault c690ab1
#: ~~UNFOLDED_CL_VAULT = "c690ab1713ca0834cf5680d9b6e17dba52405003"~~   # its pin, struck 2026-11-20 by the F156 / CL-804 fold below
#: ~~UNFOLDED_CL_BASELINE = 85~~   # struck 2026-11-20 by the F82 / CL-805 fold below; was: 2026-11-20 by the F156 / CL-804 fold (A6, ledger addendum 1369; left since the pin c690ab1: CL-804; arrived: CL-896, CL-897, CL-898, peers' door rows) MEASURED with tools/ratchet_pin.py at vault 059ed25
#: ~~UNFOLDED_CL_VAULT = "059ed252739cf14c4cee6ea449f6b9dc8fa63762"~~   # its pin, struck 2026-11-20 by the F82 / CL-805 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # struck 2026-11-20 by the F24 / CL-898 fold below; was: 2026-11-20 by the F82 / CL-805 fold (A14, ledger addendum 1371; left since the pin 059ed25: CL-805; arrived: CL-899 to CL-909, peers' door rows) MEASURED with tools/ratchet_pin.py at vault 5f2711e
#: ~~UNFOLDED_CL_VAULT = "5f2711efd4e27703b60263e5286ce2abf9272f54"~~   # its pin, struck 2026-11-20 by the F24 / CL-898 fold below
#: ~~UNFOLDED_CL_BASELINE = 94~~   # struck 2026-11-20 by the F72 / CL-904 fold below; was: 2026-11-20 by the F24 / CL-898 fold (A5, ledger addendum 1373; left since the pin 5f2711e: CL-898, arrived: none) MEASURED with tools/ratchet_pin.py at vault 3c4ad4f
#: ~~UNFOLDED_CL_VAULT = "3c4ad4f55a6116d2c092ecea5714b110505f33f9"~~   # its pin, struck 2026-11-20 by the F72 fold below
#: ~~UNFOLDED_CL_BASELINE = 97~~   # struck 2026-11-20 by the F206 / CL-901 fold below; was: 2026-11-20 by the F72 / CL-904 fold (A12, ledger addendum 1370; left since the pin 3c4ad4f: CL-904; arrived: CL-910, CL-911, CL-912, CL-913) MEASURED with tools/ratchet_pin.py at vault 5c7d9f4
#: ~~UNFOLDED_CL_VAULT = "5c7d9f4b9fe8a0232b2938500af90c742757c4bd"~~   # its pin, struck 2026-11-20 by the F206 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F199 / CL-905, CL-906 fold below; was: 2026-11-20 by the F206 / CL-901 fold (A7, ledger addendum 1372; left since the pin 5c7d9f4: CL-901; arrived: CL-914, CL-915, CL-916) MEASURED with tools/ratchet_pin.py at vault e470682
#: ~~UNFOLDED_CL_VAULT = "e470682319aed8478632c3979a8aafecdd592759"~~   # its pin, struck 2026-11-20 by the F199 / CL-905, CL-906 fold below
#: ~~UNFOLDED_CL_BASELINE = 97~~   # struck 2026-11-20 by the F14 / CL-787, CL-811, CL-858 fold below; was: 2026-11-20 by the F199 / CL-905, CL-906 fold (A1, ledger addendum 1376; left since the pin e470682: CL-905, CL-906; arrived: none) MEASURED with tools/ratchet_pin.py at vault dc09be5
#: ~~UNFOLDED_CL_VAULT = "dc09be57d08eceb00fd2beeda6560b54b8d7c820"~~   # its pin, struck 2026-11-20 by the F14 / CL-787, CL-811, CL-858 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # struck 2026-11-20 by the F24 / CL-916 fold below; was: 2026-11-20 by the F14 / CL-787, CL-811, CL-858 fold (A11, ledger addenda 1374 and 1378; left since the pin dc09be5: CL-787, CL-811, CL-858; arrived: CL-917) MEASURED with tools/ratchet_pin.py at vault 8f3b16c
#: ~~UNFOLDED_CL_VAULT = "8f3b16c1c21de401840992a4b5f2fcc938c71053"~~   # its pin, struck 2026-11-20 by the F24 / CL-916 fold below
#: ~~UNFOLDED_CL_BASELINE = 98~~   # struck 2026-11-20 by the F216 / CL-777, CL-912 fold below; was: 2026-11-20 by the F24 / CL-916 fold (A5, ledger addendum 1373; left since the pin 8f3b16c: CL-916; arrived: CL-918 to CL-921, peers' door rows) MEASURED with tools/ratchet_pin.py at vault 595809c
#: ~~UNFOLDED_CL_VAULT = "595809c2adb43a510d5384c158c2f457643e1ab0"~~   # its pin, struck 2026-11-20 by the F216 fold below
#: ~~UNFOLDED_CL_BASELINE = 96~~   # struck 2026-11-20 by the F206 / CL-919 fold below; was: 2026-11-20 by the F216 / CL-777, CL-912 fold (A3, ledger addendum 1379; left since the pin 595809c: CL-777, CL-912; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3eeb7d5
#: ~~UNFOLDED_CL_VAULT = "3eeb7d5ab0360a9331c3e107c1aa4f2834cef8e4"~~   # its pin, struck 2026-11-20 by the F206 / CL-919 fold below
#: ~~UNFOLDED_CL_BASELINE = 95~~   # struck 2026-11-20 by the F03 / CL-903 fold below; was: 2026-11-20 by the F206 / CL-919 fold (A7, the note under ledger addendum 1372; left since the pin 3eeb7d5: CL-919; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3eeb7d5
#: ~~UNFOLDED_CL_VAULT = "3eeb7d5ab0360a9331c3e107c1aa4f2834cef8e4"~~   # its pin, struck 2026-11-20 by the F03 / CL-903 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F160 / CL-911, CL-897 fold below; was: 2026-11-20 by the F03 / CL-903 fold (A2, the note under ledger addendum 1368; left since the pin 3eeb7d5: CL-903; arrived: CL-922, CL-923, CL-924, CL-925, CL-926) MEASURED with tools/ratchet_pin.py at vault a1f6383
#: ~~UNFOLDED_CL_VAULT = "a1f6383991875bd9333fbdadf95fc655e3bcab37"~~   # its pin, struck 2026-11-20 by the F160 / CL-911, CL-897 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F237 / CL-891 fold below; was: 2026-11-20 by the F160 / CL-911, CL-897 fold (A5, ledger addendum 1383; left since the pin a1f6383: CL-897, CL-911; arrived: CL-927, CL-928, CL-929) MEASURED with tools/ratchet_pin.py at vault 3afcd77
#: ~~UNFOLDED_CL_VAULT = "3afcd77aee6db2b23216c1b25df2a2829d595272"~~   # its pin, struck 2026-11-20 by the F237 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F205 / CL-800, CL-927, CL-929 fold below; was: 2026-11-20 by the F237 / CL-891 fold (A10, ledger addendum 1385; left since the pin 3afcd77: CL-891; arrived: CL-930) MEASURED with tools/ratchet_pin.py at vault b00cf1b
#: ~~UNFOLDED_CL_VAULT = "b00cf1bd2ccc99ee33fe5a66e42e8ab6c971acbd"~~   # its pin, struck 2026-11-20 by the F205 fold below
#: ~~UNFOLDED_CL_BASELINE = 97~~   # struck 2026-11-20 by the F239 / CL-894 fold below; was: 2026-11-20 by the F205 / CL-800, CL-927, CL-929 fold (A4, ledger addendum 1386; left since the pin b00cf1b: CL-800, CL-927, CL-929; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4d1b17f
#: ~~UNFOLDED_CL_VAULT = "4d1b17ff91c3e4b075523637ca8477f65e6d1aab"~~   # its pin, struck 2026-11-20 by the F239 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F119 / CL-883 fold below; was: 2026-11-20 by the F239 / CL-894 fold (A3, ledger addendum 1391; left since the pin 4d1b17f: CL-894; arrived: CL-931, CL-932, CL-933, CL-934, peers' door rows) MEASURED with tools/ratchet_pin.py at vault 0d33aba
#: ~~UNFOLDED_CL_VAULT = "0d33aba2bdda6d528342fec15a6de349f94ebe18"~~   # its pin, struck 2026-11-20 by the F119 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-20 by the F219 / CL-882 fold below; was: 2026-11-20 by the F119 / CL-883 fold (A10, ledger addendum 1392; left since the pin 0d33aba: CL-883; arrived: CL-935, CL-936, peers' door rows) MEASURED with tools/ratchet_pin.py at vault ce9c58d
#: ~~UNFOLDED_CL_VAULT = "ce9c58de019146d9340ac8d063f55997147b6abb"~~   # its pin, struck 2026-11-20 by the F219 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F118 / CL-909 fold below; was: 2026-11-20 by the F219 / CL-882 fold (A14, ledger addendum 1393; left since the pin ce9c58d: CL-882; arrived: none) MEASURED with tools/ratchet_pin.py at vault 933c747
#: ~~UNFOLDED_CL_VAULT = "933c747c704575ac274e3d1dd2026c305ce15c86"~~   # its pin, struck 2026-11-20 by the F118 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F14 / CL-917 fold below; was: 2026-11-20 by the F118 / CL-909 fold (A7, ledger addendum 1394; left since the pin 933c747: CL-909; arrived: none) MEASURED with tools/ratchet_pin.py at vault 44f680a
#: ~~UNFOLDED_CL_VAULT = "44f680a298fc93b1e423111a054d7909ab3e6ff5"~~   # its pin, struck 2026-11-20 by the F14 / CL-917 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-20 by the F242 / CL-902, CL-928, CL-933 fold below; was: 2026-11-20 by the F14 / CL-917 fold (A11, ledger addendum 1396; left since the pin 44f680a: CL-917; arrived: CL-937, CL-938, CL-939) MEASURED with tools/ratchet_pin.py at vault f6949dd
#: ~~UNFOLDED_CL_VAULT = "f6949ddfb40b9db97b621be19137bfba6c6c425e"~~   # its pin, struck 2026-11-20 by the F242 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F236 / CL-888 fold below; was: 2026-11-20 by the F242 / CL-902, CL-928, CL-933 fold (A1, ledger addendum 1390; left since the pin f6949dd: CL-902, CL-928, CL-933; arrived: CL-940, CL-941) MEASURED with tools/ratchet_pin.py at vault 52548c8
#: ~~UNFOLDED_CL_VAULT = "52548c8cd501e8b3043eb5fb7463b7f1c2f9653c"~~   # its pin, struck 2026-11-20 by the F236 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F240 / CL-895 fold below; was: 2026-11-20 by the F236 / CL-888 fold (A6, ledger addendum 1401; left since the pin 52548c8: CL-888; arrived: CL-942) MEASURED with tools/ratchet_pin.py at vault 18b680f
#: ~~UNFOLDED_CL_VAULT = "18b680face6d309b5a5b8049fe1caea1bd9533d9"~~   # its pin, struck 2026-11-20 by the F240 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-20 by the F21 / CL-865, CL-907 fold below; was: 2026-11-20 by the F240 / CL-895 fold (A4, ledger addendum 1403; left since the pin 18b680f: CL-895; arrived: CL-943, CL-944, CL-945) MEASURED with tools/ratchet_pin.py at vault f2f158f
#: ~~UNFOLDED_CL_VAULT = "f2f158f206a226dfd5f5e2fbfb8b0fca673bbc8f"~~   # its pin, struck 2026-11-20 by the F21 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-20 by the F158 / CL-859 fold below; was: 2026-11-20 by the F21 / CL-865, CL-907 fold (A5, ledger addendum 1404; left since the pin f2f158f: CL-865, CL-907; arrived: CL-946, CL-947) MEASURED with tools/ratchet_pin.py at vault 7d4ae32
#: ~~UNFOLDED_CL_VAULT = "7d4ae32285da6b4f134668ad1bd0041c275d57f8"~~   # its pin, struck 2026-11-20 by the F158 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-20 by the F20 / CL-812, CL-824, CL-879, CL-896 fold below; was: 2026-11-20 by the F158 / CL-859 fold (A10, ledger addendum 1398; left since the pin 7d4ae32: CL-859; arrived: CL-948) MEASURED with tools/ratchet_pin.py at vault fd53258
#: ~~UNFOLDED_CL_VAULT = "fd53258fa1268fe204e710b66453269ad379f1c8"~~   # its pin, struck 2026-11-20 by the F20 fold below
#: ~~UNFOLDED_CL_BASELINE = 100~~   # struck 2026-11-20 by the F247 / CL-921, CL-930, CL-947 fold below; was: 2026-11-20 by the F20 / CL-812, CL-824, CL-879, CL-896 fold (A8, ledger addenda 1343, 1380, 1409; left since the pin fd53258: CL-812, CL-824, CL-879, CL-896; arrived: CL-949, CL-950) MEASURED with tools/ratchet_pin.py at vault 911e2aa
#: ~~UNFOLDED_CL_VAULT = "911e2aa31726540052c65085e5ad608051effae8"~~   # its pin, struck 2026-11-20 by the F247 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F248 / CL-924 fold below; was: 2026-11-20 by the F247 / CL-921, CL-930, CL-947 fold (A4, ledger addendum 1408; left since the pin 911e2aa: CL-921, CL-930, CL-947; arrived: CL-951, CL-952) MEASURED with tools/ratchet_pin.py at vault 42d81d8
#: ~~UNFOLDED_CL_VAULT = "42d81d85989413af847b9d8e871cc7fad96b1730"~~   # its pin, struck 2026-11-20 by the F248 fold below
#: ~~UNFOLDED_CL_BASELINE = 98~~   # struck 2026-11-20 by the F254 / CL-937 fold below; was: 2026-11-20 by the F248 / CL-924 fold (A1, ledger addendum 1412; left since the pin 42d81d8: CL-924; arrived: none) MEASURED with tools/ratchet_pin.py at vault 42d81d8
#: ~~UNFOLDED_CL_VAULT = "42d81d85989413af847b9d8e871cc7fad96b1730"~~   # its pin, struck 2026-11-20 by the F254 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F160 / CL-952 fold below; was: 2026-11-20 by the F254 / CL-937 fold (A14, ledger addendum 1413; left since the pin 42d81d8: CL-937; arrived: CL-954, CL-955) MEASURED with tools/ratchet_pin.py at vault 78e19e2
#: ~~UNFOLDED_CL_VAULT = "78e19e23b792656fb2a222bf0214845b7d7e425d"~~   # its pin, struck 2026-11-20 by the F160 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-20 by the F249 / CL-922, CL-923, CL-938 fold below; was: 2026-11-20 by the F160 / CL-952 fold (A5, ledger addendum 1415; left since the pin 78e19e2: CL-952; arrived: CL-953, CL-956, CL-957, CL-958) MEASURED with tools/ratchet_pin.py at vault ff2adec
#: ~~UNFOLDED_CL_VAULT = "ff2adeca44d3bab9a346a4222ac4979513893bac"~~   # its pin, struck 2026-11-20 by the F249 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-20 by the F03 / CL-941, CL-948 fold below; was: 2026-11-20 by the F249 / CL-922, CL-923, CL-938 fold (A6, ledger addendum 1416; left since the pin ff2adec: CL-922, CL-923, CL-938; arrived: CL-959, CL-960) MEASURED with tools/ratchet_pin.py at vault e8e3aef
#: ~~UNFOLDED_CL_VAULT = "e8e3aefa28a119918d62f7509bac681dbc39cd36"~~   # its pin, struck 2026-11-20 by the F03 / CL-941, CL-948 fold below
#: ~~UNFOLDED_CL_BASELINE = 99~~   # struck 2026-11-20 by the F206 / CL-803, CL-954 fold below; was: 2026-11-20 by the F03 / CL-941, CL-948 fold (A2, ledger addendum 1419; left since the pin e8e3aef: CL-941, CL-948; arrived: none) MEASURED with tools/ratchet_pin.py at vault 9e7ea01
#: ~~UNFOLDED_CL_VAULT = "9e7ea017cf7c5f7cbff7dbe733fc8ae7e4feb3e8"~~   # its pin, struck 2026-11-20 by the F206 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-20 by the F256 / CL-943, CL-944, CL-959 fold below; was: 2026-11-20 by the F206 / CL-803, CL-954 fold (A7, ledger addendum 1421; left since the pin 9e7ea01: CL-803, CL-954; arrived: CL-961, CL-962, CL-963, CL-964) MEASURED with tools/ratchet_pin.py at vault b215a93
#: ~~UNFOLDED_CL_VAULT = "b215a937ec2d22d8ae4ec7d5cf432d4a73373e52"~~   # its pin, struck 2026-11-20 by the F256 fold below
#: ~~UNFOLDED_CL_BASELINE = 101~~   # struck 2026-11-20 by the F255 / CL-936 fold below; was: 2026-11-20 by the F256 / CL-943, CL-944, CL-959 fold (A1, ledger addendum 1422; left since the pin b215a93: CL-943, CL-944, CL-959; arrived: CL-965, CL-966, CL-967) MEASURED with tools/ratchet_pin.py at vault 71910e9
#: ~~UNFOLDED_CL_VAULT = "71910e974556145ea84ae9a8a6fe0fb61f19c6ce"~~   # its pin, struck 2026-11-20 by the F255 fold below
#: ~~UNFOLDED_CL_BASELINE = 102~~   # struck 2026-11-20 by the F176 / CL-976 fold below; was: 2026-11-20 by the F255 / CL-936 fold (A8, ledger addendum 1425; left since the pin 71910e9: CL-936; arrived: CL-968, CL-969) MEASURED with tools/ratchet_pin.py at vault 859fd16
#: ~~UNFOLDED_CL_VAULT = "859fd16ff20bdbe8c4c968d2b8430662cc26b9c1"~~   # its pin, struck 2026-11-20 by the F176 fold below
#: ~~UNFOLDED_CL_BASELINE = 115~~   # struck 2026-11-20 by the F74 / CL-980 fold below; was: 2026-11-20 by the F176 / CL-976 fold (A3, ledger addendum 1428; left since the pin 859fd16: none; arrived: CL-970 to CL-983, peers' door rows, CL-976 folded here) MEASURED with tools/ratchet_pin.py at vault 0d856aa
#: ~~UNFOLDED_CL_BASELINE = 114~~   # struck 2026-11-20 by the F03 / CL-814 fold below; was: 2026-11-20 by the F74 / CL-980 fold (A6, ledger addendum 1429; left since the pin 0d856aa: CL-980; arrived: none) MEASURED with tools/ratchet_pin.py at vault 2dc3e32
#: ~~UNFOLDED_CL_VAULT = "0d856aa3c93b9dc57c1ebab9350c34eaa9425edf"~~   # its pin, struck 2026-11-20 by the F74 fold below
#: ~~UNFOLDED_CL_VAULT = "2dc3e32e772ef49157a8298ea15713fd85561436"~~   # its pin, struck 2026-11-20 by the F03 / CL-814 fold below
#: ~~UNFOLDED_CL_BASELINE = 115~~   # struck 2026-11-20 by the F03 / CL-970 fold below; was: 2026-11-20 by the F03 / CL-814 fold (A2, ledger addendum 1431; left since the pin 2dc3e32: CL-814; arrived: CL-984, CL-985) MEASURED with tools/ratchet_pin.py at vault b140984
#: ~~UNFOLDED_CL_VAULT = "b140984ffbd85ed8f232c7fed91e0b1e8c2e9f1f"~~   # its pin, struck 2026-11-20 by the F03 / CL-970 fold below
#: ~~UNFOLDED_CL_BASELINE = 114~~   # struck 2026-11-29 by the F01 / CL-977 fold below; was: 2026-11-20 by the F03 / CL-970 fold (A2, ledger addendum 1432; left since the pin b140984: CL-970; arrived: none) MEASURED with tools/ratchet_pin.py at vault 95049e8
#: ~~UNFOLDED_CL_VAULT = "95049e8292945750d738206214706850a1c6ca2d"~~   # its pin, struck 2026-11-29 by the F01 / CL-977 fold below
#: ~~UNFOLDED_CL_BASELINE = 117~~   # struck 2026-11-29 by the F74 / CL-961 fold below; was: 2026-11-29 by the F01 / CL-977 and CL-988 fold (A2, ledger addendum 1435; left since the pin 95049e8: CL-977, and CL-988 both arrived and left; arrived: CL-986, CL-987, CL-989, CL-990) MEASURED with tools/ratchet_pin.py at vault ee7284e
#: ~~UNFOLDED_CL_VAULT = "ee7284ebb3a93987df1aa2746b2c0c64042f86cd"~~   # its pin, struck 2026-11-29 by the F74 / CL-961 fold below
#: ~~UNFOLDED_CL_BASELINE = 116~~   # struck 2026-11-29 by the F14 / CL-963, CL-966 and CL-967 fold below; was: 2026-11-29 by the F74 / CL-961 fold (A6, ledger addendum 1439; left since the pin ee7284e: CL-961; arrived: none) MEASURED with tools/ratchet_pin.py at vault c9eeee5
#: ~~UNFOLDED_CL_VAULT = "c9eeee5ade111f9d8d0deae94d262a4f3c866f2e"~~   # its pin, struck 2026-11-29 by the F14 fold below
#: ~~UNFOLDED_CL_BASELINE = 113~~   # struck 2026-11-29 by the F21 / CL-981 fold below; was: 2026-11-29 by the F14 / CL-963, CL-966 and CL-967 fold (A11, ledger addenda 1430 and 1440; left since the pin c9eeee5: CL-963, CL-966, CL-967; arrived: none) MEASURED with tools/ratchet_pin.py at vault e5175bd
#: ~~UNFOLDED_CL_VAULT = "e5175bd731feeee4d456c0dbf6f8fd730848cfe6"~~   # its pin, struck 2026-11-29 by the F21 fold below
#: ~~UNFOLDED_CL_BASELINE = 114~~   # struck 2026-11-30 by the F243 / CL-910 fold below; was: 2026-11-29 by the F21 / CL-981 fold (A5, ledger addendum 1444; left since the pin e5175bd: CL-981; arrived: CL-992, CL-993) MEASURED with tools/ratchet_pin.py at vault e011d43
#: ~~UNFOLDED_CL_VAULT = "e011d4350958ef036f2674d0b24dac28b759d7b5"~~   # its pin, struck 2026-11-30 by the F243 fold below
#: ~~UNFOLDED_CL_BASELINE = 114~~   # struck 2026-11-30 by the F74 / CL-958 fold below; was: 2026-11-30 by the F243 / CL-910 fold (A7, ledger addenda 1441 and 1446; left since the pin e011d43: CL-910; arrived: CL-991) MEASURED with tools/ratchet_pin.py at vault 50ac8cc
#: ~~UNFOLDED_CL_VAULT = "50ac8cc55fb8f0cb95c20da933b6d8d9487c3674"~~   # its pin, struck 2026-11-30 by the F74 / CL-958 fold below
#: ~~UNFOLDED_CL_BASELINE = 121~~   # struck 2026-11-30 by the F199 fold below; was: 2026-11-30 by the F74 / CL-958 fold (A6, ledger addendum 1449; left since the pin 50ac8cc: CL-958; arrived: CL-994, CL-995, CL-996, CL-997, CL-998, CL-999, CL-1000, CL-1001) MEASURED with tools/ratchet_pin.py at vault 4d16d5c
#: ~~UNFOLDED_CL_VAULT = "4d16d5c7780dab49a33fac70f5f253dcac01e007"~~   # its pin, struck 2026-11-30 by the F199 fold below
#: ~~UNFOLDED_CL_BASELINE = 119~~   # struck 2026-11-30 by the F10 / CL-913 fold below; was: 2026-11-30 by the F199 / CL-969 + CL-972 fold (A1, ledger addenda 1434 and 1451; left since the pin 4d16d5c: CL-969, CL-972; arrived: none) MEASURED with tools/ratchet_pin.py at vault 183b966
#: ~~UNFOLDED_CL_VAULT = "183b9667cd6dc7b7ff6b4c6dd8f01ab8ca4c6a9e"~~   # its pin, struck 2026-11-30 by the F10 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-11-30 by the F10 / CL-1005 fold below; was: 2026-11-30 by the F10 / CL-913 fold (A3, ledger addendum 1452; left since the pin 183b966: CL-913; arrived: CL-1002 to CL-1007, peers' door rows) MEASURED with tools/ratchet_pin.py at vault 76a89cc
#: ~~UNFOLDED_CL_VAULT = "76a89cc89b78a8589b10112935dbfcd47eb6e8fe"~~   # its pin, struck 2026-11-30 by the F10 / CL-1005 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-01 by the F250 fold below; was: 2026-11-30 by the F10 / CL-1005 fold (A3, ledger addendum 1462; left since the pin 76a89cc: CL-1005; arrived: CL-1008) MEASURED with tools/ratchet_pin.py at vault 392360f
#: ~~UNFOLDED_CL_VAULT = "392360fb932c187cc9a7f614dd14d103c0cacbfe"~~   # its pin, struck 2026-12-01 by the F250 fold below
#: ~~UNFOLDED_CL_BASELINE = 122~~   # struck 2026-12-01 by the F236 / CL-1004 + CL-1012 fold below; was: 2026-12-01 by the F250 / CL-926 + CL-940 + CL-1008 fold (A1, ledger addendum 1463; left since the pin 392360f: CL-926, CL-940, CL-1008; arrived: CL-1009) MEASURED with tools/ratchet_pin.py at vault 18d91c5
#: ~~UNFOLDED_CL_VAULT = "18d91c5a277749c70a7631a2658cf6f1b56497e3"~~   # its pin, struck 2026-12-01 by the F236 fold below
#: ~~UNFOLDED_CL_BASELINE = 123   # 2026-12-01 by the F236 / CL-1004 + CL-1012 fold (A6, ledger addendum 1467; left since the pin 18d91c5: CL-1004 (CL-1012 arrived and folded); arrived: CL-1010, CL-1011) MEASURED with tools/ratchet_pin.py at vault 16bbdfb~~   # struck 2026-12-01 by the F45 / CL-1013 fold below
#: ~~UNFOLDED_CL_VAULT = "16bbdfb4e9891f723894a75b8b952a54ad9fc673"~~   # its pin, struck 2026-12-01 by the F45 fold below
#: ~~UNFOLDED_CL_BASELINE = 123   # 2026-12-01 by the F45 / CL-1013 fold (A10, ledger addendum 1468; CL-1013 arrived and folded, so nothing left or arrived since the pin 16bbdfb) MEASURED with tools/ratchet_pin.py at vault e350fbc~~   # struck 2026-12-01 by the F20 / CL-1011 fold below
#: ~~UNFOLDED_CL_VAULT = "e350fbc5406de8bed103a5f3529838aebd76dc5f"~~   # its pin, struck 2026-12-01 by the F20 fold below
#: ~~UNFOLDED_CL_BASELINE = 124   # 2026-12-01 by the F20 / CL-1011 fold (A8, ledger addendum 1466; left since the pin e350fbc: CL-1011; arrived: CL-1014, CL-1015) MEASURED with tools/ratchet_pin.py at vault 627abab~~   # struck 2026-12-01 by the F22 / CL-1010 fold below
#: ~~UNFOLDED_CL_VAULT = "627abab94b1bd6f567044dbaa3ecd3a0b15f0abb"~~   # its pin, struck 2026-12-01 by the F22 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-01 by the F03 fold below; was: 2026-12-01 by the F22 / CL-1010 fold (A5, ledger addendum 1472; left since the pin 627abab: CL-1010; arrived: CL-1016, CL-1017, CL-1018) MEASURED with tools/ratchet_pin.py at vault 3eb8bf1
#: ~~UNFOLDED_CL_VAULT = "3eb8bf1a009419585f35550aae78f3bd866c6c59"~~   # its pin, struck 2026-12-01 by the F03 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-01 by the F184 / CL-978 fold below; was: 2026-12-01 by the F03 / CL-962 + CL-997 fold (A1, ledger addenda 1471 and 1476; left since the pin 3eb8bf1: CL-962, CL-997; arrived: none) MEASURED with tools/ratchet_pin.py at vault 6779222
#: ~~UNFOLDED_CL_VAULT = "67792225ca67d0cea95bea428f734b7905b19306"~~   # its pin, struck 2026-12-01 by the F184 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-01 by the F239 / CL-998 fold below; was: 2026-12-01 by the F184 / CL-978 fold (A6, ledger addendum 1477; left since the pin 6779222: CL-978; arrived: CL-1019) MEASURED with tools/ratchet_pin.py at vault a195052
#: ~~UNFOLDED_CL_VAULT = "a19505275edc9ab8658d88e6298c351c2aa13c52"~~   # its pin, struck 2026-12-01 by the F239 / CL-998 fold below
#: ~~UNFOLDED_CL_BASELINE = 123   # 2026-12-01 by the F239 / CL-998 fold (A3, ledger addendum 1470; left since the pin a195052: CL-998; arrived: none) MEASURED with tools/ratchet_pin.py at vault 657ac0c~~   # struck 2026-12-01 by the F265 / CL-1001 + CL-1019 fold below
#: ~~UNFOLDED_CL_VAULT = "657ac0c7f1addef9e3166bab0621b6dc123768dc"~~   # its pin, struck 2026-12-01 by the F265 fold below
#: ~~UNFOLDED_CL_BASELINE = 121   # 2026-12-01 by the F265 / CL-1001 + CL-1019 fold (A2, ledger addenda 1483 and 1485; left since the pin 657ac0c: CL-1001, CL-1019; arrived: none) MEASURED with tools/ratchet_pin.py at vault 657ac0c~~   # struck 2026-12-01 by the F20 / CL-993 + CL-1018 fold below
#: ~~UNFOLDED_CL_VAULT = "657ac0c7f1addef9e3166bab0621b6dc123768dc"~~   # its pin, struck 2026-12-01 by the F20 fold below
#: ~~UNFOLDED_CL_BASELINE = 120~~   # struck 2026-12-02 by the F70 / CL-784 + CL-816 fold below; was: 2026-12-01 by the F20 / CL-993 + CL-1018 fold (A8, ledger addendum 1487; left since the pin 657ac0c: CL-993, CL-1018; arrived: CL-1020) MEASURED with tools/ratchet_pin.py at vault 7fa3282
#: ~~UNFOLDED_CL_VAULT = "7fa3282dbd792647709ad8acb1b24fd06e37607b"~~   # its pin, struck 2026-12-02 by the F70 / CL-784 + CL-816 fold below
#: ~~UNFOLDED_CL_BASELINE = 127~~   # struck 2026-12-02 by the F153 + F20 / CL-964 + CL-1028 fold below; was: 2026-12-02 by the F70 / CL-784 + CL-816 fold (A3, ledger addendum 1498; left since the pin 7fa3282: CL-784, CL-816; arrived: CL-1021..CL-1029) MEASURED with tools/ratchet_pin.py at vault 606b995
#: ~~UNFOLDED_CL_VAULT = "606b9955662b59a8dc2f310ee2ff4f0f69dd9365"~~   # its pin, struck 2026-12-02 by the F153 + F20 fold below
#: ~~UNFOLDED_CL_BASELINE = 127~~   # struck 2026-12-02 by the F233 / CL-987 fold below; was: 2026-12-02 by the F153 + F20 / CL-964 + CL-1028 fold (A8, ledger addenda 1497 and 1503; left since the pin 606b995: CL-964, CL-1028; arrived: CL-1030, CL-1031) MEASURED with tools/ratchet_pin.py at vault 2e076a8
#: ~~UNFOLDED_CL_VAULT = "2e076a8df144a756419bdbc15a18baa78a0a64f9"~~   # its pin, struck 2026-12-02 by the F233 / CL-987 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-02 by the F233 / CL-1015 fold below; was: 2026-12-02 by the F233 / CL-987 fold (A5, ledger addendum 1500; left since the pin 2e076a8: CL-987; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3d8e68f
#: ~~UNFOLDED_CL_VAULT = "3d8e68f0a02ace925b1e61704fa4ca11419d90c0"~~   # its pin, struck 2026-12-02 by the F233 / CL-1015 fold below
#: ~~UNFOLDED_CL_BASELINE = 128~~   # struck 2026-12-02 by the F53 / CL-828 fold below; was: 2026-12-02 by the F233 / CL-1015 fold (A5, ledger addendum 1513; left since the pin 3d8e68f: CL-1015; arrived: CL-1032, CL-1033, CL-1034) MEASURED with tools/ratchet_pin.py at vault 369be44
#: ~~UNFOLDED_CL_VAULT = "369be44c328d4cc2335179fbadea9cfd29927417"~~   # its pin, struck 2026-12-02 by the F53 fold below
#: ~~UNFOLDED_CL_BASELINE = 127   # 2026-12-02 by the F53 / CL-828 fold (A8, ledger addendum 1515; left since the pin 369be44: CL-828; arrived: none) MEASURED with tools/ratchet_pin.py at vault b0b8e19~~
#: ~~UNFOLDED_CL_VAULT = "b0b8e1984f67f6e2053dca5ca5dac79af43797f4"~~   # its pin, struck 2026-12-02 by the F130 / CL-516 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-02 by the F245 / CL-914 fold below; was: 2026-12-02 by the F130 / CL-516 fold (A4, ledger addendum 1519; left since the pin b0b8e19: CL-516; arrived: none) MEASURED with tools/ratchet_pin.py at vault d002a23
#: ~~UNFOLDED_CL_VAULT = "d002a236a2fccb9572eccb844ff7bc21924b42de"~~   # its pin, struck 2026-12-02 by the F245 / CL-914 fold below
#: ~~UNFOLDED_CL_BASELINE = 128~~   # struck 2026-12-02 by the F22 / CL-1037 fold below; was: 2026-12-02 by the F245 / CL-914 fold (A8, ledger addendum 1525; left since the pin d002a23: CL-914; arrived: CL-1035, CL-1036, CL-1037) MEASURED with tools/ratchet_pin.py at vault 6c41cdc
#: ~~UNFOLDED_CL_VAULT = "6c41cdc9b8038dfd10478fdcaca6578e349cb470"~~   # its pin, struck 2026-12-02 by the F22 / CL-1037 fold below
#: ~~UNFOLDED_CL_BASELINE = 127~~   # struck 2026-12-02 by the F266 / CL-994 fold below; was: 2026-12-02 by the F22 / CL-1037 fold (A5, ledger addendum 1530; left since the pin 6c41cdc: CL-1037; arrived: none) MEASURED with tools/ratchet_pin.py at vault 171804f
#: ~~UNFOLDED_CL_VAULT = "171804fc32ad07c7b2668a951584ff478451849b"~~   # its pin, struck 2026-12-02 by the F266 / CL-994 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-02 by the F123 / CL-467 + CL-588 fold below; was: 2026-12-02 by the F266 / CL-994 fold (A3, ledger addendum 1529; left since the pin 171804f: CL-994; arrived: none) MEASURED with tools/ratchet_pin.py at vault 171804f
#: ~~UNFOLDED_CL_VAULT = "171804fc32ad07c7b2668a951584ff478451849b"~~   # its pin, struck 2026-12-02 by the F123 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-02 by the F142 / CL-996 fold below; was: 2026-12-02 by the F123 / CL-467 + CL-588 fold (A2, ledger addendum 1520; left since the pin 171804f: CL-467, CL-588; arrived: none) MEASURED with tools/ratchet_pin.py at vault e4409f6
#: ~~UNFOLDED_CL_VAULT = "e4409f6d369864450c5825d1328875f4b4dc656b"~~   # its pin, struck 2026-12-02 by the F142 / CL-996 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-02 by the F160 / CL-1035 fold below; was: 2026-12-02 by the F142 / CL-996 fold (A3, ledger addendum 1543; left since the pin e4409f6: CL-996; arrived: CL-1038) MEASURED with tools/ratchet_pin.py at vault 47bfc2e
#: ~~UNFOLDED_CL_VAULT = "47bfc2eaae2224150f01e4f802b8c0935b927a39"~~   # its pin, struck 2026-12-02 by the F160 / CL-1035 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-02 by the F160 / CL-1025 fold below; was: 2026-12-02 by the F160 / CL-1035 fold (A5, ledger addendum 1552; left since the pin 47bfc2e: CL-1035; arrived: CL-1039, CL-1040, CL-1041) MEASURED with tools/ratchet_pin.py at vault 822173e
#: ~~UNFOLDED_CL_VAULT = "822173e2406a7bdadd335f21d720aa53bda13719"~~   # its pin, struck 2026-12-02 by the F160 / CL-1025 fold below
#: ~~UNFOLDED_CL_BASELINE = 125~~   # struck 2026-12-03 by the F160 / CL-1046 fold below; was: 2026-12-02 by the F160 / CL-1025 fold (A5, ledger addendum 1553; left since the pin 822173e: CL-1025; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5af3806
#: ~~UNFOLDED_CL_VAULT = "5af380640e0199d8a033c0c56f60d7e9c2da8f3b"~~   # its pin, struck 2026-12-03 by the F160 / CL-1046 fold below
#: ~~UNFOLDED_CL_BASELINE = 131~~   # struck 2026-12-03 by the F203 fold below; was: 2026-12-03 by the F160 / CL-1046 fold (A5, ledger addendum 1561; left since the pin 5af3806: none, CL-1046 arrived and left; arrived: CL-1042, CL-1043, CL-1044, CL-1045, CL-1047, CL-1049) MEASURED with tools/ratchet_pin.py at vault 73ca393
#: ~~UNFOLDED_CL_VAULT = "73ca3932b321ea4feb897e9033b43bdc8e8fa23d"~~   # its pin, struck 2026-12-03 by the F203 fold below
#: ~~UNFOLDED_CL_BASELINE = 124~~   # struck 2026-12-03 by the F218 / CL-875 fold below; was: 2026-12-03 by the F203 fold (A2, ledger addendum 1564; left since the pin 73ca393: CL-790, CL-791, CL-792, CL-793, CL-794, CL-795, CL-1047; arrived: none) MEASURED with tools/ratchet_pin.py at vault 16a9a8c
#: ~~UNFOLDED_CL_VAULT = "16a9a8c7bf9e5306a0e45bc3243e41f7f64eeb42"~~   # its pin, struck 2026-12-03 by the F218 / CL-875 fold below
#: ~~UNFOLDED_CL_BASELINE = 126~~   # struck 2026-12-03 by the F38 / CL-1052 fold below; was: 2026-12-03 by the F218 / CL-875 fold (A11, ledger addendum 1568; left since the pin 16a9a8c: CL-875; arrived: CL-1050, CL-1051, CL-1052) MEASURED with tools/ratchet_pin.py at vault 86c4d6c
#: ~~UNFOLDED_CL_VAULT = "86c4d6c2fe90235253ab527b550ccd9f54b4533f"~~   # its pin, struck 2026-12-03 by the F38 / CL-1052 fold below
#: ~~UNFOLDED_CL_BASELINE = 125~~   # struck 2026-12-03 by the F32 / CL-973 fold below; was: 2026-12-03 by the F38 / CL-1052 fold (A2, ledger addendum 1569; left since the pin 86c4d6c: CL-1052; arrived: none) MEASURED with tools/ratchet_pin.py at vault 3b1774f
#: ~~UNFOLDED_CL_VAULT = "3b1774f84b9e2377219b6a811ac23bcf19b7158c"~~   # its pin, struck 2026-12-03 by the F32 / CL-973 fold below
#: ~~UNFOLDED_CL_BASELINE = 125~~   # struck 2026-12-03 by the F22 / CL-1040, CL-1050 fold below; was: 2026-12-03 by the F32 / CL-973 fold (A3, ledger addendum 1573; left since the pin 3b1774f: CL-973; arrived: CL-1053) MEASURED with tools/ratchet_pin.py at vault c0e49d0
#: ~~UNFOLDED_CL_VAULT = "c0e49d0f5909cbeb6c2a58fe20fe04bd5cc0a570"~~   # its pin, struck 2026-12-03 by the F22 / CL-1040, CL-1050 fold below
#: ~~UNFOLDED_CL_BASELINE = 123~~   # struck 2026-12-03 by the F38 / CL-1053 fold below; was: 2026-12-03 by the F22 / CL-1040, CL-1050 fold (A5, ledger addendum 1574; left since the pin c0e49d0: CL-1040, CL-1050; arrived: none) MEASURED with tools/ratchet_pin.py at vault 5da8686
#: ~~UNFOLDED_CL_VAULT = "5da8686f344efc7b06f1bd1d0d35856f5b3ed4eb"~~   # its pin, struck 2026-12-03 by the F38 / CL-1053 fold below
#: ~~UNFOLDED_CL_BASELINE = 122~~   # struck 2026-12-03 by the F249 / CL-1042 fold below; was: 2026-12-03 by the F38 / CL-1053 fold (A2, ledger addendum 1575; left since the pin 5da8686: CL-1053; arrived: none) MEASURED with tools/ratchet_pin.py at vault baf0980
#: ~~UNFOLDED_CL_VAULT = "baf09801a604f1876ce19838826c3e333c0b6b2a"~~   # its pin, struck 2026-12-03 by the F249 / CL-1042 fold below
#: ~~UNFOLDED_CL_BASELINE = 121~~   # struck 2026-12-03 by the F252 / CL-935 fold below; was: 2026-12-03 by the F249 / CL-1042 fold (A6, ledger addendum 1579; left since the pin baf0980: CL-1042; arrived: none) MEASURED with tools/ratchet_pin.py at vault 372a263
#: ~~UNFOLDED_CL_VAULT = "372a26302ee494849acf4f9a2f8ac789b008fe63"~~   # its pin, struck 2026-12-03 by the F252 / CL-935 fold below
#: ~~UNFOLDED_CL_BASELINE = 123~~   # struck 2026-12-03 by the F211 / CL-780 fold below; was: 2026-12-03 by the F252 / CL-935 fold (A2, ledger addendum 1582; left since the pin 372a263: CL-935; arrived: CL-1054, CL-1055, CL-1056) MEASURED with tools/ratchet_pin.py at vault c0a6a24
#: ~~UNFOLDED_CL_VAULT = "c0a6a2463e48fa72c643af7e1cb7a73174c8f396"~~   # its pin, struck 2026-12-03 by the F211 / CL-780 fold below
#: ~~UNFOLDED_CL_BASELINE = 122~~   # struck 2026-12-04 by the F249 / CL-1060 fold below; was: 2026-12-03 by the F211 / CL-780 fold (A6, ledger addendum 1584; left since the pin c0a6a24: CL-780; arrived: none) MEASURED with tools/ratchet_pin.py at vault 4b569ca
#: ~~UNFOLDED_CL_VAULT = "4b569cad124c3189a5e245269866d39fecc61ed1"~~   # its pin, struck 2026-12-04 by the F249 / CL-1060 fold below
#: ~~UNFOLDED_CL_BASELINE = 129~~   # struck 2026-12-04 by the F120 / CL-1056 fold below; was: 2026-12-04 by the F249 / CL-1060 fold (A6, ledger addendum 1607; left since the pin 4b569ca: CL-1060; arrived: CL-1057, CL-1058, CL-1059, CL-1061, CL-1062, CL-1063, CL-1065) MEASURED with tools/ratchet_pin.py at vault c60e799
#: ~~UNFOLDED_CL_VAULT = "c60e7995a689bd93a5eb93cd02657bc55cff933d"~~   # its pin, struck 2026-12-04 by the F120 / CL-1056 fold below
#: ~~UNFOLDED_CL_BASELINE = 128~~   # struck 2026-12-04 by the F176 / CL-1057 fold below; was: 2026-12-04 by the F120 / CL-1056 fold (A6, ledger addendum 1608; left since the pin c60e799: CL-1056; arrived: none) MEASURED with tools/ratchet_pin.py at vault a49b95c
#: ~~UNFOLDED_CL_VAULT = "a49b95c5abd87a4c740813f7ae724473655e5786"~~   # its pin, struck 2026-12-04 by the F176 / CL-1057 fold below
#: ~~UNFOLDED_CL_BASELINE = 128~~   # struck 2026-12-04 by the F16 / CL-1058 fold below; was: 2026-12-04 by the F176 / CL-1057 fold (A3, ledger addendum 1610; left since the pin a49b95c: CL-1057; arrived: CL-1066) MEASURED with tools/ratchet_pin.py at vault 48753d1
#: ~~UNFOLDED_CL_VAULT = "48753d1ade0936850be903d4bc0d6945aba82b66"~~   # its pin, struck 2026-12-04 by the F16 / CL-1058 fold below
#: ~~UNFOLDED_CL_BASELINE = 129~~   # struck 2026-12-04 by the F20 / CL-1068 fold below; was: 2026-12-04 by the F16 / CL-1058 fold (A2, ledger addendum 1604; left since the pin 48753d1: CL-1058; arrived: CL-1067, CL-1068) MEASURED with tools/ratchet_pin.py at vault 7a586a0
#: ~~UNFOLDED_CL_VAULT = "7a586a0511f2bfbd00c3958a0625afbce6b7e2d5"~~   # its pin, struck 2026-12-04 by the F20 / CL-1068 fold below
#: ~~UNFOLDED_CL_BASELINE = 128~~   # struck 2026-12-04 by the F260 / CL-955, CL-965, CL-1067 fold below; was: 2026-12-04 by the F20 / CL-1068 fold (A8, ledger addendum 1616; left since the pin 7a586a0: CL-1068; arrived: none) MEASURED with tools/ratchet_pin.py at vault fe3cc22
#: ~~UNFOLDED_CL_VAULT = "fe3cc223f7be323a6b587378aa222f6fea7f6967"~~   # its pin, struck 2026-12-04 by the F260 fold below
#: ~~UNFOLDED_CL_BASELINE = 125~~   # struck 2026-12-04 by the F03 / F25 / F57 fold below; was: 2026-12-04 by the F260 / CL-955, CL-965, CL-1067 fold (A5, ledger addendum 1617; left since the pin fe3cc22: CL-955, CL-965, CL-1067; arrived: none) MEASURED with tools/ratchet_pin.py at vault d3980c9
#: ~~UNFOLDED_CL_VAULT = "d3980c9720c1d1c7eeb36042b1b6c584f4c7dd45"~~   # its pin, struck 2026-12-04 by the F03 / F25 / F57 fold below
#: ~~UNFOLDED_CL_BASELINE = 123~~   # struck 2026-12-04 by the F192 / CL-1069 fold below; was: 2026-12-04 by the F03 / F25 / F57 fold of CL-1026, CL-918, CL-1032, CL-813 (A1; left since the pin d3980c9: CL-813, CL-918, CL-1026, CL-1032; arrived: CL-1069, CL-1071) MEASURED with tools/ratchet_pin.py at vault 27f50e8
#: ~~UNFOLDED_CL_VAULT = "27f50e8ab7708305f76dbb72592c335285a2caf4"~~   # its pin, struck 2026-12-04 by the F192 fold below
#: ~~UNFOLDED_CL_BASELINE = 137~~   # struck 2026-12-10 by the F272 / CL-1083 fold below; was: 2026-12-04 by the F192 / CL-1069 fold
#: ~~UNFOLDED_CL_BASELINE = 136~~   # struck 2026-12-11 by the F08 / CL-1064, CL-1394 fold below; was: 2026-12-10 by the F272 / CL-1083 fold (A15, ledger addendum 1670; left since the pin 906d964: CL-1083; arrived: none) MEASURED with tools/ratchet_pin.py at vault 906d964
#: (the struck line's tail, kept whole:)  2026-12-04 by the F192 / CL-1069 fold (A5, ledger addendum 1638; left since the pin 27f50e8: CL-1069; arrived: CL-1064, CL-1070, CL-1072 to CL-1084) MEASURED with tools/ratchet_pin.py at vault 906d964
#: Dated note, 2026-12-11 (CL-1430, F140, session A14): the tail line above is the struck "137" line's, written by the F272 fold (7c9b94c9) BETWEEN the live pair below, which made fold_apply.apply_pin refuse every automatic fold. Moved here unchanged; the pair below is again two adjacent lines, and test_the_ratchet_pair_is_the_shape_the_fold_applier_writes holds it so.
#: ~~UNFOLDED_CL_BASELINE = 135~~   # struck 2026-12-11 by the F272 / CL-1043, CL-1438 fold below; was: 2026-12-11 by the F08 / CL-1064, CL-1394 fold (A8, ledger ad
#: (the struck line's tail, kept whole:)  2026-12-11 by the F08 / CL-1064, CL-1394 fold (A8, ledger addendum 1685; left since the pin 906d964: CL-1064; arrived: none; CL-1394 is not in the pinned index) MEASURED with tools/ratchet_pin.py at vault 906d964
#: ~~UNFOLDED_CL_BASELINE = 134~~   # struck 2026-12-18 by the F174 / CL-695 fold below; was: 2026-12-11 by the F272 / CL-1043, CL-1438 fold (A1, ledger a ...
#: (the struck line's tail, kept whole:)  2026-12-11 by the F272 / CL-1043, CL-1438 fold (A1, ledger addendum 1748; left since the pin 906d964: CL-1043; arrived: none; CL-1438 and CL-1449 are not in the pinned index) MEASURED with tools/ratchet_pin.py at vault 906d964
UNFOLDED_CL_BASELINE = 133   # 2026-12-18 by the F174 / CL-695 fold (A12, ledger addendum 1777; left since the pin 906d964: CL-695; arrived: none) MEASURED with tools/ratchet_pin.py at vault 906d964
UNFOLDED_CL_VAULT = "906d964dcb8da770550e83822288cbb11733dd5e"
#: CL-266 (session prod-f77, addendum 730). MEASURED, not reasoned: the vault at
#: 0e0adcf plus CL-266's Status cell, HEAD 724987f's dispositions plus "266",
#: `build_index()` twice, identical: 266 active / 51 without at HEAD, 266 / 50 with mine.
#: The -1 is CL-266 alone.
#: F77 follow-up (session prod-f77, addendum 726). MEASURED, not reasoned: the vault at
#: 954215c plus this act's CL-266 row and L65 cell, HEAD b5d0aa3's dispositions,
#: `build_index()` twice, identical: 265 active / 52 without at HEAD, 266 / 53 with mine.
#: The +1 is CL-266 alone; no other session's row is counted.
#: F77 / CL-248 (session prod-f77, addendum 712, L65 CR-BREADTH-RECORD-SCHEDULED)
#: MEASURED, not reasoned: the vault at 3a92c34 plus this fold's L65, CL-248's
#: Status cell and CL-259 (logged through the door by this fold, OPEN in F13),
#: HEAD c6f6fcb's dispositions plus "248", with `build_index()` and this file's
#: `_cl` filter, twice, identical: **253 active, 199 disposed, 54 without**
#: (max id 260); without the "248" disposition 55. This fold's -1 and CL-259's
#: +1 cancel, so the literal above is LEFT ALONE.
#: F50 / CL-199 (session -a1, addendum 678) MEASURED, not reasoned. First, on
#: the shared tree before the "199" disposition: **197 active, 136 disposed,
#: 61 without** (max id 201); after it and after CL-202 was logged through the
#: door by the same fold (cluster F64-RCL16-RETURN-UNITS): **198 active, 137
#: disposed, 61 without** (max id 202) — this fold's -1 and its own +1 cancel.
#: Re-measured on 6e4fb02 plus this fold, twice, identical: **201 active, 148
#: disposed, 53 without** (max id 205) — EQUAL to the literal above; without
#: the "199" disposition 54. The literal's 53 (F35, b7a2952) was measured on the
#: shared tree while this fold's "199" sat there uncommitted, so it already
#: banks this fold's -1, and the literal is LEFT ALONE.
#: F20 MEASURED, not reasoned (2026-10-09, twice, identical, after the "163"
#: and "170" dispositions landed): `build_index()` reads **166 active CL
#: issuances, 107 disposed, 59 not**, max id 170. F20's -2 ("163", L14
#: CR-CHECK-CAN-ANSWER; "170", I09 HC-READ-ATTEST) and its +2 (CL-169, logged
#: into F50, OPEN; CL-170, logged and fixed here) CANCEL, so 59 HOLDS and is
#: LEFT ALONE; nothing banked.
#: F52 MEASURED, not reasoned (2026-10-08, session -40, twice, identical):
#: `build_index()` reads **163 active CL issuances, 103 disposed, 60 not**,
#: max id 167, with "153" disposed and CL-167 undeclared. F52's -1 ("153",
#: L35 CR-EXECUTOR-WRITES) and its +1 (CL-167, logged through the door,
#: OPEN, ruling YES) CANCEL, so 60 HOLDS and is LEFT ALONE; nothing banked.
#: MEASURED, not reasoned (2026-10-08, the rulings-sitting session): with "166"
#: in CL_DISPOSITION, test_a_planted_undone_fold_is_caught read 67 after
#: un-folding one row, so the unplanted count is 66. -1 is CL-166's alone.
#: ~~UNFOLDED_CL_BASELINE = 67~~   # LOWERED 2026-10-08 by the F48 fold (CL-148, L10) — and F50's "150" and "162", see above.
#: MEASURED with `build_index()` and this file's own `_cl` filter twice in
#: succession after the "151" disposition landed, runs identical: **160 active
#: CL issuances, 88 carrying a disposition and 72 without**, max id 164, "151"
#: absent from the undeclared set. The -1 is exactly this fold's own row: since
#: the 73 below was measured, CL-164 was logged (+1) and one other session's
#: disposition landed (-1), which cancel, and neither is banked here.
#: ~~UNFOLDED_CL_BASELINE = 73~~   # RAISED 2026-10-08 by CL-162 and CL-163, logged
#: through the door by the CL-150 diagnosis session (addendum 651's wiring).
#: MEASURED with `build_index()` and this file's own `_cl` filter twice in
#: succession immediately after the door issued both, runs identical: **159
#: active CL issuances, 86 carrying a disposition and 73 without**, and both
#: "162" and "163" present in the undeclared set. The +2 is exactly this
#: session's own two rows and banks no other session's work: the 71 above was
#: set by CL-161 and the count read 71 when this session's first draft ran,
#: before either of its own ids existed. Neither row is folded — CL-162 (the
#: pre-T-R14 retire route in `forward_feedback.attribute`, cluster F50) and
#: CL-163 (component 41's check, GREEN on all 46 runs, cluster F20) are both
#: OPEN with no disposition, which is why they RAISE rather than cancel.
#: MEASURED with `build_index()` and this file's own `_cl` filter twice
#: immediately after the door issued CL-161, both runs identical: **157 active
#: CL issuances, 86 carrying a disposition and 71 without**, max id 161.
#: CL-161 is the ONE id that entered and nothing was folded or un-folded by
#: that act, so this is strictly +1 on f2's 70 and banks none of its work.
#: **WHAT CL-161 IS, because it bears on this file more than on most.** Five
#: fault rows carry a BARE PIPE inside a cell — `CL-15` (13 pipes, the span
#: `\|ρ₁\|`), `CL-28` (12), `CL-76` (15), `CL-77` (15), `CL-107` (14) — against
#: a fault-log header of 11, and `MISSHAPED_ROWS` declares only three of the
#: five. That is what lets a column-normalising tool compute a 15-wide table
#: and re-render the whole register, twice on 2026-10-08 (CL-146). The half
#: worth carrying here: the tool reads the bare pipe as a boundary and pads
#: AROUND it, so a whitespace-collapsed row comparison — the natural check
#: after a re-render, and the one two sessions reached for — reports no
#: content lost on a file whose cell text HAS changed. Found by this fold
#: measuring the pipe counts; the content-damage half was found by session
#: -10 diffing its own repair against HEAD rather than trusting that the file
#: parsed. Logged, not fixed: escaping the pipes edits rows the list exists to
#: declare unsafe to edit, which is circular, so the remedy wants its own
#: ruling.
#: MEASURED with `build_index()` and this file's own `_cl` filter with the
#: "144" disposition in place and every other session's rows as they stood on
#: disk: **156 active CL issuances, 86 carrying a disposition and 70
#: without**, max id 160. CL-144 is the one id that left; F44 logged no fault.
#: ~~UNFOLDED_CL_BASELINE = 71~~   # RAISED 2026-10-08 by CL-160, logged through the door by the L31 / F43 fold
#: MEASURED with `build_index()` and this file's own `_cl` filter immediately
#: after the door issued CL-160, with every other session's rows as they stood
#: on disk: **156 active CL issuances, 85 carrying a disposition and 71
#: without**, max id 160. CL-160 is the ONE id that entered and nothing was
#: folded or un-folded by that act, so this is strictly +1 on the L32
#: session's 70 and banks none of its work: its own -2 for CL-140 and CL-141
#: stands below, measured and untouched.
#: **WHAT CL-160 IS, because it bears on this file.** `done_index` verified
#: F43's own BUILT claim against commit `346b10c` — another session's
#: three-hour-old WIP commit which contains none of the work — because the
#: rule asks whether a commit TOUCHED a file the claim names, never whether
#: it contains the claim. Found by this fold checking its own row had landed,
#: and its own act to log rather than to fix (R3: a CHECK repair is never
#: taken with a build).
#: ~~UNFOLDED_CL_BASELINE = 70~~   # LOWERED 2026-10-08 by the L32 / F01-remainder fold (CL-140 and CL-141, addendum 649). MEASURED with `build_index()` twice after the two dispositions landed, both runs identical: 155 active CL issuances, 85 with a disposition, 70 without. The -2 is exactly this fold's own two rows and banks no other session's work: the 72 above was set by F43 and the count had been 64 when this session logged CL-150 at ~14:40, before CL-151..CL-159 were logged by three other sessions.
#: MEASURED with `build_index()` and this file's own `_cl` filter with the
#: "142" disposition in place and every other session's rows as they stood on
#: disk: **155 active CL issuances, 83 carrying a disposition and 72 without**,
#: max id 159. CL-142 is the one id that left.
#: **THIS SESSION'S NET IS +1 AND THE LITERAL MOVED BY MORE THAN THAT,
#: BECAUSE IT WAS NOT ITS ONLY MOVER.** F43 logged two faults through the door
#: (CL-146, the register re-rendered by a markdown table formatter; CL-147,
#: the held book's loader keyed on the registry instrument) and folded one
#: (CL-142), so +2 -1. Everything else between this figure and the struck 73
#: is other sessions' rows landing: the literal read 63 when this session
#: started, and 64, 65 and 73 within the same afternoon as four other
#: sessions logged through the door. Measured at THIS commit moment rather
#: than derived, which is the only way this literal survives four concurrent
#: folds — a count read before another session's write is a lost update, and
#: that broke these two literals twice on 2026-10-06.
#: ~~UNFOLDED_CL_BASELINE = 73~~   # RAISED 2026-10-08 by CL-152..CL-159, logged through the door by the rulings sitting
#: MEASURED by this file's own `test_the_unfolded_fault_set_may_only_shrink`
#: right after the door issued CL-159: *"73 fault ids have no disposition
#: against a baseline of 65"* — exactly the eight this act logged (CL-152 cost
#: drift F10, CL-153 executor F52, CL-154 milestone unscored F53, CL-155
#: addendum 535 twice F21, CL-156 fx test F22, CL-157 opportunity stage F54,
#: CL-158 work-order duplicates F55, CL-159 fold status F27), folding none.
#: ~~UNFOLDED_CL_BASELINE = 65~~   # RAISED 2026-10-08 by CL-151, logged through the door by the F40 fold (cluster F51)
#: MEASURED with `build_index()` and this file's own `_cl` filter right after
#: the door issued CL-151, every session's dispositions on disk: 147 active CL
#: issuances, 82 disposed, 65 undeclared, max 151. F40's own CL-149 and its
#: "137" fold cancel (see the comment under "137" below); CL-151 — the register
#: order tool rewriting every line ending — is the +1, and it is this fold's.
#: ~~UNFOLDED_CL_BASELINE = 64~~   # RAISED 2026-10-08 by CL-146 and CL-147, logged through the door (F43)
#: MEASURED with `build_index()` and this file's own `_cl` filter, every
#: session's dispositions as they stood on disk, right after the door issued
#: both ids in one sitting: **143 active CL issuances, 79 carrying a
#: disposition and 64 without**, max id 147. The F43 session logged TWO
#: faults and folded none of them YET — CL-146 (an external markdown table
#: formatter re-rendered the whole register at 14:11:03, content intact and
#: shape destroyed; new cluster F46) and CL-147 (the held book's loader keyed
#: on the registry instrument while `t0_parity.SERIES_SPEC` declares another
#: symbol, so g4's book is 3 members of 15 admitted; new cluster F47). Its
#: net contribution is therefore **+2 at this moment and will be +1** once
#: CL-142's disposition lands in the same session.
#: **THE ARITHMETIC IS +2 AND THE LITERAL MOVED BY ONLY +1, DELIBERATELY:**
#: session -29's "139" disposition landed on disk between the 63 being
#: written and this measurement, which is -1, and 63 + 2 - 1 = 64. Not
#: derived — -29 measured 143/79/64 independently and the two agree. Taken
#: by this session rather than by -29 because the RED was this act's to
#: cause and so is its to clear; -29 holds the literal untouched by
#: agreement in session.
#: ~~UNFOLDED_CL_BASELINE = 63~~   # RAISED 2026-10-08 by CL-145, logged through the door (F45)
#: MEASURED with `build_index()` and this file's own `_cl` filter, every
#: session's dispositions as they stood on disk, right after the door issued
#: CL-145 (the citation gate reading a tracked `artifacts/` script as missing;
#: diagnosed by -10, logged by the F41 session): **141 active CL issuances,
#: 78 carrying a disposition and 63 without.** CL-145 is the one id that
#: entered; nothing was folded by this act.
#: ~~UNFOLDED_CL_BASELINE = 62~~   # LOWERED 2026-10-08 by CL-138's fix (F41, attached to L10)
#: MEASURED with `build_index()` and this file's own `_cl` filter, with the
#: "138" disposition in place and every other session's dispositions as they
#: stood on disk (the F24 fold's CL-144 logged): **140 active CL issuances,
#: 78 carrying a disposition and 62 without.** CL-138 is the one id that
#: left; F41 logged no fault.
#: ~~UNFOLDED_CL_BASELINE = 63~~   # RE-MEASURED 2026-10-08, same act, after CL-144 was logged through the door
#: The F24 fold logged a FOURTH fault after the figure below was set:
#: CL-144 (new cluster F44-LEDGER-CORRECTION-MERGED), found by this
#: act correcting its OWN addendum block and getting it back
#: line-merged. MEASURED with `build_index()` and this file's own
#: `_cl` filter: **140 active CL issuances, 77 carrying a
#: disposition and 63 without.** This fold's net contribution is now +2:
#: two folded (CL-60, CL-99), four logged (CL-139, CL-142, CL-143,
#: CL-144).
#: ~~UNFOLDED_CL_BASELINE = 62~~   # set earlier in the same act, before CL-144
#: MEASURED with `build_index()` and this file's own `_cl` filter, with
#: the "60" and "99" dispositions in place and every other session's
#: rows as they stood on disk: **139 active CL issuances, 77 carrying a
#: disposition and 62 without.** Not derived from the previous value, which
#: read 64 at this moment and had been 65 and 66 within the hour.
#: **THIS FOLD'S OWN CONTRIBUTION IS +1, AND THAT IS ARITHMETIC:** it
#: folded CL-60 and CL-99 (-2) and LOGGED THREE faults through the door
#: (+3) - CL-139 (new cluster F42), CL-142 (new cluster F43) and CL-143
#: (into F05). Any further movement is other sessions' rows landing
#: between that literal being written and this measurement. A count read
#: at the START of a session is already stale; this one was taken
#: immediately before the final suite.
#: ~~UNFOLDED_CL_BASELINE = 64~~   # the figure this act replaced, with its own note above it
#: MEASURED by this file's own planted test with "130" in place and every
#: session's dispositions as they stood on disk (-29's "134" landed): the plant
#: reads 65 = 64 + 1. Session -f2 logged CL-137 (F40) through the door before
#: this, so the F33 act is NET ZERO across its logging and its fold; the
#: literal moves from 65 because -29's 65 already counted CL-137.
#: ~~UNFOLDED_CL_BASELINE = 65~~   # RE-MEASURED 2026-10-08 by the F37 fold (CL-134, attached to L14)
#: MEASURED with `build_index()` and this file's own `_cl` filter at the write
#: moment, with "134" in place and every session's dispositions as they stood on
#: disk: 134 active CL issuances, 69 carrying a disposition and 65 without. The
#: F37 act is NET ZERO on this set - it logged CL-136 (F39) and folded CL-134 -
#: and the literal moves from 64 because CL-137 and CL-138 were logged by peers
#: while CL-133 (F36) and CL-134 left it. `test_a_planted_unfolded_fault_is_caught`
#: asserts EQUALITY, so the literal is the exact count, never a bound.
#: ~~UNFOLDED_CL_BASELINE = 64~~   # LOWERED 2026-10-08 by CL-132's fix (F35, the rulings sitting's route)
#: MEASURED with `build_index()` and this file's own `_cl` filter, with the
#: "132" disposition in place and every other session's dispositions as they
#: stood on disk (CL-134 not yet landed): 131 active CL issuances, 67 carrying
#: a disposition and 64 without; CL-132 is the one id that left it. No fault
#: was logged by this act.
#: ~~UNFOLDED_CL_BASELINE = 65~~   # LOWERED 2026-10-07 by CL-131, built under L24
#: CL-131 (ruled by Hussain in session, "adopt it" - addendum 633) built as
#: addendum 634: the two regime loops' live call stores moved under `data/`
#: where the store-liveness census already looks, and the census was NOT
#: widened to `artifacts/`, which was the alternative he declined.
#: MEASURED at the write moment with `build_index()` through this file's own
#: `_cl`, never derived from the previous value: 131 active CL issuances, 66
#: carrying a disposition and 65 without; CL-131 is the one id that left it.
#: No fault was logged by this act.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 66~~   # the L25 / F27 fold's re-measurement
#: (the ledger stager's travelling report counts headings only) LOGGED, open,
#: in its own cluster F36. MEASURED with `build_index()` with every session's
#: dispositions as they stood on disk: 129 active CL issuances, 65 with a
#: disposition and 64 without. Logging raises this count by design; the
#: FOLDED set below is the ratchet a logged fault leaves alone.
#: RE-MEASURED 2026-10-07 by the L25 / F27 fold and UNCHANGED, for a reason
#: rather than by not looking: F27 LOGGED three faults through the new intake
#: door (CL-130, CL-131, CL-132, all open) and FOLDED one (CL-117), while the
#: L23 / F28 session's dispositions for CL-121 and CL-122 landed in the same
#: window: 66 + 3 - 1 - 2 = 66. `build_index()` reports 128 active CL
#: issuances, 62 with a disposition and 66 without. The four WITHDRAWN ids
#: (CL-124..127) are issued to no row, so they are in neither count.
#: CL-21, CL-34, CL-77 and CL-113 folded as `CR-HUNT-BY-SHAPE` (addendum 627).
#: MEASURED, not reasoned, after the dispositions AND the `L22` row landed (the
#: dangling-disposition test needs the row): `build_index()` through this
#: file's own `_cl` reports 125 active CL issuances, 59 with a disposition and
#: 66 without. No fault was logged by this fold.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 70~~   # LOWERED 2026-10-07 by the L24 / F32 fold
#: CL-123 folded as `CR-REGIME-LIFECYCLE`: the two regime loops registered in
#: `daemon_manager.LOOPS`, which is the table the P0 daemon alarm derives from.
#: MEASURED, not reasoned, after the disposition landed: `build_index()`
#: reports 125 active CL issuances, 55 carrying a disposition and 70 without.
#:
#: **EXPECT THIS TO RISE TO 72 WITHIN HOURS, AND IT IS NOT A REGRESSION.** This
#: fold found two faults it deliberately did NOT log itself: a K05 (two
#: differently-defined cross-asset panels under one name, the one the loop
#: reads having no producer in the tree) and a K09 (the store-liveness census
#: is scoped to `data/`, so every store under `artifacts/` — including both
#: regime loops' own call logs — is outside liveness entirely, which is why a
#: loop went silent for 42 days with nothing noticing). They were NOT given
#: hand-picked ids: CL-124..127 are the residue of the ABOLISHED wave-1 block
#: scheme (addendum 614) and the F27 session's intake door issues at max+1
#: inside a lock. Both statements are in this fold's addendum so nothing is
#: lost if the ids land later. When that door issues them the unfolded set
#: grows by two.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 71~~   # LOWERED 2026-10-07 by CL-116's fix (addendum 625)
#: CL-116 attached to `CR-FORWARD-EXPOSURE` (L12), no fault logged by that act.
#: MEASURED, not reasoned: `build_index()` reports 125 active CL issuances,
#: 54 carrying a disposition and 71 without.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 72~~   # LOWERED 2026-10-07 by the L13 / F19 fold
#: (addendum 618): CL-19 folded as `CR-SWEEP-STAGES`, so the unfolded set
#: falls by one and no fault was logged by this act. MEASURED, not reasoned:
#: `build_index()` after the disposition landed reports 125 active CL
#: issuances, 53 carrying a disposition, 72 without. Two findings this
#: cluster recorded belong to other clusters and were deliberately NOT
#: logged as faults here — `tools/id_namespace.py` not declaring the `L`
#: label space, and `main()` resting 20 lines above `HC.structure`'s a
#: priori 200 — so neither moves this count.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 73~~   # RAISED 2026-10-07 by the L14 / F20 fold
#: (addendum 617): CL-20, CL-84, CL-88, CL-90, CL-91 and CL-92 were already
#: counted OUT by the L18 session's measurement above (it read the L14
#: dispositions on disk before this fold landed). This act LOGGED two faults:
#: CL-119 (`_batch_station` GREEN on a file's existence) logged and folded in
#: the same act, so it enters neither side; CL-118 (the re-judge's unseeded
#: spawn ids) logged UNFOLDED — a different mechanism, named on L14, its own
#: act — so the set rises by one. MEASURED, not reasoned: `build_index()`
#: reports 125 active CL issuances, 52 carrying a disposition, 73 without.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 72~~   # LOWERED 2026-10-07 by the L18 / F11 fold
#: (addendum 616). MEASURED by `build_index()` at the moment of writing: 123
#: active CL issuances, 51 with a disposition, 72 without. The arithmetic, so
#: a reader can check it rather than trust it: 80 (L17's measurement below)
#: minus a1's six L14 folds on disk (20, 84, 88, 90, 91, 92) minus F11's three
#: (04, 05, 52) plus F11's one logged fault (CL-123) = 72. a1's CL-118/119 are
#: not yet in the log at this instant; both carry dispositions, so their
#: landing leaves this count unchanged.
#: ~~UNFOLDED_CL_BASELINE = 80~~   # LOWERED 2026-10-07 by the L17 / F18 fold
#: (addendum 614). MEASURED by `build_index()` at the moment of writing, not
#: reasoned: 122 active CL issuances, 80 with no disposition — after L17's two
#: folds (15, 97), L19's six (64, 67, 68, 70, 71, 73) and the logging of
#: CL-120..122 and CL-128/129. Measured on the live tree, so it includes the
#: peers' rows present at that instant; the agreement below (a)-(c) stands.
#: ~~UNFOLDED_CL_BASELINE = 85~~   # RAISED 2026-10-07. **THIS LITERAL IS NOW
#: THRASHING AND THE FIX IS A DECISION, NOT ANOTHER RAISE.** MEASURED at the
#: moment of writing: 119 active CL issuances, 34 folded, 85 unfolded.
#:
#: It went 82 -> 83 -> 84 -> 85 inside one hour, and only ONE of those raises
#: was mine (CL-117). Four sessions are logging faults concurrently against a
#: shared COUNT, so every session that raises it discovers the number has
#: already moved — the lost-update treadmill, on a literal.
#:
#: **THIS WAS PREDICTED AND THE REMEDY IS ALREADY WRITTEN.**
#: `research/R-ORCH-monotonic-ratchet.md` measured exactly this and converted
#: the FOLDED side to a grow-only SET (`FOLDED_CL_IDS`), which cannot lose a
#: concurrent update because containment merges by union. This side was LEFT as
#: a count deliberately, agreed with the `fx` session: its job — catching a
#: fault logged and never clustered — is already done better by
#: `tools/fold_clusters.py --check`, which NAMES the id, and retiring a
#: governance ratchet is Hussain's call rather than engineering's.
#:
#: **That call is now load-bearing.** Three options, and the third is the one
#: the research supports: (a) keep raising it, which costs every session a red
#: suite and a reconciliation; (b) convert it to a grow-only set of UNCLUSTERED
#: ids, which merges but still needs a write per logging; (c) RETIRE it, on the
#: ground that `--check` already answers the same question better and names the
#: id. Until he rules, (a) is what happens, and this comment is the record of
#: what it costs.
#:
#: **CL-128 is NOT mine** — it was logged by another live session (the id
#: blocks the sessions agreed put 125+ outside my range) and I raise the
#: literal only because the count is shared and one number cannot be raised
#: twice. Whoever owns 128 should name it in its own addendum; this comment is
#: not an attribution of it.
#:
#: **CL-117 IS mine**, and the first half of this note is its reason — the
#: fault log has no intake door (nine near-duplicate appliers, no conformance
#: check on a row at write time, unaided cluster assignment). Logged and NOT
#: folded, because the fix is a new tool PLUS a conformance CHECK on a register
#: row and R3 forbids building a check inside another act; it has its own
#: cluster, `F27-FAULT-INTAKE`. MEASURED: `build_index()` reports 117 active CL
#: issuances, 34 carrying a disposition and 83 without. This is the case the
#: note above describes — a logged fault raises this count and leaves the
#: FOLDED set untouched, which is how the two sides tell a logging from an
#: undone fold.
#:
#: **The row it logs was BREAK-TESTED BEFORE IT WAS WRITTEN and two of its
#: three proposed parts were dropped** — one re-opened settled ruling HC-39d
#: (*"the register is never edited by a tool"*), the other reinvented
#: `benchmark.py`'s own MISSED/NOTICED grading. `F27`'s note carries both
#: refusals so the cluster does not rebuild them.
#:
#: The previous occupant, kept because the file is append-only, and it is the
#: `fx`/`f2` session's line rather than mine:
#: ~~UNFOLDED_CL_BASELINE = 82~~   # LOWERED 2026-10-07 by the L12 / F16 fold
#: (addendum 613): CL-08 and CL-63 became `CR-FORWARD-EXPOSURE`, which takes
#: two OUT of this set, and CL-116 (the order-race classifier counting a
#: re-entry after an unfilled cancel as a DOUBLE_SEND — a CHECK repair, so
#: R3 keeps it out of the act that moved its verdict) was logged INTO it.
#: Net 83 - 2 + 1 = 82, MEASURED, not reasoned: `build_index()` reports 116
#: active CL issuances, 34 carrying a disposition and 82 without.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~UNFOLDED_CL_BASELINE = 83~~   # LOWERED 2026-10-06 by the L10 / F21 fold
#: (addendum 612): CL-12, CL-101, CL-103 and CL-111 became `CR-GOV-READINGS`,
#: CL-93 attached to `HC-GOV-INTERVAL` and CL-94 became `CR-INDEPENDENT-
#: READER`, which takes six OUT of this set, and CL-115 (R-ECON-1/2 cited as
#: binding with no ledger entry or verbatim text) was logged INTO it in the
#: same act. Net 88 - 6 + 1 = 83, MEASURED, not reasoned: `build_index()`
#: reports 115 active CL issuances, 32 carrying a disposition and 83 without.
#: CL-115 is logged-not-folded because its fix needs Hussain's verbatim
#: formulation, which no engineering act can supply.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~88~~   # LOWERED 2026-10-06 by the L09 fold (addendum
#: 609): CL-22 and CL-76 both became `CR-SCREEN-CORE`, which takes two OUT of
#: this set, and CL-113 was logged into it in the same act — the screen's
#: trial id is keyed on the SHAPE, so 10 of 16 effects inherit a verdict
#: computed on another rule's positions. Net 89 - 2 + 1 = 88, MEASURED, not
#: reasoned: `build_index()` reports 113 active CL issuances, 25 carrying a
#: disposition and 88 without. CL-113 is logged-not-folded because it repairs
#: the IDENTITY of a look rather than its statistic, and R3 forbids riding a
#: second mechanism along with a build.
#:
#: The note below is the previous occupant of this literal and stays for the
#: reason the file is append-only — the history of a ratchet is how a reader
#: tells a fold from a logging:
#: ~~89~~  # RAISED 2026-10-06 by the LOGGING of CL-111
#: and CL-112 (a determinism check asserting exclusive use of a shared
#: counter), both found while VERIFYING this cluster rather than by
#: reading, and both logged-not-folded because each repairs a CHECK,
#: which is the one thing this count cannot tell from the defect it exists
#: for, as the note above already says: a fault logged and a fold undone
#: both raise it. CL-111 (done_index grading a BUILT claim out of prose) is
#: logged and deliberately NOT folded, because its fix changes a CHECK's
#: grading rule and R3 forbids that in the same act as a build. The FOLDED
#: count below is the ratchet that would have caught an undone fold here,
#: and it did not move.

#: The folded count may only RISE. Raised by a fold, never by a logged fault.
#: THE FOLDED RATCHET, as a GROW-ONLY SET — one id per line, sorted.
#:
#: **Why a set and not a count.** `FOLDED_CL_BASELINE` was a COUNT, and a
#: count has no merge: each session recomputed it from a register the others
#: were writing, so two folds landing together was a lost update. It broke
#: twice on 2026-10-06 — the two tests failing in-suite and passing
#: standalone — and the literal was raised twice in one day by two different
#: sessions. Containment against a grow-only set is monotone and merges by
#: union (Shapiro, Preguiça, Baquero & Zawirski 2011), so the coordination
#: requirement is removed rather than scheduled around. Measured equivalent to
#: a serialised integrator on every channel: `scripts/mc_orchestration.py`,
#: research `research/R-ORCH-monotonic-ratchet.md`, 2.6x on rounds.
#:
#: **ONE ID PER LINE, SORTED** — the `fx` session's condition, raised because
#: monotonic merge semantics do not give you a mergeable FILE: a set written
#: as one long literal still has two sessions editing the SAME LINE.
#:
#: **THAT CONDITION WAS BREAK-TESTED AND ITS STATED FORM IS REFUTED.** Measured
#: with real `git merge-file` three-way merges, 2026-10-06:
#:
#:   count, both sessions raise 26 -> 27 : exit 0, clean -- AND ONE FOLD IS
#:                                         SILENTLY LOST
#:   count, A -> 27 and B -> 28          : exit 1, visible conflict
#:   set, one id per line, two new ids   : exit 1, visible conflict
#:   set, grouped by CLUSTER KEY,
#:        two sessions on different
#:        clusters                       : exit 0, clean, BOTH folds present
#:   set, cluster keys sorting adjacent  : exit 1, visible conflict
#:
#: One id per line does NOT give conflict-free merges, because fault ids are
#: issued in ascending order so every concurrent fold inserts at the SAME
#: place — the end. Sorting guarantees the collision rather than avoiding it.
#:
#: **SO THE REAL ARGUMENT IS NOT "NO CONFLICTS", IT IS "NO SILENT WRONG
#: ANSWER".** The count form's danger was never that it conflicts; it is that
#: two sessions raising it to the same number merge CLEANLY and the register
#: then claims one fold where two happened. The set form either merges
#: correctly or refuses in a way a human must look at. That is the CRDT
#: property surviving to the text layer, and it is the property worth having.
#:
#: **The measured refinement, available and NOT taken here — WITH ITS
#: CAVEAT, because the caveat matters more than the refinement.** Grouping the
#: ids by cluster key merges cleanly (exit 0, both folds present) for two
#: sessions in DIFFERENT clusters, and goes to exit 1 for two whose cluster
#: keys sort ADJACENT — the fifth measured row above. **So it is not "better"
#: unconditionally: it moves the conflict from ALWAYS to SOMETIMES, and never
#: reintroduces a silent loss.** Recorded rather than adopted because changing
#: the shape twice in one act is how a check stops being trustworthy. Whoever
#: takes it should take this sentence with it.
#:
#: **It may only GROW.** Adding the ids your cluster folded is the whole act;
#: nothing is ever removed. A RETIREMENT — a fault row leaving the active set,
#: as CL-89 did — is a tombstone, needs coordination by the CRDT literature's
#: own contrary case, and is a governance act of Hussain's rather than a
#: concurrent engineering write. If one is ever required, it is its own dated
#: ruling and not a line edit here.
FOLDED_CL_IDS = frozenset({
    "577",    # FOLDED_DONE (register row L98 carries the standing work) - the rule programme, its bench and three rules (F142, addendum 1100)
    "576",    # FOLDED_DONE (no register row) - seasonality off FX, on crypto and equities (F142, R-CL576-1, addendum 1100)
    "580",    # FOLDED_DONE (no register row) - a new hand or rebind may not bind the shared tree (F119, addendum 1101)
    "583",    # FOLDED_DONE (no register row) - a close-only hand's carried builder no longer hides a later reporting builder (F144, addendum 1102)
    "591",    # FOLDED_DONE (no register row) - the gate selector reads every import form (F140, addendum 1103)
    "592",    # FOLDED_DONE (no register row) - a close reads a GREEN on an unchanged closure and stops G after T fails (F140, addendum 1103)
    "598",    # FOLDED_DONE (no register row) - a worktree landing writes created paths into the shared tree (F140, addendum 1105)
    "599",    # FOLDED_DONE (no register row) - a finished close reaches the assistant and every red carries its cause (F140, addendum 1105)
    "600",    # FOLDED_DONE (no register row) - verify without tests skips T's static half unless the submit asks (F140, addendum 1106)
    "601",    # FOLDED_DONE (no register row) - red_cause is pure; the close's probe no longer reaches two standing loops (F140, addendum 1108)
    "602",    # FOLDED_DONE (no register row) - a recorded gate row's date has one owner; the CL-554 date plant fires (F140, addendum 1109)
    "606",    # FOLDED_DONE (no register row) - reuse's hidden reds measured on the shipped lookup (F140, addendum 1112)
    "608",    # FOLDED_DONE (no register row) - the close runner restarts onto its own committed code (F140, addendum 1112)
    "609",    # FOLDED_DONE (no register row) - a cause label is refined to the commit that really turned the red (F140, addendum 1112)
    "610",    # FOLDED_DONE (no register row) - a red the close's linked layout makes reads ENV (F140, addendum 1112)
    "611",    # FOLDED_DONE (no register row) - the ruled one-time re-run of a close failed on others' reds (F140, addendum 1112)
    "604",    # FOLDED_DONE (no register row) - no gate GREEN crosses a day, RULED R-CL604-1 (F140, addendum 1115)
    "607",    # FOLDED_DONE (no register row) - closes keep every selected gate, RULED R-CL607-1, no code (F140, addendum 1117)
    "617",    # FOLDED_DONE (no register row) - a close keeps each red's reason beside its node in the run file (F140, addendum 1120)
    "628",    # FOLDED_DONE (no register row) - a red with a long node id keeps its reason too (F140, a note under addendum 1120)
    "615",    # FOLDED_DONE (no register row) - a board hand's progress in the builder log, carried across compaction and restart (F148, addendum 1121)
    "584",    # FOLDED_DONE (no register row) - a one-point registered grid builds a station, a pick is still refused (F147, addendum 1119)
    "614",    # FOLDED_DONE (no register row) - NR4 refused by the breadth door, nr7_close paused from 2026-11-10 data (F147, ~~addendum 1123~~ addendum 1124, corrected 2026-11-10: 1123 is prod-db's F150)
    "560",    # FOLDED_DONE (no register row) - 28.D attribution through the selecting closure; selection R-CL591-1, no thinning (F139, addendum 1126)
    "574",    # FOLDED_DONE (no register row) - the test harness is conftest's imports plus one hop, then import-time edges (F139, addendum 1126)
    "623",    # FOLDED_DONE (no register row) - a module below a tools subpackage selects its tests (F139, addendum 1126)
    "625",    # FOLDED_DONE (no register row) - the close selects by the closure, the regex retired by CL-554 rule 3; the nightly looks one step out (F139, addendum 1128)
    "635",    # FOLDED_DONE (no register row) - the build method is a pointer skill that reads addendum 411 and FIX_DRILL's order at invocation (F152, addendum 1132)
    "568",    # FOLDED_DONE (no register row) - a bound over a one-hour bar by at most 60 s scores at the next close, R-CL568-1 (F131, addendum 1093)
    "578",    # FOLDED_DONE (no register row) - the intraday gate carries its declared state and reads GREEN in a clean copy (F131, addendum 1097)
    "620",    # FOLDED_DONE (no register row) - the write-before-read trap refused at the tool call (F150, addendum 1123)
    "621",    # FOLDED_DONE (no register row) - the ledger and registers copied per change, a loss pages (F150, addendum 1123)
    "624",    # FOLDED_DONE (no register row) - the Write and Edit trap handlers judge a .py file outside the project too (F150, addendum 1136)
    "632",    # FOLDED_DONE (no register row) - the close finish notice re-arms itself in the assistant session (F151, addendum 1135)
    "633",    # FOLDED_DONE (no register row) - the PreToolUse hook leaves a heartbeat the liveness reader checks (F151, addendum 1135)
    "634",    # FOLDED_DONE (no register row) - the six read-only allow rules ruled in addendum 1133 are written (F151, addendum 1135)
    "646",    # FOLDED_DONE (no register row) - the start hook tells a session the method skill and the ask route of addendum 1134 (F154, addendum 1137)
    "647",    # FOLDED_DONE (no register row) - the start hook counts its clause notice before the text is said to fit (F154, addendum 1137)
    "638",    # FOLDED_DONE (no register row) - the record route closes the open part of a partly ruled row with the addendum's newest closing ruling (F35, addendum 1140)
    "530",    # FOLDED_DONE (no register row) - an IBKR read the gateway refused raises, never reads empty (F72, addendum 1139)
    "527",    # FOLDED_DONE (no register row) - catalogue admission reads the holdings row and the venue listing (F133, addendum 1138)
    "528",    # FOLDED_DONE (no register row) - a forex pair whose base equals its quote is refused (F133, addendum 1138)
    "534",    # FOLDED_DONE (no register row) - every order a delayed twin carries across a call is one graded token (F134, addendum 1142)
    "651",    # FOLDED_DONE (no register row) - a converted decision whose bar left the window is recorded as expired (F134, addendum 1142)
    "541",    # FOLDED_DONE - a fine fill carries only the fine feed's return onto the judged level (F153, A6)
    "654",    # FOLDED_DONE - a daily bar is due when R-TB-4 holds it (F153, A6)
    "520",    # FOLDED_DONE - the counted re-run on the same window, and the T1 re-entry admission record (F153, addendum 1164)
    "521",    # FOLDED_DONE - the live bar loop's ruled IOC order module; T2 --live retired for sub-day (F153, addendum 1164)
    "629",    # FOLDED_DONE - broker bar readers, the derived bound, the bar loop in shadow (F153, addendum 1164)
    "556",    # FOLDED_DONE (no register row) - GROUNDED names an unreadable store line, never raises on it nor accuses through it (F20, addendum 1141)
    "650",    # FOLDED_DONE (no register row) - GROUNDED reads a .CC citation through the declared crypto vendor suffix (F20, addendum 1141)
    "557",    # FOLDED_DONE (no register row) - the tester asks the vendor for its own closed bars (F132, addendum 1145)
    "595",    # FOLDED_DONE (no register row) - the F132 gate runs in either sealed lane on frozen inputs (F132, addendum 1145)
    "648",    # FOLDED_DONE (no register row) - the close reads its lane's own report, a lane-deselected tail is not a red (F155, addendum 1144)
    "486",    # FOLDED_DONE (no register row) - the forward replay reads the scoped params and registered inputs the judge used, and blocks a stale input (F125, addendum 1146)
    "643",    # FOLDED_DONE (no register row) - a generated session name binds no hand; every act written under a session name asks who runs it (F119, addendum 1143)
    "649",    # FOLDED_DONE (no register row) - the nightly reads Session-Observed against Commit-Session (F119, addendum 1143)
    "653",    # FOLDED_DONE (no register row) - a serial-only test is run serially by every runner that keeps it out of its pool (F157, ~~addendum 1148~~ addendum 1150)
    "536",    # FOLDED_DONE (no register row) - T2 resolves an unknown order by client id and IBKR orders carry cOID (F135, addendum 1152)
    "652",    # FOLDED_DONE (no register row) - a forex or commodity approval names the ruling that covers it (F156, addendum 1161)
    "618",    # FOLDED_DONE (no register row) - a blind read agrees on the file, its class recorded beside it (F149, addendum 1162)
    "619",    # FOLDED_DONE (no register row) - the close starts a separate-session blind read, advisory (F149, addendum 1162)
    "630",    # FOLDED_DONE (no register row) - the §46.7 guard reads code, with a shrink-only exemption under CL-630 (F149, addendum 1162)
    "639",    # FOLDED_DONE (no register row) - a part ruled to wait on the build's own measurement no longer blocks its claim (F91, addendum 1153)
    "640",    # FOLDED_DONE (no register row) - a claim on a module constant guards it in either spelling (F91, addendum 1153)
    "658",    # FOLDED_DONE (no register row) - a free session is handed the next approved cluster in --waves order, the tree and the hand in one act (F160, addendum 1151)
    "641",    # FOLDED_DONE (no register row) - one YES-lead predicate for every reader of the ruling cell (F27, addendum 1154)
    "642",    # FOLDED_DONE (no register row) - the door's hand records its tree and line (F27, addendum 1154)
    "645",    # FOLDED_DONE (no register row) - one build-wave computation behind --status and --waves (F27, addendum 1154)
    "657",    # FOLDED_DONE (no register row) - one cluster-number space and door lock across worktrees (F27, addendum 1154)
    "546",    # FOLDED_DONE (no register row) - an absent paper registry or T2 status reads ABSENT on the tier line, never 0 (F22, addendum 1163)
    "644",    # FOLDED_DONE (no register row) - a git that cannot answer names why, in the one git environment (F22, addendum 1163)
    "659",    # FOLDED_DONE (no register row) - the store freeze serves stores from a disk snapshot, memory one chunk (F22, addendum 1163)
    "661",    # FOLDED_DONE (no register row) - the pre-sample driver removes its scratch and restores the loop module (F22, addendum 1163)
    "656",    # FOLDED_DONE (no register row) - the commit, claim and close routes refuse a second live session under one name (F159, addendum 1149)
    "462",    # FOLDED_DONE (no register row) - the F100 gate's pytest lists only folders it owns; a void run exits the harness code (F100, addendum 1157)
    "622",    # FOLDED_DONE (no register row) - the rule programme's coverage counts only rules the hunt runs on the day asked (F142, addendum 1158)
    "662",    # FOLDED_DONE (no register row) - the breadth tool's theme map and admission book read the hunt pause; R5's record as ruled (F142, addendum 1158)
    "655",    # FOLDED_DONE (no register row) - the VRP path cache is keyed on the series and VIX objects it was computed from (F158, addendum 1165)
    "667",    # FOLDED_DONE (no register row) - the dispatcher hands at the owner's accepted close submit, under one hand lock (F160, addendum 1166)
    "668",    # FOLDED_DONE (no register row) - a close belongs to one board hand, never matched by cluster key (F160, addendum 1168)
    "669",    # FOLDED_DONE (no register row) - the dispatcher's pick honours the ruled tier gate (F160, addendum 1169)
    "670",    # FOLDED_DONE (no register row) - nothing else is built while an ALONE cluster builds (F160, addendum 1169)
    "671",    # FOLDED_DONE (no register row) - a ruled convention version keeps the cell's scope (F17, addendum 1188)
    "414",    # FOLDED_DONE (no register row) - the store censuses read a live store in a fixture folder (F117, addendum 1191)
    "419",    # FOLDED_DONE (no register row) - a governance table is not a learning read (F117, addendum 1191)
    "686",    # FOLDED_DONE (no register row) - CL-483 residue listed once, read by no one (F169, addendum 1191)
    "575",    # FOLDED_DONE (no register row) - the library retired, its looks counted from a frozen record (F141, addendum 1193)
    "698",    # FOLDED_DONE (no register row) - the DONE index reads history once per graded revision (F22, addendum 1194)
    "699",    # FOLDED_DONE (no register row) - the one-point-station gate runs under t0_parity.hermetic_aux (F22, addendum 1194)
    "700",    # FOLDED_DONE (no register row) - the averaged-trading gate runs under t0_parity.hermetic_aux (F22, addendum 1194)
    "489",    # FOLDED_DONE (no register row) - J1-1 and J1-3 read an order EXECUTED while shut, per order (F126, addendum 1187)
    "466",    # FOLDED_DONE - item 11's PROVISIONAL label off every sized basis, citing R-CL466-1 (F122)
    "295",    # FOLDED_DONE - the occasion reads the labeller's own memory as well as the whole history (F87)
    "714",    # FOLDED_DONE - the raised row carries labeller_version (F87)
    "173",    # FOLDED_DONE - a cited file the index deletes is refused as a deletion (F48)
    "387",    # FOLDED_DONE - a loop stage driven in the sandbox writes the gate state only there (F166, addendum 1215, 732d4ed7)
    "389",    # FOLDED_DONE - the sandbox moves station 1's park store and drops its cached context (F166, addendum 1215, 732d4ed7)
    "682",    # FOLDED_DONE - a hand's committed research notes carried on the record, read at release and withdraw (F167, addendum 1213)
    "537",    # FOLDED_DONE - release estates owned, removed when their run ends, swept when the owner is dead (F137, addendum 1216)
    "687",    # FOLDED_DONE - a shadow promotion is applied at the next allocating tick, read from the ledger (F170, addendum 1221)
    "711",    # FOLDED_DONE - a schedule declares its spread statistic, the drift reader reads it (F85, addendum 1219, feb4119f)
    "717",    # FOLDED_DONE - the live disk's free space is watched, a filling disk pages (F182, addendum 1218, 0070d78b)
    "701",    # FOLDED_DONE - a waiting ALONE claim reserves its place, a new claimant waits behind it (F91, addendum 1220, 24c2fdb5)
    "719",    # FOLDED_DONE - the regime-lag door scoped to regime-label consumers (F01, addendum 1223, 9e5049c7)
    "715",    # FOLDED_DONE - by retirement: the judge reads no class dial (F01, addendum 1223, 9e5049c7)
    "721",    # FOLDED_DONE - the point-in-time replay recorded inside the judge, record-only by ruling (F01, addendum 1231, be63db59)
    "722",    # FOLDED_DONE - T1 forward expectation EB_HC recorded, stop-out as a shadow (F184, addendum 1260, 939e178c)
    "724",    # FOLDED_DONE - the re-judge's class-dial seed and its refusal retired (F38, addendum 1237, f9f3313c)
    "732",    # FOLDED_DONE - three standing-loop row readers read through jsonl_rows.lines (F98, addendum 1246, d702ec8c)
    "582",    # FOLDED_DONE - the F49 gate's I1 graded per seed, pooled over its eight worlds (F49, addendum 1245, 496c862f)
    "723",    # FOLDED_DONE - HC.store_liveness reads a record of stores retired on purpose (F34, addendum 1238, 6f7d0575)
    "685",    # FOLDED_DONE - the Monday trading ladder at the head of the activity account (F168, addendum 1253, 11fe83fb)
    "683",    # FOLDED_DONE - the trading constraint and the order hands go in (F168, addendum 1263, 0b24ff89)
    "684",    # FOLDED_DONE - earned authority read and enforced; nothing graduates today (F168, addendum 1268, bc584827)
    "740",    # FOLDED_DONE - S1-7 read by Rule A as ruled (F53, addendum 1269, 84c4265d)
    "745",    # FOLDED_DONE - the section 42 criteria version checked against a fingerprint (F53, addendum 1269, 84c4265d)
    "747",    # FOLDED_DONE - the M14 gate re-run weekly into data/gate (F53, addendum 1269, 84c4265d)
    "746",    # FOLDED_DONE - the three section 42 instruments read as ruled (F53, addendum 1276, 7c20d02f)
    "738",    # FOLDED_DONE - every hold trial carries F06's two slots; CL-612's exclusions removed (F06, addendum 1273, 3f252a88)
    "758",    # FOLDED_DONE - a multi-name hold trial carries the pooled regime label counted by R-SUM (F06, addendum 1285, 69b437ad)
    "277",    # FOLDED_DONE - an IBKR fill's commission read in the price's unit, or withheld with its reason (F79)
    "713",    # FOLDED_DONE - venue telemetry's fee in bps computed in one unit, or None (F79)
    "247",    # FOLDED_DONE - the coverage map carries a ruled vocabulary exclusion and re-asks when its premise fails (F76, addendum 1205)
    "705",    # FOLDED_DONE - a Where cell's backticked path is read whole, a .jsonl store can be an owner (F27, addendum 1211)
    "280",    # FOLDED_DONE - an IBKR capture hole is closed by a Flex statement over its window, fills held (F80, addendum 1201)
    "712",    # FOLDED_DONE - the venue book reads IBKR trade_time and B/S, refusing an unreadable fill by name (F80, addendum 1201)
    "704",    # FOLDED_DONE - the G6-2 bound taken once over a pre-registered 1,260-bar window, allocator refuses non-SIZED (F178, addendum 1203)
    "730",    # FOLDED_DONE - one hand per session at the writer, the door's draft and the nightly (F191, addendum 1240)
    "716",    # FOLDED_DONE - G6-2 gates scale: the ramp and any T2 order above the pilot refuse until it is met (F181, addendum 1232)
    "726",    # FOLDED_DONE - the health nightly ends itself and its tree at its own limit, and a failed or missing night pages (F120, addendum 1242)
    "547",    # FOLDED_DONE - fixed by 472fafc7, the funnel reads its ledgers whole (F179 / CL-709) (F118, addenda 1250 and 1255)
    "551",    # FOLDED_DONE - the loop no-op gate world re-isolated (F118, addenda 1250 and 1255)
    "562",    # FOLDED_DONE - mc_f100 runs to the end, budgeted 7230 s (F118, addenda 1250 and 1255)
    "565",    # FOLDED_DONE - mc_cl404 H1 read after the next sync (RULED) (F118, addenda 1250 and 1255)
    "579",    # FOLDED_DONE - mc_f04 (fixed earlier in F118) (F118, addenda 1250 and 1255)
    "585",    # FOLDED_DONE - mc_cl394 scored at its pin (F118, addenda 1250 and 1255)
    "586",    # FOLDED_DONE - mc_f93 prices what was known at its pin (F118, addenda 1250 and 1255)
    "589",    # FOLDED_DONE - mc_f88 (fixed earlier in F118) (F118, addenda 1250 and 1255)
    "590",    # FOLDED_DONE - mc_f109 (fixed earlier in F118) (F118, addenda 1250 and 1255)
    "596",    # FOLDED_DONE - the import closure subtracts its environment (F118, addenda 1250 and 1255)
    "597",    # FOLDED_DONE - the nightly smoke budget (F118, addenda 1250 and 1255)
    "613",    # FOLDED_DONE - the sealed timeout (fixed earlier in F118) (F118, addenda 1250 and 1255)
    "626",    # FOLDED_DONE - mc_f57 CURRENCY-BLIND structural line (RULED) (F118, addenda 1250 and 1255)
    "735",    # FOLDED_DONE - mc_f93 I8 reads the gap text (provisional) (F118, addenda 1250 and 1255)
    "469",    # FOLDED_DONE - mc_cl351 J5 read solo, the loaded reading recorded (F118, addendum 1266)
    "612",    # FOLDED_DONE - hold rows excluded by name from F06 keys and label until CL-738 (F118, addendum 1266)
    "753",    # FOLDED_DONE - the carried set follows the fold (F118, addendum 1266)
    "550",    # FOLDED_DONE - git failing inside a gate's own scratch repo exits HARNESS_ERROR_RC (F118, addendum 1275, a7f181ff)
    "627",    # FOLDED_DONE - git failing inside a gate's own scratch repo exits HARNESS_ERROR_RC (F118, addendum 1275, a7f181ff)
    "587",    # FOLDED_DONE - the live-lane tests resolve the tree they answer for (F118, addendum 1293, dfdac2f1)
    "819",    # FOLDED_DONE - test_a checks the scripts a backticked command runs, never the whole command (F164, addendum 1293, dfdac2f1)
    "841",    # FOLDED_DONE - the commit route refuses a fold that leaves a stale promotion carry (F118, addendum 1319, 12399568)
    "842",    # FOLDED_DONE - tools/carried.py reads any checkout's line ending and writes LF (F118, addendum 1319, 12399568)
    "692",    # FOLDED_DONE - one cluster per context window, enforced at the claim, routed to Hussain, under his switch (F172, addendum 1241)
    "728",    # FOLDED_DONE - the ask run budget is read as the stop trigger, its overshoot recorded per answer (F190, addendum 1259, 93c26677)
    "397",    # FOLDED_DONE - a bare name also names a file at the repository root, judged by git (F45, addendum 1247, 52770769)
    "581",    # FOLDED_DONE - a struck citation is retracted, named and never refused (F45, addendum 1247, 52770769)
    "673",    # FOLDED_DONE (no register row) - a ruled re-run starts at the working-line tip (F140, addendum 1171)
    "674",    # FOLDED_DONE (no register row) - a red's probe window ends at the pinned head (F140, addendum 1171)
    "675",    # FOLDED_DONE (no register row) - submit pins the working-line tip (F140, addendum 1171)
    "677",    # FOLDED_DONE (no register row) - the close runs the tests that scan a changed file's folder (F140)
    "678",    # FOLDED_DONE (no register row) - a fault's class may not land before its vault row (F140)
    "636",    # FOLDED_DONE (no register row) - a live store born after the act is ignored at birth or by the next night (F58, addendum ~~1175~~ 1176 (1175 is A10's F140))
    "637",    # FOLDED_DONE (no register row) - the .gitignore splice keeps every byte outside its block on a CRLF copy (F58, addendum ~~1175~~ 1176 (1175 is A10's F140))
    "538",    # FOLDED_DONE (no register row) - the order tag carries a registered id and a venue fill attributes through the journal (F138, ledger addendum of this date)
    "494",    # FOLDED_DONE - the creation funnel measures the hunt and sets hold and bucket nominations apart (F127, addendum 1198)
    "495",    # FOLDED_DONE - the paper trail's due set is the g3 ledger's own predicate, g3_resolution.registers (F127, addendum 1198)
    "709",    # FOLDED_DONE - the funnel's dated reads reach every row of their window, not a 4 MB tail (F179, addendum 1204)
    "135",    # FOLDED_DONE - the re-judge's class dials are seeded before the pool, never raced by workers (F38, addendum 1214)
    "710",    # FOLDED_DONE - the hold route's g3 is written in the one persisted shape the resolution ledger reads (F180, addendum 1208)
    "696",    # FOLDED_DONE - no exit variant helps the reversion rules; researched, nothing built, R-CL696-1 PROVISIONAL (F175, addendum 1217)
    "727",    # FOLDED_DONE - G4 skips only an exact reviewed finding listed with its ruling; any other hit still refuses (F104, addendum 1225)
    "725",    # FOLDED_DONE - the decay monitor refits a state refused for lack of observations once the record holds 200 (F11, addendum 1234, 9d5b3577)
    "693",    # FOLDED_DONE - the cut-over's pre-registered first read: tokens per call down about a third, no behavioural change detected; nothing built, R-CL693-1 PROVISIONAL (F173, addendum 1239)
    "246",    # FOLDED_DONE - the breadth screen leg reads BH at q 0.15, read weekly, as ruled; the literal 5% is reported beside it (F76, addendum 1244)
    "385",    # FOLDED_DONE - the PEP 668 marker and a per-lock offline release environment, as R-CL385-1 ruled (F112, addenda 1257 and 1258)
    "734",    # FOLDED_DONE - tzdata declared and locked; the census sees zoneinfo -> tzdata (F112, addendum 1256, 51fb4ebf)
    "694",    # FOLDED_DONE - the 32 hold-route instruments registered as R-CL694-1 ruled; S1-3 counts only hunted members (F128, addendum 1252, d6118f40)
    "733",    # FOLDED_DONE - the regime-proposal sweep reads the ruled data layer, defers an uncovered window, and runs once a run day (F32, addendum 1265, 36fc351c)
    "739",    # FOLDED_DONE - the live regime loop seeds through the sweep's own reader (F32, addendum 1265, 7078e727)
    "750",    # FOLDED_DONE - the rulings sitting read at the live root by every reader; a behind tree is told to sync (F91, addendum 1272, cb7dae30)
    "770",    # FOLDED_DONE - a row whose Status cell reads OPEN never counts as folded; twenty rows read and re-clustered (F91, addendum 1288, 74a919d0)
    "772",    # FOLDED_DONE - the leftover check reads what a tag claims: struck ids, invisible RULING asks, FIXED outside the diff (F91, addendum 1306, 0fb27406)
    "773",    # FOLDED_DONE - the nightly reads every LEFTOVERS block from addendum 700 on, LEFTOVER_LOST in shadow (F91, addendum 1306, 0fb27406)
    "826",    # FOLDED_DONE - a recorded row move re-pointed through correct_move; the wrong target loses its credit (F91, addendum 1309, eb57ace6)
    "818",    # FOLDED_DONE - the nightly names STOPPED_HOLDER from the session registry, guarded (F91, addendum 1312, 6163cc29)
    "775",    # FOLDED_DONE - PBOResult.stochastic_dominance retired with its before-and-after; name reserved (F01, addendum 1318, 9b741e1d)
    "843",    # FOLDED_DONE - closed by ruling, nothing built: R-CL843-1 (A) status quo, ledger note 57e33e0c (F91, research/R-CL843-reopen-onto-stopped-closer.md, 930bd83b)
    "771",    # FOLDED_DONE - an OPEN non-CL register item no cluster owns fails --check; 45 items carried or closed (F202, addendum 1290, 25f3d4dd)
    "749",    # FOLDED_DONE - the off-site remote restored monthly: cloned back, acknowledged head found, fsck'd (F104, addendum 1274, 82eea8fa)
    "680",    # FOLDED_DONE (no register row) - no runner re-tags or strips a strategy id (F138, ledger addendum of this date)
    "399",    # FOLDED_DONE (no register row) - a schedule's stated gaps are sentences, refused as one string (F114, ledger addendum 1183)
    "688",    # FOLDED_DONE (no register row) - the parameter set and the intraday profile refuse one string of gaps (F114, ledger addendum 1183)
    "666",    # FOLDED_DONE (no register row) - closed by ruling, nothing built: no time limit and no cap for re-entrants; G6-2 control under CL-704 (F162, ledger addendum 1185)
    "681",    # FOLDED_DONE (no register row) - a build-order hold is worded as one, never as a ruling hold (F160)
    "544",    # FOLDED_DONE (no register row) - a hard stop's NUL tail no longer stops a loop's reader (F98, addenda 1159 and 1179)
    "672",    # FOLDED_DONE (no register row) - a guarded line reader keeps the row glued onto NUL residue (F98, addendum 1179)
    "664",    # FOLDED_DONE (no register row) - a gate run's and a suite run's scratch goes with the run (F161, addendum 1190)
    "381",    # FOLDED_DONE (no register row) - the learned gate enforces CR-007's conditions and re-derives each change (F110, addendum 1182)
    "679",    # FOLDED_DONE (no register row) - CLAUDE.md split into a short core with a per-prompt pointer hook (F164, addendum 1181)
    "386",    # FOLDED_DONE (no register row) - the M11 harness no longer appends planted trades to the live paper log (F165, addendum 1186)
    "483",    # FOLDED_DONE (no register row) - a vintage ledger lives beside its file (F96, addendum 1180)
    "333",    # FOLDED_DONE (no register row) - the f43 pin skips on its own series files (F96, addendum 1180)
    "663",    # FOLDED_DONE (no register row) - forward paper carries the judged params; consumed inputs recorded (F125, addendum 1173)
    "603",    # FOLDED_DONE (no register row) - citation containment is lexical, so a junctioned artifacts/ file resolves (F146, addendum 1111)
    "594",    # FOLDED_DONE (no register row) - every session branch has an exit through the one worktree tool (F119, addendum 1118)
    "605",    # FOLDED_DONE (no register row) - one gate runs in an estate copy from a session's tree (F119, addendum 1118)
    "593",    # FOLDED_DONE (no register row) - no test or gate starts a real claude run (F145, addendum 1104)
    "529",    # FOLDED_DONE (onto L67) - T2-origin registration refusals reach the alert digest (F10, addendum 1094)
    "531",    # FOLDED_DONE (onto L67) - traded-series freshness measured at the report day (F10, addendum 1094)
    "553",    # FOLDED_DONE (onto L67) - a venue measurement past its cadence reads SKIPPED, not EQUAL (F10, addendum 1094)
    "561",    # FOLDED_DONE (onto L67) - spread states in exchange ticks, raw bps still recorded (F10, addendum 1094)
    "299",    # FOLDED_DONE (no register row) - r_seasonality earns E15a's window, the last trading day plus the first d (F89, addendum 1090)
    "569",    # FOLDED_DONE (no register row) - r_seasonality counts trading days and the family is hunted on daily bars only (F89, R-F89-2, addendum 1090)
    "570",    # FOLDED_DONE (no register row) - the range input on crypto, from the Binance companions (F04, addendum 1092)
    "571",    # FOLDED_DONE (no register row) - the range input on listed equities, on the close scale (F04, addendum 1092)
    "567",    # FOLDED_DONE (F118, prod-f7, 2026-11-06, check G and a gate absent at the base)
    "518",    # FOLDED_DONE (no register row) - coarser bars are cut by the clock, never by position (F14, addendum 1081)
    "532",    # FOLDED_DONE (no register row) - HC.freshness counts price series from each sidecar's own record (F14, addendum 1081)
    "552",    # FOLDED_DONE (no register row) - the identity gate's reference refreshes and every refusal says its age (F14, addendum 1081)
    "558",    # FOLDED_DONE (no register row) - a USD-deflated twin is refused by name when its dollar leg stops (F14, addendum 1081)
    "572",    # FOLDED_DONE (no register row) - a session submits its close and is free (F140)
    "573",    # FOLDED_DONE (no register row) - check G runs what its reading uses, for this cluster's commits (F140)
    "421",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "422",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "423",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "424",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "425",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "432",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "436",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "441",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "444",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "445",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "449",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "450",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "461",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "468",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "470",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "471",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "477",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "478",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "515",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "526",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "535",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "542",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "543",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "548",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "549",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "563",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "564",    # FOLDED_DONE (F118, prod-f7, addendum 1080)
    "554",    # F139 DONE (no register row) - a build owes the tests its change reaches, and the nightly is the one full-suite proof (prod-2f, addendum 1079)
    "539",    # FOLDED_DONE (no register row) - the phone copy says what happened, what it means and what is his (F129, addendum 1076)
    "540",    # FOLDED_DONE (no register row) - a loop pages only when the manager could not bring it back; a failed read is not a dead loop (F129, addendum 1076)
    "514",    # FOLDED_DONE (no register row) - an activity section on Telegram from the existing records, counts and words only, as R-CL514-1 was ruled (F129, addendum 1069)
    "502",    # L56 CR-LOOP-RECORD - a hold judgement is journaled write-ahead, its row carries the record, and the one reader of the count reads both judges (F09, prod-2f, addendum 1062)
    "505",    # L34 CR-CLUSTER-STATUS - a cluster records the rows its mechanism was written for and the views print each open row in its own words (F27, addendum 1061)
    "485",    # FOLDED_DONE (no register row) - r_rsi's docstring names Cutler's RSI, the form its verdicts were judged on, pinned to the arithmetic (F124, R-CL485-1, addendum 1055)
    "496",    # FOLDED_DONE (no register row) - _wilder_rsi counts its 50n seed in bars that move an average, exact against full-history Wilder (F124, addendum 1055)
    "203",    # FOLDED_DONE (no register row) - the occasion's statistic kept as built with its measured size domain, F59's gate accepted RED on the ruled checks, F65's gate pins the over-size side (F65 / CL-203, R-CL203-1, addendum 1046; prod-8a, addendum 1054)
    "517",    # F131 DONE (no register row) - the first sub-day family, its session clock and its minute-priced fill, scoped and bounded as ruled (prod-e0, addendum 1059)
    "519",    # F131 DONE (no register row) - a 4h/8h bar closes one hour after its stamp in the judge's plan (prod-e0, addendum 1059)
    "490",    # L12 CR-FORWARD-EXPOSURE - T0's parity verdict covers every recorded signal, the print domain declared at 5 bp of price and named on every row (F16, R-CL490-2, addendum 1053)
    "501",    # L12 CR-FORWARD-EXPOSURE - an ambiguous judgement-day anchor is named with every candidate, and the history verdict is given only where they agree (F16, addendum 1051)
    "523",    # L12 CR-FORWARD-EXPOSURE - a sub-day paper fill is timed in seconds from the judge's delay, at the first close at or after it (F16, R-CL521-2, addendum 1067)
    "525",    # L12 CR-FORWARD-EXPOSURE - every paper trade row names the bar its decision read; decided_on stays the fill bar (F16, addendum 1067)
    "545",    # L12 CR-FORWARD-EXPOSURE - a period's exposure word is read across its cycles; its score stays the last row's (F16, note under addendum 1067)
    "522",    # FOLDED_DONE (no register row) - T2 parses each store once while it is unchanged (F132, addendum 1074)
    "524",    # FOLDED_DONE (no register row) - T2's order path writes the one order-event journal (F132, addendum 1074)
    "504",    # FOLDED_DONE (no register row) - five T2 registrations as R-CL504-1 ruled, each spread a 99% bound (F128, addendum 1077)
    "482",    # L31 CR-TRUSTED-PREFIX - T0 and T1 consume only the bars R-TB-4's record declares complete and name the exclusion on their rows (F43, addendum 1048)
    "465",    # FOLDED_DONE (no register row) - the order-race gate runs a Kraken-faithful venue and the no-echo venue at the bot's own K, CL-179's signature read KNOWN_CL179 and its gap named (F26, R-CL465-1, addendum 1039)
    "472",    # FOLDED_DONE (no register row) - the loop-stage parser folds once-bound module string constants, so a duplicate store basename resolves by its constant-named directory (F104, addendum 1032)
    "476",    # L96 CR-JUDGE-FILL - the creation judge prices each decision at the venue-executable fill, the next close where the series cannot; every judged row records the plan (F01, R-CL476-1)
    "07",     # L97 CR-CREATION-FEEDBACK-CIRCUIT - the score reads the programme's count at the holdout's own length (F17, prod-92, 2026-11-04)
    "50",     # L97 CR-CREATION-FEEDBACK-CIRCUIT - RULED R-CL50-1 (addendum 1075): one versioned convention record, a check that applies nothing
    "555",    # L97 CR-CREATION-FEEDBACK-CIRCUIT - the displayed fit names its scope
    "484",    # L68 CR-RESTATED-CACHES - the premium stage's hold rows name the bytes they were judged on (F29's block at observe), and the reader names any judge that writes a judged row without one (F29, addendum 1033)
    "480",    # L12 CR-FORWARD-EXPOSURE - the forward stage records what each holder leg first consumed and reads every holder against today's cache in shadow, never re-judged (F16, R-CL480-1/2, addendum 1025)
    "481",    # L87 CR-PREMIUM-AND-BUCKET-ROUTE - a hold verdict chosen with hindsight stands as a record and does not nominate; the selection basis is recorded on every judged hold row (F15, addendum 1020)
    "473",    # L57 CR-SHAPE-MAP - the swing horizon: RSI(2) with the trend filter as an element on daily equity cells; Double 7s and the range input refused (F04, addendum 1018)
    "82",     # L95 CR-HUNT-ALLOCATOR-LEARNER - the arm key keeps no vendor suffix; a refusal is availability (F07, addendum 1017)
    "53",     # L95 CR-HUNT-ALLOCATOR-LEARNER - R-CL-14's split spent as per-arm tier caps (F07, addendum 1017)
    "48",     # L95 CR-HUNT-ALLOCATOR-LEARNER - link 1 built as R-CL48-1 was ruled; links 2-4 disposed (F07, addendum 1017)
    "24",     # L95 CR-HUNT-ALLOCATOR-LEARNER - the stamp link measured inert; the family prior in shadow (F07, addendum 1017)
    "475",    # L95 CR-HUNT-ALLOCATOR-LEARNER - no worker pool; an intraday instrument whose arm is spent is not prepared, the gate record carried (F07, R-CL475-1, addendum 1027)
    "488",    # L95 CR-HUNT-ALLOCATOR-LEARNER - the budget is DAILY at the daily arms' capacity from the live arm table, per day, never per sweep (F07, R-CL475-1, addendum 1027)
    "479",    # L23 CR-LIVE-PATH-RESIDUE - every live order carries its session; after the close an equity goes market-on-open, only where the contract allows OPG (F28, session prod-7a, 2026-11-02)
    "492",    # L23 CR-LIVE-PATH-RESIDUE - the lifecycle reads IBKR's INACTIVE as ended unfilled (F28, prod-7a, R-CL479-2, 2026-11-02)
    "493",    # L23 CR-LIVE-PATH-RESIDUE - the T2 runner re-reads and settles a queued order (F28, prod-7a, R-CL479-2, 2026-11-02)
    "497",    # L23 CR-LIVE-PATH-RESIDUE - a settled market-on-open fill is benchmarked at its own print (F28, prod-7a, 2026-11-02)
    "380",    # L25 CR-FAULT-INTAKE - the door's own gate reads GREEN on a healthy door again, option a+ as ruled in 868 (F27, addendum 897)
    "402",    # L25 CR-FAULT-INTAKE - the door tests' estate drops class lines ahead of its pinned log (F27, addendum 897)
    "45",     # L80 CR-ENSEMBLE-STATION - the ensemble arm is the station at registered costs, +0.177 -> +0.205 (F12, addendum 843)
    "51",     # L80 CR-ENSEMBLE-STATION - the creation judge judges the station, merge at 0.95 on the development span (F12, addendum 843)
    "326",    # L80 CR-ENSEMBLE-STATION - one averaged position, c/2 x |change in p-bar| (F12, addendum 843)
    "348",    # L81 CR-FORWARD-AVERAGED-TRADING - the forward stage trades the averaged position (F102, addendum 848)
    "360",    # FOLDED_DONE (no register row) - a cited short hash is resolved among commits and an ambiguous one named (F21, addendum 1184)
    "453",    # FOLDED_DONE (no register row) - the merge-forward holds the appenders' lock through its rename (F21, addendum 1184)
    "533",    # FOLDED_DONE (no register row) - the commit route imports the tree it is about to land (F21, addendum 1184)
    # F14 (prod-49, 2026-10-19, row L75 CR-VENDOR-FETCH-AND-TIME)
    "10", "16", "66", "72", "214",
    # F14 #2 (prod-49, 2026-10-19, row L77 CR-FX-ALIGNED-CANDLE)
    "327",
    "19",     # L13 CR-SWEEP-STAGES (addendum 618)
    "22",     # L09 CR-SCREEN-CORE (addendum 609)
    "36",     # L05 CR-DOOR-SELF-STATING (addendum 589)
    "37",     # L01 CR-PILOT-TRADE-UNIT (addendum 580)
    "38",     # L01 CR-PILOT-TRADE-UNIT (addendum 580)
    "57",     # L02 CR-PIT-REPLAY (addendum 581)
    "58",     # L02 CR-PIT-REPLAY (addendum 581)
    "59",     # L02 CR-PIT-REPLAY (addendum 581)
    "61",     # L06 CR-CACHE-PAIR-WRITE (addendum 591)
    "62",     # L04 CR-BARCLOSE-OWNER (addendum 588)
    "76",     # L09 CR-SCREEN-CORE (addendum 609)
    "79",     # L05 CR-DOOR-SELF-STATING (addendum 589)
    "80",     # L07 CR-SPAWN-PROVENANCE (addendum 595)
    "81",     # L07 CR-SPAWN-PROVENANCE (addendum 595)
    "83",     # L04 CR-BARCLOSE-OWNER (addendum 588)
    "89",     # the station-1 control, CLOSED (addendum 550)
    "95",     # L03 CR-BOUNDARY-OWNER (addendum 584)
    "96",     # L03 CR-BOUNDARY-OWNER (addendum 584)
    "100",    # HC-APPEND-ATOMIC (addendum 582)
    "104",    # HC-COMPONENT-VET
    "105",    # GOV-DELEGATION-INTERVAL (addendum 593)
    "106",    # HC-ARCH-DRIFT (addendum 594)
    "107",    # L08 CR-ROW-SHAPE (addendum 599)
    "108",    # HC-DETECTOR-REPAIR (addendum 598)
    "109",    # HC-DETECTOR-REPAIR (addendum 598)
    "110",    # HC-DETECTOR-REPAIR (addendum 598)
    "114",    # HC-ZERO-TOLERANCE-RAISE — the fx session's fold, R-7's sitting
    "115",    # L26 CR-GOV-CITED-RULINGS (addendum 629)
    "12",     # L10 CR-GOV-READINGS (addendum 612)
    "93",     # I52 HC-GOV-INTERVAL — attached by the F21 fold (addendum 612)
    "94",     # L11 CR-INDEPENDENT-READER (addendum 612)
    "101",    # L10 CR-GOV-READINGS (addendum 612)
    "103",    # L10 CR-GOV-READINGS (addendum 612)
    "111",    # L10 CR-GOV-READINGS (addendum 612)
    "08",     # L12 CR-FORWARD-EXPOSURE (addendum 613)
    "63",     # L12 CR-FORWARD-EXPOSURE (addendum 613)
    "116",    # L12 CR-FORWARD-EXPOSURE — CL-116 fixed (addendum 625)
    "64",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "67",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "68",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "70",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "71",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "73",     # L19 CR-LIVE-ORDER-PATH (addendum 615)
    "15",     # L17 CR-STAT-POLICY (addendum 614)
    "97",     # L17 CR-STAT-POLICY (addendum 614)
    "142",    # L31 CR-TRUSTED-PREFIX (addendum 648)
    "20",     # L14 CR-CHECK-CAN-ANSWER (addendum of 2026-10-07)
    "88",     # L14 CR-CHECK-CAN-ANSWER
    "119",    # L14 CR-CHECK-CAN-ANSWER (logged and folded in the same act)
    "84",     # I03 HC-STALE-INPUT - attached by the F20 fold
    "90",     # I49 HC-HARNESS-REPAIR - attached by the F20 fold
    "91",     # I49 HC-HARNESS-REPAIR - attached by the F20 fold
    "92",     # I51 HC-ARCH-DRIFT - attached by the F20 fold
    "04",     # L18 CR-REGIME-REACH (addendum 616)
    "05",     # L18 CR-REGIME-REACH (addendum 616)
    "52",     # L18 CR-REGIME-REACH (addendum 616)
    "123",    # L24 CR-REGIME-LIFECYCLE — the loops registered and alarmed
    "131",    # L24 CR-REGIME-LIFECYCLE — the stores moved under data/ (addendum 634)
    "21",     # L22 CR-HUNT-BY-SHAPE — the UU finder as a module
    "34",     # L22 CR-HUNT-BY-SHAPE — the proposer ledger (budget provisional)
    "77",     # L22 CR-HUNT-BY-SHAPE — the hunt, planned / run / closed per phase
    "113",    # L22 CR-HUNT-BY-SHAPE — the screen id carries the rule
    "117",    # L25 CR-FAULT-INTAKE — the fault log's one intake door
    "121",    # L23 CR-LIVE-PATH-RESIDUE — a short fill held, never latched (addendum 628)
    "122",    # L23 CR-LIVE-PATH-RESIDUE — one live runner per venue account (addendum 628)
    #: L23 MEASURED, not reasoned, after its row and dispositions landed:
    #: `build_index()` reads 128 active CL issuances, 62 disposed, 66 not —
    #: so `UNFOLDED_CL_BASELINE = 66` already holds with CL-121/122 folded
    #: (as -eb measured and composed under the literal) and is left alone.
    "118",    # L14 CR-CHECK-CAN-ANSWER — the re-judge names each spawn by its cell (F31)
    "129",    # L17 CR-STAT-POLICY — the census is read verified, never by absence (F30)
    "132",    # DONE — the rulings sitting reads the ruling cell by its structure (F35)
    "133",    # L10 CR-GOV-READINGS — the stager names text travelling inside blocks (F36)
    "138",    # L10 CR-GOV-READINGS — a heading number struck in place is read (F41)
    "145",    # L10 CR-GOV-READINGS — a cited file resolves if a clone can carry it (F45)
    "144",    # L10 CR-GOV-READINGS — a correction in both forms is refused, a replacement named (F44)
    "148",    # L10 CR-GOV-READINGS — the stager refuses an addendum whose cited files the commit would not hold (F48)
    #: F45 MEASURED, not reasoned, with "145" disposed and CL-148 (logged by
    #: the same act through the door, cluster F48) on disk: `build_index()`
    #: reads **144 active, 80 disposed, 64 not**, max id 148. The fold's -1
    #: and the new row's +1 cancel, so `UNFOLDED_CL_BASELINE = 64` already
    #: holds and is LEFT ALONE (the L28 precedent above).
    "134",    # L14 CR-CHECK-CAN-ANSWER — two harness seeds no longer taken from the salted hash() (F37)
    "130",    # L27 CR-CROSS-ASSET-PANEL — one panel, produced, contract-checked, fit pinned (F33)
    "137",    # L30 CR-CROSS-ASSET-SCALES — the estimator's scales fitted in each input's Qn (F40)
    "149",    # L38 CR-CROSS-ASSET-COMOVEMENT — the co-movement input is a five-row mean (F49, PANEL-I2)
    #: F40 MEASURED, not reasoned, with "137" disposed and CL-149 (its sibling,
    #: logged through the door) on disk: `build_index()` reads 145 active CL
    #: issuances, 81 disposed, 64 undeclared, max 149. The fold's -1 and the
    #: new row's +1 cancel, so `UNFOLDED_CL_BASELINE = 64` already holds and
    #: is LEFT ALONE. RE-MEASURED the same afternoon after CL-150 (another
    #: session's, logged through the door) and another session's "136"
    #: disposition landed: 146 active, 82 disposed, 64 undeclared, max 150 —
    #: still 64, and neither of those two is this fold's to bank.
    #: L28 MEASURED, not reasoned, after the L28 row and the five dispositions
    #: landed: `build_index()` reads **139 active CL issuances, 75 disposed,
    #: 64 not**. So `UNFOLDED_CL_BASELINE = 64` ALREADY HOLDS with CL-25..29
    #: folded and is LEFT ALONE — this fold's -5 is cancelled by the ids other
    #: sessions logged through the F27 door since that literal was last
    #: written (CL-135..139, 142, 143) plus this session's own CL-140 and
    #: CL-141. The literal is the `-f2` session's line and its value is
    #: correct; adding a struck history entry for a number that did not move
    #: would be a false record of a change.
    "25",     # L28 CR-SELECTION-SHADOW — the judge's holdout split against R-CL-17/18 (F01)
    "26",     # L28 CR-SELECTION-SHADOW — per-fold signs recorded on every judged row (F01, addendum 620)
    "27",     # L28 CR-SELECTION-SHADOW — PBO computed and recorded, R-CL-23 (F01)
    "28",     # L28 CR-SELECTION-SHADOW — Masters' timing permutation called (F01)
    "29",     # L28 CR-SELECTION-SHADOW — the cluster is CL-29's record; its row says NOT CLOSED (F01)
    "60",     # L29 CR-EVIDENCE-IN-TREE — three cited measurements made re-runnable (F24, addendum 640)
    "99",     # L29 CR-EVIDENCE-IN-TREE — provenance.py wired, the judge reads the mechanism (F24)
    #: F42 MEASURED, not reasoned, after the "139" disposition landed (2026-10-08
    #: 14:23): `build_index()` reads **142 active CL issuances, 79 disposed, 63
    #: not**, so `UNFOLDED_CL_BASELINE = 63` ALREADY HOLDS and is LEFT ALONE —
    #: this fold's -1 is cancelled by CL-146, issued through the door since.
    "139",    # L29 CR-EVIDENCE-IN-TREE — the monitor's rho measured on the live book, never asserted (F42)
    "136",    # L14 CR-CHECK-CAN-ANSWER — the shuffle plant judged against the closed-form null, not one draw (F39)
    #: F01's REMAINDER, L32 CR-HOLDOUT-DISCIPLINE (addendum 649, and the dated
    #: note under it: the Seq row is L32, not the L31 the block was composed
    #: with). CL-25..CL-29 were folded as L28; these two were named OPEN there.
    #: Both of CL-140's rulings are now ENFORCED and not recorded, and CL-141
    #: adds the paper's own section 3.3 dominance beside the mislabelled field,
    #: which is untouched and still pinned. This fold's -2 is the whole of the
    #: UNFOLDED baseline's move to 70; nothing else travels with it.
    "140",    # L32 CR-HOLDOUT-DISCIPLINE (addendum 649)
    "141",    # L32 CR-HOLDOUT-DISCIPLINE (addendum 649)
    "147",    # L33 CR-HELD-BOOK-SERIES — the held book reads the DECLARED research series (F47)
    "151",    # L10 CR-GOV-READINGS — the Order writer moves only the cells that change (F51)
    "159",    # L34 CR-CLUSTER-STATUS — the cluster tool counts OPEN rows; known failures verified (F27)
    "166",    # L34 CR-CLUSTER-STATUS — partly folded is open work, not a failure; the intake rule (2026-10-08)
    #: F55 MEASURED, not reasoned, after the "158" disposition landed (2026-10-08
    #: ~17:20, twice, identical): `build_index()` reads **162 active CL
    #: issuances, 90 disposed, 72 not**, max id 166, so `UNFOLDED_CL_BASELINE =
    #: 72` ALREADY HOLDS and is LEFT ALONE — this fold's -1 is cancelled by
    #: CL-165 and CL-166, issued through the door since 72 was written, net of
    #: one other session's disposition, none of it banked here.
    "158",    # I25 HC-DUPLICATE-ORDERS — one live work order per condition, held at admission (F55)
    "157",    # L37 CR-OPPORTUNITY-STAGE — a blank slot convicts no stage; the stage counts are re-read nightly by name (F54)
    #: F02 GATES-THAT-CANNOT-FAIL, L39 CR-GATES-CAN-FAIL (2026-10-08). The
    #: literal above moved 66 -> 60 by exactly these six, measured.
    "01",     # L39 CR-GATES-CAN-FAIL — g2 stamped a ranking score that gates nothing (addendum 621)
    "02",     # L39 CR-GATES-CAN-FAIL — seven doors; drawdown_envelope retired, R-CL-31 re-raise (addendum 622)
    "03",     # L39 CR-GATES-CAN-FAIL — the stale share in shadow on every judged row (addendum 623)
    "13",     # L39 CR-GATES-CAN-FAIL — discrimination asked of the REAL judge on one population (mc_f02_gates leg J)
    "128",    # L39 CR-GATES-CAN-FAIL — the "never" branch declared, no verdict moved
    "165",    # L39 CR-GATES-CAN-FAIL — haircut_sharpe no longer raises past z ~ 8.3 (logged and fixed by F02)
    "153",    # L35 CR-EXECUTOR-WRITES — the executor's writes survive readers; a rewound store never re-runs a command (F52, addendum 660)
    "150",    # L40 CR-FORWARD-JUDGE — the forward stage's standing judge: T-R7 dial demote, R-CL-16 stop-out, T-R14 retire on an ABSENT edge check; CUSUM leg unwired (F50)
    "162",    # L40 CR-FORWARD-JUDGE — a falling score's lesson names T-R14's re-check; decay filed only on a confirmed retirement (F50)
    "169",    # L40 CR-FORWARD-JUDGE — an act after the day's first cycle reaches the verdict ledger as a superseding row; a hold never supersedes (F50, logged by F20)
    "199",    # L40 CR-FORWARD-JUDGE — the forward stop-out reads R-CL-16's limit recorded at creation; a non-positive-mean refusal asks the edge check (F50, R-F50-4, ruled with CL-172)
    #: F53 MEASURED, not reasoned (2026-10-08 ~17:35, session -5b, twice,
    #: identical, before the "154" disposition): `build_index()` reads **164
    #: active CL issuances, 103 disposed, 61 not**, max id 168. The +1 over the
    #: literal is CL-168, logged through the door by this fold; disposing "154"
    #: cancels it, so `UNFOLDED_CL_BASELINE = 60` HOLDS and is LEFT ALONE —
    #: nothing banked, nobody else's row counted.
    "154",    # L36 CR-MILESTONE-SCORE — each Stage-1 exit measure read nightly from its own record; UNMEASURED never a fail (F53)
    "164",    # L41 CR-ISUS-PROXY-FIDELITY — the research proxy states its basis and is measured against its trade route in shadow; the scoring series is R-F57-1 (F57)
    "160",    # L43 CR-DONE-CREDIT — a done-claim naming a file no commit holds is never verified; a same-day commit naming the claim is preferred; every credit states its basis (F56)
    "163",    # L14 CR-CHECK-CAN-ANSWER — component 41 reads the judge's own record, not the T2 gate's; 20 plants fire, 0 false alarms (F20)
    "170",    # I09 HC-READ-ATTEST — the telemetry periods and the harness ledger's grounding stream past the 20,000-row cap (logged and fixed by F20)
    #: F59 MEASURED, not reasoned (2026-10-09, twice, identical, before the
    #: "168" disposition): `build_index()` reads **167 active CL issuances,
    #: 107 disposed, 60 not**, max id 171, and **59 not** after. The +1 over
    #: the literal is CL-171, logged through the door by this same fold (the
    #: expanding regime-estimation window, cluster F60); disposing "168"
    #: cancels it, so `UNFOLDED_CL_BASELINE = 59` HOLDS and is LEFT ALONE —
    #: nothing banked, nobody else's row counted. Seq coordinated with -29,
    #: which took L43.
    "168",    # L42 CR-REGIME-PROPOSALS — D7's first Stage-1 class gets a generator; both heads score from market data (F59)
    "146",    # L44 CR-REGISTER-SHAPE — the registers' shape read, snapshotted and repaired row by row; the writer located in Obsidian's own code (F46)
    "161",    # L44 CR-REGISTER-SHAPE — the CL-28/CL-107 claim refuted; the three bare-pipe rows escaped under R-F46-2 (F46)
    "174",    # L19 CR-LIVE-ORDER-PATH — the venue-held stop / exit; the exit-design ruling owed (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "175",    # L19 CR-LIVE-ORDER-PATH — classify_outage uncalled, no neutral probe (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "176",    # L19 CR-LIVE-ORDER-PATH — the cash ledger leg (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "179",    # L19 CR-LIVE-ORDER-PATH — IBKR's client-id echo (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "177",    # L12 CR-FORWARD-EXPOSURE — zero-fill corroboration (CL-71's part) (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "178",    # L12 CR-FORWARD-EXPOSURE — no alert reads lifecycle ERROR/HALT (CL-89's part) (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "180",    # L23 CR-LIVE-PATH-RESIDUE — OVERFILLED has no owner (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "181",    # L23 CR-LIVE-PATH-RESIDUE — the race harness and triangle CHECK repairs (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "182",    # L04 CR-BARCLOSE-OWNER — venue session calendars (= L31 (a)) (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "183",    # L31 CR-TRUSTED-PREFIX — 134 legacy _ohlcv sidecars (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "184",    # L03 CR-BOUNDARY-OWNER — the screen's span, development_bars (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "185",    # L03 CR-BOUNDARY-OWNER — loop_kk_queue's raw-bar boundary (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "186",    # L33 CR-HELD-BOOK-SERIES — five SERIES_SPEC hand readers (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "187",    # L41 CR-ISUS-PROXY-FIDELITY — the held book's ISUS co-movement series (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "188",    # L41 CR-ISUS-PROXY-FIDELITY — R-F57's pre-registered experiments (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "189",    # L09 CR-SCREEN-CORE — four undeclared shape statistics; its YES ruling stays owed (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "190",    # L22 CR-HUNT-BY-SHAPE — the shape hunt reached by no loop (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "191",    # L28 CR-SELECTION-SHADOW — CL-29's leak reading on real pairs (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "192",    # L28 CR-SELECTION-SHADOW — R-CL-18's rolling holdout (= L32 (c)) (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "193",    # L32 CR-HOLDOUT-DISCIPLINE — retire stochastic_dominance (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "194",    # L24 CR-REGIME-LIFECYCLE — regime input staleness ungraded (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "195",    # L42 CR-REGIME-PROPOSALS — the proposal sweep unscheduled (logged before addendum 665's ruling, folded onto the reopened row; addendum 672)
    "197",    # L45 CR-EXECUTION-DELAY — how fast we trade, computed from the journal (F63, addendum 674)
    "228",    # L45 CR-EXECUTION-DELAY — the IBKR leg's FILL row carries the venue's own execution time (F63 second fold, addendum 750)
    "278",    # L45 CR-EXECUTION-DELAY — T2's fill wait sees an IBKR fill from the same status read; fixed inside the CL-228 fold (F63, addendum 750)
    "171",    # L46 CR-REGIME-WINDOW — the live labeller's threshold sample bounded at R-EST-5's selected depth; the labeller's version travels with its records (F60, addendum 679)
    "55",     # L47 CR-TRIAL-SLOTS — a trial's regime label is the FILTERED composition of its window, naming its labeller (F06, addendum 680)
    "78",     # L47 CR-TRIAL-SLOTS — a trial's cluster is the measured, batch-scoped ONC id, written at resolution (F06, addendum 680)
    "200",    # L47 CR-TRIAL-SLOTS — the judged row logs the clustering method that RAN (F06, logged and folded by the same act, addendum 680)
    #: F58 MEASURED (2026-10-12, twice, identical, build_index() with HEAD's
    #: dispositions): 207 active, max id 211; 50 without a disposition before
    #: "167", 49 after. Of those, CL-208..210 ~~are another session's logs not
    #: yet banked~~ were logged by the F02 fold, which banked them (net +1) in
    #: b11f212 — struck 2026-10-12, same day, by addendum 687's dated note —
    #: and CL-211 is this fold's own log: +1 logged, -1 disposed,
    #: so UNFOLDED_CL_BASELINE is LEFT ALONE, nothing banked for anyone.
    "167",    # L52 CR-LIVE-STORES — 151 live stores out of git at their paths; D/E history on evidence/live-stores; the residual guard (F58, addendum 687)
    "85",     # L48 CR-HARNESS-HYGIENE — the planted judge's writes are fenced to its scratch, refused and recorded (F22, addendum 681)
    "86",     # L48 CR-HARNESS-HYGIENE — every loop watches every file it loads, incl. package __init__ and path loads (F22, addendum 681)
    "102",    # L48 CR-HARNESS-HYGIENE — the broker probe sets two values in place and keeps every comment (F22, addendum 681)
    "112",    # L48 CR-HARNESS-HYGIENE — the determinism test no longer asserts exclusive use of the shared counter (F22, addendum 681)
    "156",    # L48 CR-HARNESS-HYGIENE — the fx-isolation test asserts the relation, not a live count (F22, addendum 681)
    "201",    # L48 CR-HARNESS-HYGIENE — the emit counter cannot reset; only render_l mints it, after the gate (F22, logged and folded by the same act)
    "204",    # L48 CR-HARNESS-HYGIENE — a gate run writes scratch; a record is created exclusively, never replaced (F22, logged by F06)
    "205",    # L49 CR-ARTIFACT-RECORDS — every commit and the working tree read for a committed record losing a word; a gate re-run never replaces its record (F66)
    "65",     # L50 CR-CAPITAL-FRAMEWORK — addendum 665's CL-65 decisions wired: L from one dated config, the SESOI a label, forward costs all-in at the deployed size (F02)
    "172",    # L50 CR-CAPITAL-FRAMEWORK — the per-strategy rungs retired; the BOOK ladder steps against L from each venue's high point (F02)
    "196",    # DONE — the rulings sitting reads a ledger RULINGS paragraph clause by clause (F35, addendum 676)
    "231",    # DONE — a RULINGS cue before a colon governs every "; "-separated item of its series (F35, addendum 747)
    "06",     # L51 CR-COST-INPUT — a pass T2 cannot price records its registration need at creation (F10)
    "09",     # L51 CR-COST-INPUT — volume_spike's position is an exposure; cost per trip, not per bar (F10)
    "14",     # L51 CR-COST-INPUT — RULED: the toll stays 1.0; its defect was the cost input (F10, 665)
    "17",     # L51 CR-COST-INPUT — registry first via T2's oracle; fallback by asset class, not bucket (F10)
    "152",    # G37 CP-FEE-FLOOR — RULED a duplicate; the drift reader half built in L51 (F10, 665)
    "198",    # L51 CR-COST-INPUT — the drift reader joins by registry identity (F10)
    "39",     # L53 CR-DATA-GATE — station 1 GATES through checks carrying sub-ruling 1's evidence; tradeable is the screened status (F03)
    "40",     # L53 CR-DATA-GATE — CL-40's five-step repair, step 1 watch-only; the MXNZAR void honoured by intake, T0 and T1 (F03)
    "41",     # L53 CR-DATA-GATE — the MinBTL variant cap on the holdout span and the tiered park line (F03)
    "54",     # L53 CR-DATA-GATE — the remedy routes walked; every park recorded with its route (F03)
    "208",    # L54 CR-FORWARD-COST-BASIS — T2 (c) per fill vs round trip / 2 within R-F68-1; T-R7 in round trips (F68)
    "209",    # L54 CR-FORWARD-COST-BASIS — the budget floor from the registry at each size, not a flat-fee table (F68)
    "210",    # L54 CR-FORWARD-COST-BASIS — T-R14's threshold named break-even, never SESOI (F68)
    "225",    # L54 CR-FORWARD-COST-BASIS — (c) reads its lower side and the uncertain level beside the flat, never deciding (F68 second fold, addendum 709)
    "258",    # L54 CR-FORWARD-COST-BASIS — the fidelity reading has readers; only a decisive venue reading pages (F68 third fold, addendum 740)
    "276",    # L54 CR-FORWARD-COST-BASIS — a venue fill's realised cost defined, written and read by T2 at the pilot size (F68 fourth fold, addendum 744)
    "227",    # L66 CR-FILL-CAPTURE-LOOP — the fill capture is a standing loop and its run record is the book's coverage (F72, addendum 749)
    "211",    # L55 CR-GHOST-IDENTITY — a process is a loop only when the file the interpreter executes is that loop's script under ROOT, re-checked at the kill (F69)
    "49",     # L56 CR-LOOP-RECORD — the judged row carries its performance profile, recorded and selecting nothing (F09)
    "69",     # L56 CR-LOOP-RECORD — every progress row and log line says WHEN and WHICH; the judge is journaled write-ahead (F09)
    "87",     # L56 CR-LOOP-RECORD — one reader gives the full judgement record; a dead run's open judge is recovered (F09)
    "11",     # L57 CR-SHAPE-MAP — the four non-price families hunted only where their mechanism and data apply (F04)
    "23",     # L57 CR-SHAPE-MAP — VRP and low volatility hunted as rules; carry excluded with its reason (F04)
    "30",     # L57 CR-SHAPE-MAP — shape-family-map-2 files the RULE's family in the KC4 pool (F04)
    "31",     # L57 CR-SHAPE-MAP — a further variant of a theme runs only by a dated admission (F04)
    "44",     # L57 CR-SHAPE-MAP — the closed set per theme, two variants per instrument (F04)
    "207",    # L59 CR-COST-BLOCK-UNIT — a PRICED block's round trip was the BUY leg; both legs resolved and published, the 2 x BUY fix refuted at up to 17.9477% (F10)
    "215",    # L48 CR-HARNESS-HYGIENE — station 1 keyed by (date, root); each no-op drive in its own world, fenced, I5 HERMETIC; eight planted park rows VOID (F22)
    "218",    # L48 CR-HARNESS-HYGIENE — the no-op gate normalises exactly each version's own source digest, so a comment-only edit reads GREEN (F22)
    "233",    # L48 CR-HARNESS-HYGIENE — the counterfactual re-judge judges every cell inside the write fence; a refused cell's verdict is withheld (F22, addendum 762)
    "234",    # L48 CR-HARNESS-HYGIENE — the store freeze replaces every looked-up name; a tripwire proves no data/ read got past it (F22, addendum 762)
    "236",    # L48 CR-HARNESS-HYGIENE — lineage rows name their writer; the 3,190 planted rows are VOID, hash-checked (F22, addendum 762)
    "244",    # L48 CR-HARNESS-HYGIENE — a running loop is replaced only onto committed code that passes a preflight (F22, addendum 762)
    "288",    # L48 CR-HARNESS-HYGIENE — HC.daemon_code names a hold the deploy gate began today (F22, addendum 762, a check repair)
    "290",    # L48 CR-HARNESS-HYGIENE — the fence's coordination mode allows CPython's bytecode temp write; fixed in the build that found it (F22, addendum 762)
    "289",    # L48 CR-HARNESS-HYGIENE — the fence's bytecode exemption covers CPython's .pyc.<id> temp write and __pycache__ mkdir, both modes (F22, addendum 762, a check repair)
    "155",    # L70 CR-COMMIT-ROUTE (addendum 535 held as one block written twice, a check repair; F21 second fold, addendum 776)
    "238",    # L70 CR-COMMIT-ROUTE (a blob commit merges into the working tree or records what it lacks; reverts refused; F21 second fold, addendum 776)
    "241",    # L70 CR-COMMIT-ROUTE (safe_commit --repo commits the vault; F21 second fold, addendum 776)
    "275",    # L70 CR-COMMIT-ROUTE (the census before landing, on the commit's own tree; F21 second fold, addendum 776)
    "302",    # L70 CR-COMMIT-ROUTE (the dry-run pin; F21 second fold, addendum 776)
    "304",    # L70 CR-COMMIT-ROUTE (the route question reads the vault, a check repair; F21 second fold, addendum 776)
    "303",    # L49 CR-ARTIFACT-RECORDS (the old census reads declarations through _declared; fixed by the F21 second fold, addendum 776, a check repair)
    "309",    # L70 CR-COMMIT-ROUTE (the UNSYNCED record reads working-tree commits only and follows HEAD; logged and fixed by the F21 second fold, 808c3a4, addendum 776's dated note)
    "212",    # L58 CR-DATA-ACTS — the pre-sample block store and CL-41 (i)'s counted re-judgement; route 2 takeable where vendor history exists (F70, addendum 695)
    "213",    # L58 CR-DATA-ACTS — vendor split records applied on read where the data confirm them; the refetch act run (F70, addendum 695)
    "243",    # L58 CR-DATA-ACTS — a fresh .US intraday split read at its matched bar from the first session, or held, never served raw (F70 second fold, addendum 711)
    "261",    # L58 CR-DATA-ACTS — a witness carrying the split itself holds a young record and never decides it (F70 follow-up, CL-261)
    "271",    # L58 CR-DATA-ACTS — a print from the other side of an applied split is deleted, never served (F70 follow-up, logged and FIXED)
    "272",    # L58 CR-DATA-ACTS — a split beside a move of its own size can be placed off: a stated LIMIT, P1 refuted (F70 close, R-CL272-1)
    "273",    # L58 CR-DATA-ACTS — the seam reading's thin-session breakdown: RULED A, a stated LIMIT (addendum 737)
    "274",    # L58 CR-DATA-ACTS — F70's S6 accepts a fail-closed refusal between 1x and 2x its line (F70 close, FIXED)
    "120",    # L68 CR-RESTATED-CACHES - every cache sidecar and judged row names the bytes it stood on; the vintage ledger locates a restatement by year (F29, addendum 761)
    "315",    # L72 CR-SESSION-ACCOUNTABILITY - the verifier's A check no longer reads an evidence@ token as a cited code commit (F91, FIXED d021d01)
    "305",    # L72 CR-SESSION-ACCOUNTABILITY - who owns a cluster, the door's owner rule, the hand-off verifier, HC.governance.assignments (F91, addendum 785)
    "314",    # L72 CR-SESSION-ACCOUNTABILITY - the `ruled` event and RULED_UNHELD (F91, RULED addendum 792, built 2ac5e37)
    "323",    # L72 CR-SESSION-ACCOUNTABILITY - the nightly's estate-copy guard no longer rebinds `live` (F91, FIXED 2ac5e37)
    "324",    # L72 CR-SESSION-ACCOUNTABILITY - the verifier reads the fault log's path without importing the door, HC-39d (F91, FIXED 2ac5e37)
    "325",    # L72 CR-SESSION-ACCOUNTABILITY - the verifier's T reruns the selection in a worktree of HEAD (F91, FIXED dd743f3)
    "337",    # L72 CR-SESSION-ACCOUNTABILITY - the T verdict names every red with its reading (F91, FIXED 7cf7e00)
    "338",    # L72 CR-SESSION-ACCOUNTABILITY - each close's HEAD copy of a test file has its own name, created exclusively (F91, FIXED 0531819)
    "339",    # L72 CR-SESSION-ACCOUNTABILITY - a heading heads the cluster that is its subject, never one it mentions (F91, FIXED 5555970)
    "340",    # L72 CR-SESSION-ACCOUNTABILITY - a pytest run that died mid-run is a named verdict, the test it died in named (F91, FIXED 1b0aa1d)
    "335",    # L72 CR-SESSION-ACCOUNTABILITY - the register ratchet reads the vault at the commit pinned beside its literal (F91, R-CL335-1 RULED addendum 819, FIXED 2f9ca52)
    "343",    # L72 CR-SESSION-ACCOUNTABILITY - a mis-issued cluster key is withdrawn to a successor that must hold its rows (F91, FIXED 2f9ca52)
    "344",    # L72 CR-SESSION-ACCOUNTABILITY - the verifier's T selects tests imported as from-package-import-module (F91, FIXED 0fcfb3c)
    "347",    # L72 CR-SESSION-ACCOUNTABILITY - an undated addendum heading is dated, never read as current (F91, FIXED 02e236b)
    "350",    # L72 CR-SESSION-ACCOUNTABILITY - progress is the owner's commit, R5 (F91, R-F91-2 RULED addendum 829, FIXED fb163d5)
    "355",    # L72 CR-SESSION-ACCOUNTABILITY - --close on an already-closed assignment reports and writes nothing (F91, FIXED 1b431e3)
    "356",    # L72 CR-SESSION-ACCOUNTABILITY - a released claim waiting on a ruling is not RELEASED_OPEN (F91, FIXED 1b431e3)
    "342",    # L72 CR-SESSION-ACCOUNTABILITY - one vault resolver with a census; the close's HEAD rerun and the release gate read a committed vault copy (F100, RULED addendum 845)
    "363",    # L25 CR-FAULT-INTAKE - one register read per door call and per cluster view; the door proposes once (F27, prod-49, 2026-10-23)
    "292",    # L68 CR-RESTATED-CACHES - the source identity is asked of the data layer, never re-derived beside the live cache (F29 follow-up, FIXED, 8020622)
    "285",    # L58 CR-DATA-ACTS - the pre-sample block records the series it was cut against and the seam is re-read against the series now (CL-285, F70 close)
    "216",    # L61 CR-COST-NOTIONAL-BASIS — a measured block says where its figure is true, reads the row's map, declares a touch figure a lower bound; the carry starts from the figure's size (F10)
    "217",    # L61 CR-COST-NOTIONAL-BASIS — the measurement grid contains the coverage grid and both decision notionals, checked (F10)
    "222",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — an edge backtest prices with the run's own known_by; a point-in-time run counts its refuted bars (F10, addendum 753)
    "223",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — kappa measured from Kraken's public tape; the touch charge stands on it, clean lower bound 0.35 on majors (F10, addendum 753)
    "224",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — an unregistered US equity derived by the registry's rule, floored at commission + one tick (F10, addendum 753)
    "229",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — the ISUS v2 texts that contradicted the ruled CORRECTION, struck in place (F10, addendum 753)
    "281",    # L69 CR-US-EQUITY-SPREAD-POINT — the liquid US spread point: a live one-tick floor under a quote-measured point; AMD / CHRW v1 -> v2 a CORRECTION (F81, session prod-07)
    "18",     # L62 CR-BREADTH-AND-THEME — the ruled effective rank recorded yearly with its sd; never-fall read on cluster representatives (F13)
    "32",     # L62 CR-BREADTH-AND-THEME — the theme coverage map: which return sources the estate captures, and why not the rest (F13)
    "33",     # L62 CR-BREADTH-AND-THEME — reachability derived from per-theme routes and the permission owners, never asserted (F13)
    "35",     # L62 CR-BREADTH-AND-THEME — R2's two conjuncts measured; every hunted family dated in the admission register (F13)
    "98",     # L62 CR-BREADTH-AND-THEME — F04's variant cap named to the protocol lens, P6.2 reached (F13)
    "220",    # L62 CR-BREADTH-AND-THEME — a constant stream is excluded from every breadth figure and named (F13)
    "226",    # L23 CR-LIVE-PATH-RESIDUE — every order in flight asked for by id each cycle, within the venue call counter's headroom (F28)
    "256",    # L23 CR-LIVE-PATH-RESIDUE — Kraken sync_order reads once; a non-answer is PENDING_LOOKUP, never KeyError (F28)
    "257",    # L23 CR-LIVE-PATH-RESIDUE — the client-id lookup answers from the listing row; a non-answer is never booked (F28)
    "219",    # L64 CR-CROSS-RULE-AND-PUBLISHED — KC4's bar counts every rule the plan admits on the instrument (F08)
    "249",    # L64 CR-CROSS-RULE-AND-PUBLISHED — the UU finder files a published effect PUBLISHED, dated (F08)
    "230",    # L63 CR-KILL-SWITCH-READING — a missing GLOBAL switch file reads stopped, a missing scoped one never fired (F73, addenda 705/710)
    "250",    # L63 CR-KILL-SWITCH-READING — F4-1 can fail when a monitor fires without writing the switch, a §46.3 repair (F73)
    "251",    # L63 CR-KILL-SWITCH-READING — the watcher, the alert rule and c46 read the switch through the bot's reader (F73)
    "252",    # L63 CR-KILL-SWITCH-READING — a non-object body or a non-boolean enabled reads CORRUPTED (F73)
    "260",    # L63 CR-KILL-SWITCH-READING — a monitor fire pages by its condition, never "unnamed" (F73)
    "248",    # L65 CR-BREADTH-RECORD-SCHEDULED — R5's yearly record taken by the nightly on the first night due, anchored, write-once, point in time (F77, addendum 712)
    "232",    # L49 CR-ARTIFACT-RECORDS - working files in a scratch run, a record set published whole (F66 second fold)
    "235",    # L49 CR-ARTIFACT-RECORDS - the in-place census counts write sites (F66 second fold)
    "237",    # L52 CR-LIVE-STORES - the class table is read against the tree nightly; the ignore block takes stores born after the act (F58 second fold, addendum 706; banked here, addendum 719)
    "240",    # L52 CR-LIVE-STORES - the floor file is read and written only under its lock (F58 second fold, addendum 706; banked here, addendum 719)
    "202",    # L60 CR-RETURN-UNITS - disposed by F64 (addendum 696) and never banked here; banked by addendum 719 so the set equals the folded set
    "242",    # L26 CR-GOV-CITED-RULINGS - disposed by F25 (addendum 713) and never banked here; banked by addendum 719
    "264",    # L52 CR-LIVE-STORES - a deleted D/E store reads `lost`, never GREEN; FIXED in the same build (addendum 719)
    "265",    # L52 CR-LIVE-STORES - a lost ask rung is rebuilt by replay under the ledgers' high-water mark (ruled 728, addendum 731)
    "270",    # L52 CR-LIVE-STORES - a plant-caused stand-down lifts after a clean 28-day window (ruled 728, addendum 731)
    "253",    # L52 CR-LIVE-STORES - the dated universe snapshots class E under one family ignore pattern (ruled 734, addendum 736)
    "262",    # L49 CR-ARTIFACT-RECORDS - the fold's own new gate declared, the backlog test GREEN (F66 ratification, 2026-10-15)
    "263",    # L49 CR-ARTIFACT-RECORDS - the gate's HEAD plant pinned to the pre-fold commit (F66 ratification, 2026-10-15)
    "255",    # L49 CR-ARTIFACT-RECORDS - the census reaches every directory, argv paths and redirect gates (F66 last row, 2026-10-15)
    "254",    # L57 CR-SHAPE-MAP - the theme cap 2 -> 8, RULED by Hussain (addendum 723), built (addendum 725)
    "269",    # L64 CR-CROSS-RULE-AND-PUBLISHED - earlier looks by effective breadth (built addendum 720; logged and FIXED, addendum 725)
    "267",    # L63 CR-KILL-SWITCH-READING — a UTF-8 BOM is decoded before parsing (F73, addendum 727)
    "268",    # L63 CR-KILL-SWITCH-READING — the live loop re-reads a bad switch once before halting (F73, addendum 727)
    "266",    # L62 CR-BREADTH-AND-THEME — an addition-only act is never a never-fall FALL; the statistic unchanged (CL-266, ruled in addendum 729, built in 730)
    "259",    # L62 CR-BREADTH-AND-THEME — the breadth reader stands on the newest ADJUSTED cached file and names it (`series/adjusted_source.py`, F13, session prod-8a, 2026-10-16).
              # MEASURED, not reasoned, on the working tree (vault 51ad8f9 plus peers' uncommitted rows CL-231 FIXED, CL-278, CL-279): this file's filter
              # read 48 undeclared against prod-c5's 47 — the -1 is "259" (this fold), the +1s are CL-278 (a peer's logged fault, its session's to raise)
              # and CL-279 (logged through the door by this fold, OPEN in F47). Net for this fold: 0; the literal is a peer's line and is not touched here.
    "279",    # L33 CR-HELD-BOOK-SERIES — both money-path readers stand on the newest ADJUSTED source by its own record (CL-279, ruled in addendum 751; built by prod-e0, 2026-10-17, addendum 777)
    "282",    # L79 CR-NON-US-EQUITY-COST - an unregistered non-US equity is derived per exchange on CL-224's footing (built by prod-e0, 2026-10-19, addendum 811)
    "300",    # L79 CR-NON-US-EQUITY-COST - the fx crosses' USD 2.00 is a floor, v3 restated over v2 as a CORRECTION (built by prod-e0, 2026-10-19, addendum 811)
    "284",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — creation's LIQUID_TICK case removed (CL-284, ruled in addendum 765; built by prod-07, 2026-10-17): a quote record where one exists, else the thin rule regardless of volume
    "306",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — the gate's clean kappa subset has one owner (kappa_estimate.clean_subset) and I9 cannot pass on no bound (CL-306, prod-07, 2026-10-17)
    "42",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - the spawn door reads the ruled route vocabulary: three OPEN, two SHUT, three UNRULED (F05, addendum 781)
    "43",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - the route is a FIELD of the frozen record, the KC4 row and the judged row; folds by route read a key (F05, addendum 781)
    "47",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - the three senses of mechanism stated once; the glossary carries the creation terms (F05, addendum 781)
    "56",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - F20's regime weight VALUES frozen on the birth record, fitted in sample before the spawn (F05, addendum 781)
    "143",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - mech-v3 (addendum 759) and the permission refuses an unlisted family instead of raising (F05, addendum 781)
    "310",    # L71 CR-SPAWN-ROUTE-AND-EDGE-MAP - mech-v4 (addendum 779): every spawned family resolves under the judge's key (F05, addendum 781)
    "311",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS — the kappa collector is the standing loop `kappa_collector` under the daemon manager, its store a run a day, I9 dated (CL-311, prod-07, 2026-10-17)
    "291",    # L74 CR-WORK-ORDER-RETIREMENT — the declared condition->CL key; a keyed DONE retires with proof, a FALSE DONE is named (F86, prod-8a, 2026-10-19)
    "293",    # L74 CR-WORK-ORDER-RETIREMENT — I54's close offered to every OPEN order with no live row (F86, prod-8a, 2026-10-19)
    "294",    # L74 CR-WORK-ORDER-RETIREMENT — the order id is the filing night plus the condition hash; a row closes by condition (F86, prod-8a, 2026-10-19)
    "296",    # L74 CR-WORK-ORDER-RETIREMENT — a CLOSED condition that returns is re-raised by the inlet's own persistence after the close (F86, prod-8a, 2026-10-19)
    "312",    # I12 HC-WIRED-REACH — the citation scan reads a SITE, never a sentence; a declared name is reached only by a reference in the closure (F20, prod-2f, 2026-10-19)
    "206",    # L76 CR-LIBRARY-RULE-FIDELITY — the martingale grid reads only what the rule reads; the family PARKED as untestable under E13 by R-F67-1 (F67, prod-7a, addendum 801)
    "297",    # L76 CR-LIBRARY-RULE-FIDELITY — the EMA cache serves an entry only to the series it was computed from (F67, prod-7a, addendum 801)
    "307",    # F35 DONE (no register row; built on CL-89's done sitting) — the ruling writer closed: HEAD-lag commit, the commit route, notes read; its first live run (F35, prod-07, 2026-10-19)
    "313",    # F35 DONE (no register row) — a ruling that names no owner is anchored or listed RULED, OWNED BY NO ROW; the writer composes the door's draft (F35, prod-07, 2026-10-19)
    "239",    # F74 DONE (no register row) — every standing red owned by node id or fixed (F74, prod-f7, 2026-10-19)
    "316",    # F74 DONE (no register row) — the scenario declines re-read, harvest NIL (F74, prod-f7, 2026-10-19)
    "319",    # F74 DONE (no register row) — R-COV-18 recorded and promoted IN_FORCE (F74, prod-f7, 2026-10-19)
    "318",    # F74 DONE (no register row) — R-F74-2 RULED (addendum 808): P3.1 names CL-191, CL-305 is K09 (F74, prod-f7, 2026-10-19)
    "317",    # F74 DONE (no register row) — R-F74-4 RULED (addendum 815): the loader reconciles, clash drops declared (F74, prod-f7, 2026-10-19)
    "334",    # F97 DONE (no register row) — the scorecard workbook retired from the tester (F97, prod-f7, 2026-10-19)
    "320",    # F74 DONE (no register row) — R-F74-3 RULED (addendum 809): both spellings read, ENTITLEMENT, G01 re-affirmed (F74, prod-f7, 2026-10-19)
    "321",    # F74 DONE (no register row) — the stale-input scan sets aside a write target (F74, prod-f7, 2026-10-19)
    "298",    # L78 CR-CREATION-E-FORM — the creation loop records the Section E form on every judged row and the spawn basis, assessed in shadow, gating nothing (F88, prod-7a, addendum 807)
    "329",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - creation's fx floor on the registry's minimum form, 8.0 not 8.4 (CL-329, prod-07, 2026-10-19)
    "328",    # F92 DONE (no register row) - every hunted family's candidate carries an R1 basis; the two late reasons labelled, numbers pinned to the Section E library (F92, prod-7a, addendum 813)
    "332",    # G10 CP-PAPER-SIG - the remedy dropped: T2 restates the fx minimum at the deployed size, paper carrying it too counts it twice (F95, prod-07, 2026-10-20)
    "345",    # G10 CP-PAPER-SIG - the class figure's full spread a side, logged and folded in one act (F95, prod-07, 2026-10-20)
    "283",    # G25 CP-TIER-LADDER - the fee-ladder test derives its past-the-window date from the newest measured row, never a fixed date (F83, FIXED 9e88469)
    "336",    # FOLDED_DONE - every in-place store write under the standing loops is written whole through durable_replace, pinned by the census (F98, addendum 832)
    "351",    # FOLDED_DONE - the cache pair publishes through a redo journal, never in place; a mixed pair is a miss; loop readers share delete (F98, addendum 847)
    "301",    # F90 DONE (no register row) - paper charges a spot metal its own registered schedule; one without stays blocked (R-F90-1, RULED addendum 831; F90, prod-7a, addendum 834)
    "352",    # F90 DONE (no register row) - a spot metal resolves to its CMDTY contract, never searched as a stock; every search row proves its contract (F90, prod-7a, addendum 834)
    "346",    # F101 DONE (no register row) - the evidence sizer nets the deployed per-fill fixed fee before sizing (F101, prod-07, addendum 840)
    "354",    # F35 DONE (no register row) - the sitting test reads the watch block alone, ids at word boundaries (CL-354, prod-07, addendum 842)
    "349",    # L14 CR-CHECK-CAN-ANSWER - the batch-station monitors read the station's footprint on the newest run, never a file's existence; CL-119's defect, L14 item (d) (F20, prod-07, 2026-10-22)
    "357",    # L48 CR-HARNESS-HYGIENE - the emitter test plants its own chain; what qualifies as learning is CL-381 (F22 fourth fold, prod-2f, 2026-10-23)
    "358",    # L48 CR-HARNESS-HYGIENE - a copy carries its own repository; no harness hands a child the live GIT_DIR; census at zero (F22 fourth fold, prod-2f, 2026-10-23)
    "365",    # L48 CR-HARNESS-HYGIENE - a change no gate ran on reads UNGATED, never PASS (F22 fourth fold, prod-2f, 2026-10-23)
    "366",    # L48 CR-HARNESS-HYGIENE - a selected gate without a known verdict reads INCOMPLETE (F22 fourth fold, prod-2f, 2026-10-23)
    "371",    # L48 CR-HARNESS-HYGIENE - the provenance test keys its write time on content, never an export's mtime (F22 fifth fold, prod-2f, 2026-10-23)
    "383",    # L48 CR-HARNESS-HYGIENE - the done-index tests compare a commit by identity, never by its abbreviation (F22 sixth fold, prod-2f, 2026-10-23)
    "370",    # L48 CR-HARNESS-HYGIENE - the release gate compares base and candidate in one run, R-CL244-12 as ruled (F22 seventh fold, prod-2f, 2026-10-23)
    "391",    # L48 CR-HARNESS-HYGIENE - the write fence reads a long-path-prefixed write as the file Win32 opens (F22 eighth fold, prod-2f, 2026-10-26)
    "392",    # L48 CR-HARNESS-HYGIENE - the suite's store guard reads a write by the identity of its folders, not its spelling (F22 ninth fold, prod-2f, 2026-10-26)
    "417",    # L48 CR-HARNESS-HYGIENE - the write fence reads a write its spellings refuse by folder identity, confirmed, then re-read (F22 tenth fold, prod-f7, 2026-10-28, addendum 946)
    "420",    # F91 CR-SESSION-ACCOUNTABILITY - a self-declared proof commit off HEAD is evidence, never a lost landing (F91 / CL-420, prod-18, aa920f55)
    "390",    # L49 CR-ARTIFACT-RECORDS - the census reads a declaration key through one resolver, so a root writer can be declared (F66, prod-07, addendum 881)
    "388",    # L72 CR-SESSION-ACCOUNTABILITY - row_moved moves one row's accountability between clusters, so a ruled re-cluster no longer leaves the old cluster unclosable (F91, prod-18, 2026-10-26)
    "400",    # L72 CR-SESSION-ACCOUNTABILITY - the hand-off verifier reads a ruled live store LIVE and names it, never "not at HEAD" (F91 / CL-400, prod-18, 2026-10-26)
    "369",    # L23 CR-LIVE-PATH-RESIDUE - the lock, switch, journal and state resolve under the code's own live root; orders only from the registered live root (F105, prod-8a, addendum 865)
    "373",    # L23 CR-LIVE-PATH-RESIDUE - paper: no credential, no order method, its own switch and lock (F105, prod-8a, addendum 865)
    "374",    # L23 CR-LIVE-PATH-RESIDUE - the probe's live leg refuses off the registered root and holds the account lock (F105, prod-8a, addendum 865)
    "375",    # L23 CR-LIVE-PATH-RESIDUE - estate copies are scrubbed of arms, .env and holder records (F105, prod-8a, addendum 865)
    "372",    # L82 CR-CODE-IDENTITY - the ledger reader survives a key it does not know and counts it (F107, prod-c5, addendum 866)
    "376",    # L82 CR-CODE-IDENTITY - every nightly run records its code identity and keeps its uncommitted bytes (F107, prod-c5, addendum 866)
    "377",    # L82 CR-CODE-IDENTITY - every receipt is claimed by its writing process; the record names the writer (F107, prod-c5, addendum 866)
    "382",    # F35 DONE (no register row) - the ruling writer binds the row's own quote and refuses when it cannot read one (prod-07, addendum 876)
    "368",    # L52 CR-LIVE-STORES - the nightly backup: guarded push, digested and restored D: copy, record and alarm (F104, prod-07, addendum 877)
    "379",    # L83 CR-ENVIRONMENT-PINS - the release records, pins and reads its interpreter and packages (F108, prod-f7, addendum 878)
    "378",    # L84 CR-SEALED-SUITE - the live-store write boundary, the two declared lanes, the sealed run (F106, prod-18, addendum 879)
    "308",    # L53 CR-DATA-GATE - the held book excludes every voided strategy and drops the returns station 1's defects made (F03, prod-8a, addendum 884)
    "367",    # L85 CR-ADOPT-AUTHORITY - adopt stands on a committed ruling naming the release and the stamp digest its build recorded (F109, prod-c5, addendum 888)
    "330",    # L86 CR-FX-CONVERSION - the registry and creation charge a non-GBP trade's currency conversion from one function, sized, on the account's route (F93, prod-7a, addendum 887)
    "403",    # L86 CR-FX-CONVERSION - spot fx crosses and spot gold keep the explicit conversion order; AutoFX covers equity buys only (F93, prod-7a, RULED 914, folded in addendum 915)
    "398",    # L86 CR-FX-CONVERSION - the Kraken account holds GBP; a USD-quoted pair's buy pays Kraken's FX-pair taker rate, 20 bps, a floor (F93, prod-7a, RULED 920, folded in addendum 921)
    "395",    # L40 CR-FORWARD-JUDGE - the ruled void list reaches every reader that acts on the tester registry; T2 refuses a void id before pooling (F50 / CL-395, prod-18, 2026-10-26)
    "393",    # L85 CR-ADOPT-AUTHORITY - the receipt chain's append holds one lock from verify to fsync; append_once receipts an event once (F113 / CL-393, prod-2f, 2026-10-26)
    "404",    # L52 CR-LIVE-STORES - the receipt chain is a live store, untracked and snapshotted; its anchor ships off by the gate's rule (F58 / CL-404, prod-2f, 2026-10-27)
    "418",    # L52 CR-LIVE-STORES - the receipt chain's anchor imports no store-naming module, so the stage census reads the tester as observing (F58 / CL-418, prod-2f, 2026-10-27)
    "411",    # L84 CR-SEALED-SUITE - the test plants its charter; the sealed hermetic lane carries history and names every failure (F106, prod-18, addendum 925)
    "412",    # L84 CR-SEALED-SUITE - the tripwire's label refuted by the store; a per-event check of the guard's rule replaces it (F106, prod-18, addendum 925)
    "566",    # L84 CR-SEALED-SUITE - the re-judge test proves its writes on the guard and the fence, never a live mtime (F106, A9, addendum 1156)
    "660",    # L84 CR-SEALED-SUITE - a guard or fence refusal ends a tempfile call instead of hanging it (F106, A9, addendum 1156)
    "46",     # L87 CR-PREMIUM-AND-BUCKET-ROUTE - the quota look goes to the least-looked undecided member (F15, addendum 892)
    "74",     # L87 CR-PREMIUM-AND-BUCKET-ROUTE - a premium the sweep finds is nominated on the development window and judged as a hold (F15, addendum 892)
    "75",     # L87 CR-PREMIUM-AND-BUCKET-ROUTE - the bucket verdict, valid at 750 bars from N 6 to 184 (F15, addendum 892)
    "459",    # L87 CR-PREMIUM-AND-BUCKET-ROUTE - holdout-discipline outcomes excluded from the presence recut by a dated phase re-ruling (F15 / CL-459, prod-f7, 2026-10-29, addendum 1002)
    "396",    # L39 CR-GATES-CAN-FAIL - g4 accounts every held-book member once and names each unmeasured one (F02, ab651c3)
    "408",    # L39 CR-GATES-CAN-FAIL - one serializer persists g4 from every writer; the dead shrunk_pairs read is gone (F02, ab651c3)
    "409",    # L39 CR-GATES-CAN-FAIL - an intraday candidate is folded onto each member's trading day at its ruled close; a 4h/8h one is split exactly first (F02, prod-49, addendum 926)
    "394",    # F35 DONE (no register row) - the ruled-by reader refuses a verb its own clause negates and a struck ruling (prod-8a, addendum 919)
    "413",    # F35 DONE (no register row) - a partial word is scoped to its sentence; ids only from ruled sentences (prod-e0, 2026-10-28)
    "460",    # F35 DONE (no register row) - each hand label set is pinned to the inputs it judged; the live log is listed (prod-e0, addendum 1038)
    "498",    # F35 DONE (no register row) - a row asked under a standing ruling is listed, report-only (prod-e0, addendum 1038)
    "499",    # F35 DONE (no register row) - a conditional ruling in a no cell is watched; the door names the form (prod-e0, addendum 1038)
    "500",    # F35 DONE (no register row) - the writer refuses a deferring ruling whole; one recorded whole is listed (prod-e0, addendum 1038)
    "487",    # F14 DONE (no register row) - which bar a daily OHLC row describes is read per quarter, and the range estimators read the rebuilt bars (prod-e0, addendum 1049)
    "406",    # L85 CR-ADOPT-AUTHORITY - the adopt authority reads negation through the clause reader alone; its own _NEG guard is gone (F109, prod-c5, 5621ae8)
    "407",    # L85 CR-ADOPT-AUTHORITY - the commit-prefix test's near-miss differs from the commit in its first digit whatever that digit is (F109, prod-c5, 5621ae8)
    "463",    # L85 CR-ADOPT-AUTHORITY - the adopt gate's REAL arm judges its pinned ledger, lists what moved since, and reads the live history through live_root (F109, A4, addendum 1160)
    "665",    # L85 CR-ADOPT-AUTHORITY - the adopt gate's REAL arm reads the live adopt history through live_root, not its own tree (F109, A4, addendum 1160)
    "410",    # L88 CR-SERIES-CLOCK - a daily file's clock is read per quarter at the ruled close, and align relabels confirmed offsets (F14, prod-8a)
    "415",    # L53 CR-DATA-GATE - a symbol's daily and 1h files read per quarter as one instrument or two (F03, prod-c5)
    "405",    # L89 CR-RECEIPT-CHAIN-WATCH - the chain's next append read by its own decision; a P1 while it would refuse (F116, prod-7a, 2026-10-28)
    "426",    # L90 CR-S28-RELEASE-FLOW - the live-ready line moves only on a pass of its own bytes (F119, prod-2f, 2026-10-28)
    "427",    # L90 CR-S28-RELEASE-FLOW - the nightly attempts a promotion and reads the line (F119, prod-2f, 2026-10-28)
    "428",    # L90 CR-S28-RELEASE-FLOW - a session lands only from the tree it was handed (F119, prod-2f, 2026-10-28)
    "429",    # L90 CR-S28-RELEASE-FLOW - the one worktree tool and landing from a worktree (F119, prod-2f, 2026-10-28)
    "430",    # L39 CR-GATES-CAN-FAIL - CLOSED, answered: R-CL409-1 not re-opened; four daily-join arms measured (F02, prod-49, addendum 967)
    "431",    # F91 CR-SESSION-ACCOUNTABILITY - a cited proof commit is pinned so git gc cannot delete it; one protected-refs table (F91 / CL-431, prod-18, d6ba1c5d)
    "437",    # F91 CR-SESSION-ACCOUNTABILITY - a claim on a proven append-only record is recorded, never exclusive (F91 / CL-437, prod-18, 20b9ff48)
    "434",    # L91 CR-NIGHTLY-TASK-RESULT - the nightly task's completed-run result is recorded and a non-zero one named (F120 / CL-434, prod-18, d81aee7e)
    "359",    # L93 CR-CACHE-PAIR-JOINT-READ - a cache CSV and its sidecar are read as one pair (F103 / CL-359, prod-18, 8de3ee3d)
    "457",    # L93 CR-CACHE-PAIR-JOINT-READ - a cache name gone mid-publish is looked at again under the pair lock (F103 / CL-457, prod-18, 8de3ee3d)
    "452",    # L94 CR-HANDOFF-KEY - a hand-off report is recorded only under a key the close can find (F91 / CL-452, prod-18, bb3e2603)
    "433",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the Kraken creation walk charge per pair at its own clean kappa bound, as ruled (F10 / CL-433, prod-e0, addendum 969)
    "440",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - kappa_floor reads the clean subset, FIXED inside the CL-433 diff under the leftovers rule (F10 / CL-440, prod-e0, addendum 969)
    "439",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the traded majors' own book reads, evidence until a later-day read agrees, as RULED in 970 (F10 / CL-439, prod-e0, addendum 978)
    "442",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the standing loop major_cost takes the later-day read (F10 / CL-442, prod-e0, addendum 978)
    "443",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the F10 cost-input gate reads as of its own AS_OF (F10 / CL-443, prod-e0, addendum 978)
    "435",    # L39 CR-GATES-CAN-FAIL - g4 holds a member quarter the identity reader reads CONTRADICTED (F02 / CL-435, prod-49, 7eaab0dc)
    "416",    # L88 CR-SERIES-CLOCK - the sizer's and the seam repair's date joins read the clock reader's checked dates, each pair on its own (F14, prod-8a, addendum 972)
    "245",    # L48 CR-HARNESS-HYGIENE - the weekly cost job reads its own record of a finished run before it runs (F75, prod-c5, addendum 974)
    "353",    # L73 CR-RELEASE-MODEL - the weekly probe sends live at most once a week by its own write-ahead record (F75, prod-c5, addendum 974)
    "446",    # L92 CR-AGENT-LAW-HOOKS - the session-start hook presents the binding, the standing rules and section 28 (F121, prod-2f, 2026-10-28)
    "447",    # L92 CR-AGENT-LAW-HOOKS - the shell law records, then refuses, the standing rules' forbidden forms (F121, prod-2f, 2026-10-28)
    "448",    # L92 CR-AGENT-LAW-HOOKS - the sanction ladder acts on refused acts only (F121, prod-2f, 2026-10-28)
    "451",    # L92 CR-AGENT-LAW-HOOKS - both hooks write their text as UTF-8 bytes (F121, prod-2f, 2026-10-29)
    "455",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - mc_cl216 reads the kappa store as of a pinned date (F10 / CL-455, prod-e0, 2026-10-29, option B RULED in addendum 988)
    "456",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the kappa drift watch names when the re-run under 953 is due, records only (F10 / CL-456, prod-49, RULED in addendum 988)
    "491",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - a first-run alert baseline is released after 24 h inside a flood budget; the digest names the shelf and the registration needs (F10 / CL-491, prod-49)
    "506",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - kappa_estimate names no script, so no gate enters a loop closure; the worlds are a frozen copy pinned to the gate (F10 / CL-506, prod-49, 851852b6)
    "503",    # L67 CR-COST-KNOWLEDGE-AND-BOUNDS - the hold route's judged rows carry their cost record; an unpriceable hold pass names its registration need (F10 / CL-503, prod-49, 91ff6263)
    "454",    # L10 CR-GOV-READINGS - a dated note's body is never a twin of the block above it (F44 / CL-454, prod-2f, 2026-10-29)
    "458",    # L92 CR-AGENT-LAW-HOOKS - each call the shell hook raises on is one absence-counter row (F121 / CL-458, prod-2f, 2026-10-29)
    "464",    # L48 CR-HARNESS-HYGIENE - the F22 gate's fence allows only each world's scratch, refuses a plant inside an allowed root, and counts a plant caught at its own site (F22 eleventh fold, prod-7a, 2026-11-03, addendum 1041)
    "507",    # L48 CR-HARNESS-HYGIENE - the loop sandbox redirects from each path's first binding, so a second call moves every path into its own scratch (F22, prod-7a, 2026-11-03, addendum 1041)
    "438",    # FOLDED_DONE - the in-block ledger note writer replaces the ledger by temp and rename, never in place, and reads the write back (F98 / CL-438, prod-49, 2026-10-29)
    "384",    # FOLDED_DONE - a dated note under the same addendum ruling the row wins over a RULINGS reading whose quote fell back to the block's first (F111 / CL-384, prod-07, addendum 1009, d9a74e43)
    "474",    # FOLDED_DONE - one accepted-RED list with its clauses, read by the close and the release gate; promotion refuses a grown accepted set without a new entry (F118 / CL-474, prod-07, addendum 1014, fe77e606)
    "287",    # FOLDED_DONE - the quote sampler counts a sample by the session its quote belongs to, not by grade alone (F84, addendum 1192)
    "703",    # FOLDED_DONE - a ruling deferring a row's question to a named occasion is the record state DEFERRED, not asked, not handed (F35, addendum 1189)
    "707",    # FOLDED_DONE - the board's --waves and --status read the dispatcher's held set, a deferred cluster never shown ready (F35, addendum 1195)
    "708",    # FOLDED_DONE - the write trap refuses one path under two names: a for over literal pairs, tuple and plain bindings (F150 / CL-708, A2, addendum 1196, b3ba5815)
    "744",    # FOLDED_DONE - a bucket verdict below its 750-bar domain is no look: the wait is recorded and the bucket read once in the domain (F15, addendum 1264, 7d1d5097)
    "755",    # FOLDED_DONE - the commit route reads bytes: a kept line re-terminated is refused unless named; the merge-forward keeps each line's ending (F21, addendum 1278, 4d7969bf)
    "764",    # FOLDED_DONE - the import check reads its importer through a file no import can close; a dead importer is named, not called a time-out (F21, addendum 1279, a52594c4)
    "742",    # FOLDED_DONE - the disk watch through the four steps; O4 built OFF by the pre-registration's rule (c), R-CL742-1/2 asked (F182, addendum 1280, b4220894)
    "756",    # FOLDED_DONE - a release is not a close; the nightly never reopens a release (F140, addendum 1271, 3da5a55c)
    "754",    # FOLDED_DONE - the test index parse kept by content; files_at_head batched (F140, addendum 1281, d998a297)
    "820",    # FOLDED_DONE - merged-in lines take the commit's checkout ending, not the copy's majority (F21, addendum 1292, 9d83837d)
    "821",    # FOLDED_DONE - the stopped-series simulation declared a reader of the readout (F32, addendum 1294, 493d2f04)
    "361",    # FOLDED_DONE - one order per change of p-bar at the registry for |d| x running equity (F12, addendum 1291, 2a3f3a9c)
    "362",    # FOLDED_DONE - the station earns the constant mix (F12, addendum 1291, 2a3f3a9c)
    "559",    # FOLDED_DONE - RULED keep 814, nothing to build (F12, ledger 05878d63)
    "783",    # FOLDED_DONE - w_form on the judged row and the trial row (F12, addendum 1291, 2a3f3a9c)
    "718",    # FOLDED_DONE - the shadow challenge decides on comparator d, (a) recorded beside it (F183, addendum 1295, f78a2f37)
    "829",    # FOLDED_DONE - gross hold returns named, no cost rate outside the registry (F176, addendum 1296, c98e9f8d)
    "776",    # FOLDED_DONE - the live health write boundary's exemption shrunk to none (F96, addendum 1296, eda401ee)
    "512",    # FOLDED_DONE - the spawn-provenance gate binds by rule as the loop does (F74, addendum 1277, 90f577ff)
    "757",    # FOLDED_DONE - the gate's plants all run; a reader refusal under a plant is a breach (F74, addendum 1277, 90f577ff)
    "752",    # FOLDED_DONE - the dead salted-hash arm deleted, output identical (F74, 4c58fa2d)
    "833",    # FOLDED_DONE - ProportionalCharge.__hash__ explained to the census (F74, 4c58fa2d)
    "322",    # FOLDED_DONE - R-24 (c) binds every note (ruled O1); own grades restated, landing report, baseline 72 (F74, 94c963d8)
    "835",    # FOLDED_DONE - a non-dict R24 reads malformed, the survey cannot crash (F74, 34284754)
    "832",    # FOLDED_DONE - nine red gates read at their seams; mc_cl730 v2 as ruled (F74, addendum 1313, eccd07e5)
    "341",    # FOLDED_DONE - cost-block floors take the ruled reconciliation, R-F74-4b (F74, 96b44b16)
    "364",    # FOLDED_DONE - the direction test binds venue-measured blocks, RULED A1 (F74, 96b44b16)
    "508",    # FOLDED_DONE - mc_cl199 bare is --determinism; CRLF-safe criterion hash (F74, 6c283714)
    "509",    # FOLDED_DONE - mc_register_row_shape bare runs every plant (F74, 1a1a5b59)
    "510",    # FOLDED_DONE - ruling_record.assign checks the owner first, wraps AssignmentRefused (F74, 22d97100)
    "513",    # FOLDED_DONE - NOT REPRODUCED: replay gates GREEN 13 of 13 close runs (F74, vault 01d1d91)
    "511",    # FOLDED_DONE - the first CONDITION_FAULTS key, cited_values -> CL-106 and CL-868 (F74, 95953a0b)
    "855",    # FOLDED_DONE - every promotion red with no open row owned (F74, addendum 1349)
    "863",    # FOLDED_DONE - a new nonconforming research note is refused at landing (F74, 21097e96)
    "868",    # FOLDED_DONE - cited_values reads no non-claim as a claim (F74, 4452856c)
    "870",    # FOLDED_DONE - forward_expectation VERDICT_STORE is one path (F74, b8d67af8)
    "871",    # FOLDED_DONE - the estate copy carries live births and repo git facts (F74, 911bec74, 195e81e3)
    "884",    # FOLDED_DONE - mc_f04 I4 reads the rule programme's admitted intervals (F74, 75242a1d)
    "769",    # FOLDED_DONE - a ruling ask's four steps read in order from its own commits (F197, 8078a5a5)
    "631",    # FOLDED_DONE - J8 reads one per-stem snapshot via market_data.read_pair, carry retired (F118, 957691b1)
    "860",    # FOLDED_DONE - the release compared suite runs under the per-test deadline (F118, 784e31aa)
    "877",    # FOLDED_DONE - the sealed suite lanes run under the per-test deadline (F118, d61b24c4)
    "96",     # L03 CR-BOUNDARY-OWNER (addendum 584); F62 FIXED: the creation screens state their span, the pilot is handed its reservation record-only (b774e03f, addendum 1363)
    "184",    # L03 CR-BOUNDARY-OWNER (addendum 672); F62 FIXED: no screen without development_bars, reserve_dated called (b774e03f, be63db59)
    "185",    # L03 CR-BOUNDARY-OWNER (addendum 672); F62 FIXED: the pair walk splits on the owner's label-filtered sequence (466b4f7b)
    "823",    # FOLDED_DONE - the registered-count pin moved 18 -> 50 after CL-694, measured on the live table (F128, c4767934)
    "802",    # FOLDED_DONE - the cost relook: a parked base re-asked once on a later venue measurement (F10, d6c5da45)
    "839",    # FOLDED_DONE - the presence recut no longer raises on a cost park (F10, d6c5da45)
    "845",    # FOLDED_DONE - the standing cost read re-reads every targeted crypto pair daily, majors first (F10, 5999066e)
    "831",    # FOLDED_DONE - one stub table for the tester cycle's stations, held to one_cycle's source (F214, 4deb6bfc)
    "840",    # FOLDED_DONE - the hunt reader no longer calls a hunted seasonality cell not hunted (F142, 138d7c4e)
    "830",    # FOLDED_DONE - the git_env census is read at landing; only a commit's NEW findings refused (F22, 436f987f)
    "848",    # FOLDED_DONE - test_cl754's scratch git calls take their env from git_env (F22, 436f987f)
    "849",    # FOLDED_DONE - the census reads an aliased git_env as the helper (F22, 436f987f)
    "852",    # FOLDED_DONE - the note tool ends inserted lines as their neighbours do (F21, 1490f7b5)
    "853",    # FOLDED_DONE - every tool sets UTF-8 on both streams before main() prints (F21, 1490f7b5)
    "751",    # FOLDED_DONE - the dispatcher never re-hands research on record, names outside-batch clusters (F160, 58d1ca4e)
    "822",    # FOLDED_DONE - an ALONE hold is offered and named before ruling-blocked research (F160, 58d1ca4e)
    "808",    # FOLDED_DONE - a zero fill needs the trade ledger's agreement before FLAT; a live halt pages (F16, a0dfdaad)
    "737",    # FOLDED_DONE - a shared copy behind HEAD is repaired at the next landing (F119, dfe17201)
    "767",    # FOLDED_DONE - a terminal parked on a bg job is a viewer, not a namesake (F119, b26aa65e)
    "836",    # FOLDED_DONE - the claim re-verify reads a behind worktree up to the live head (F119, 0851b28b)
    "851",    # CR-PIT-REPLAY - every engine hands each rule a stepping view (F199, 5842831b)
    "844",    # FOLDED_DONE - interim release r20261118-9af1181 adopted (F215, addendum 1326)
    "799",    # FOLDED_DONE - M0's years-to-evidence restated at the measured breadth (F13, addendum 1327)
    "768",    # FOLDED_DONE - the shell law reads past every option-taking wrapper (F121, 6b543175)
    "748",    # FOLDED_DONE - H45's gate measurement called nightly on the sealed plants (F193, 006f0e88)
    "781",    # FOLDED_DONE - the lens's rates read nightly, section 25 refused at write and read (F193, 006f0e88)
    "798",    # FOLDED_DONE - E2-4 reads the execution record (F72, 7d58d6fc, addendum 1331)
    "846",    # FOLDED_DONE - one fold for every screening-register reader (F03, 7ea41e2b)
    "850",    # FOLDED_DONE - ISUS screened as the fund it is, RULED A (F03, 60976f11, addendum 1339)
    "854",    # FOLDED_DONE - the duplicate of CL-850 (F03, 60976f11)
    "847",    # FOLDED_DONE - screening held after admission, at T1 and T2 (F03, ff3c4d5d, 81b88df9)
    "903",    # FOLDED_DONE - the T1 runner reads its screening hold from SCREENING_ROOT (F03, f854d149)
    "762",    # FOLDED_DONE - the delay sweep measured at judgement, recorded as a curve (F196, 5e4da2a3, 3cb57456)
    "761",    # FOLDED_DONE - the paper book's fault words and trade rate read by the nightly (F195, f8da6017)
    "766",    # FOLDED_DONE - the D1 gate reads its reader's own size (F06, ce8f4586)
    "743",    # FOLDED_DONE - CL-693 closed on its first read, R-CL693-1 corrected (F173, addendum 1329)
    "736",    # FOLDED_DONE - the commit route refuses a raw control byte; the ledger's NUL rewritten as ruled (F192, addendum 1336)
    "866",    # FOLDED_DONE - raw 0x08 regex bytes rewritten to backslash-b (F192, 2314a658)
    "867",    # FOLDED_DONE - vault register control bytes rewritten (F192, vault e765288c)
    "815",    # FOLDED_DONE - the declared-horizon rule holds a cell at T2, condition (g) (F131, addendum 1337)
    "874",    # FOLDED_DONE - the commit route takes a landing turn (F232, 953d53cf, addendum 1350)
    "806",    # FOLDED_DONE - traded universe reconciled with the order edges by a two-way check (F207, 1b943972, addendum 1352)
    "697",    # FOLDED_DONE - the multi-instrument lane, baskets refused at KC and recorded (F176, fcdcb33d, addendum 1344)
    "786",    # FOLDED_DONE - the trade count in both units on the judged and pilot rows (F198, 2b75c3e7, addendum 1367)
    "804",    # FOLDED_DONE - the prospecting gate calls the one declared normaliser (F156, 31bddadd, addendum 1369)
    "805",    # FOLDED_DONE - the IBKR preview sizes from the venue's own price per share (F82, c2043837, addendum 1371)
    "759",    # FOLDED_DONE - a late failed row resolved as REFUSED_LATE, counted once (F176, 4a1fceec, addendum 1289)
    "765",    # FOLDED_DONE - basket members priced at N/B on the common window (F176, 3a63595e, addendum 1286)
    "838",    # FOLDED_DONE - one reader of a done key's asked date (F176, fcdcb33d, addendum 1344)
    "760",    # FOLDED_DONE - the Sharia business screen's known-case set over both in-house paths (F194, 37e8215f, addendum 1347)
    "864",    # L31 CR-TRUSTED-PREFIX - the door files of the trusted prefix (F43, 0c2c7a9d, addendum 1334)
    "873",    # L31 CR-TRUSTED-PREFIX - the trusted prefix's health reach (F43, 9e19ffcd, addendum 1338)
    "893",    # FOLDED_DONE - six stdout rebinds reconfigure in place, the landed-imports sweep CLEAN (F200, afb6ac14, addendum 1359)
    "827",    # FOLDED_DONE - a judged verdict replayable from its own row, attributed to data, code or input (F09, 77b5772d, addendum 1360)
    "817",    # FOLDED_DONE - the trading headline admits a leg from its paper admission, never from an undated row (F168, 66ac093e, addendum 1362)
    "892",    # FOLDED_DONE - the trading headline leaves a voided leg out from its ruling day (F168, 66ac093e, addendum 1362)
    "898",    # FOLDED_DONE - a gate's proof run keeps its artifact's measured block (F24, 5a180b34, addendum 1373)
    "904",    # FOLDED_DONE - the scenario declines re-read against the execution record, harvest NIL (F72, a9d4340b, addendum 1370)
    "901",    # FOLDED_DONE - the Kraken adapter refuses an unknown order type, a LIMIT carries its price (F206, 4b25b213, addendum 1372)
    "919",    # FOLDED_DONE - the post-only probe script is gated and locked as an order sender (F206, 328a7494, the note under addendum 1372)
    "803",    # FOLDED_DONE - the post-only probe ran live as ruled, maker 40.0 bps measured (F206, 536447d0, 49cafcb6, addendum 1421)
    "954",    # FOLDED_DONE - the live probe journal writer is tested on the real append_line (F206, 49cafcb6, addendum 1421)
    "905",    # FOLDED_DONE - a stepped intraday rule asks role_at for one decision (F199, f72139a5, addendum 1376)
    "906",    # FOLDED_DONE - mc_cl50 plants its edge in the data, read at its own bar (F199, d8ab1b8c, addendum 1376)
    "787",    # FOLDED_DONE - the vendor SLO counting runs nightly, a count only (F14, 056cc7f1, addendum 1374)
    "811",    # FOLDED_DONE - the cross-asset panel reads the roster the aux feed keeps current (F14, a20cfd60, addendum 1378)
    "858",    # FOLDED_DONE - the point-in-time breadth cache has a producer (F14, a20cfd60, addendum 1378)
    "916",    # FOLDED_DONE - the journal decorator back on the judge, the registration row dated by the run day (F24, d7b752fa, 385e4066)
    "777",    # FOLDED_DONE - the rule programme owes nothing: two FX rules admitted, five cells closed (F216, 016c6e5f, addendum 1379)
    "912",    # FOLDED_DONE - the rule bench reads its duplicate door for a sub-day-only rule (F216, 016c6e5f, addendum 1379)
    "911",    # FOLDED_DONE - a pooling is a board event the dispatcher and the hand writer read (F160, aa236f89, addendum 1383)
    "897",    # FOLDED_DONE - the start lines are read against the board when printed (F160, aa236f89, addendum 1383)
    "891",    # FOLDED_DONE - a close stamps check T and check G apart, and a reader reads them back (F237, 9879c1c9, addendum 1385)
    "800",    # FOLDED_DONE - a venue disagreement is refused at VENUE_IDENTITY, naming both (F205, 5609de93, addendum 1386)
    "927",    # FOLDED_DONE - a symbol disagreement is refused at SYMBOL_IDENTITY (F205, 205e11db, addendum 1386)
    "929",    # FOLDED_DONE - run_replay.py hands the pipeline an agreeing pair (F205, 205e11db, addendum 1386)
    "894",    # FOLDED_DONE - the loop no-op gate's world holds the market-data layer, a network reach is an I5 leak (F239, 3d7fcd36, addendum 1391)
    "976",    # FOLDED_DONE - a walk-forward fold's window need is read off its own training span (F176, 8bfc0080, addendum 1428)
    "883",    # FOLDED_DONE - the start hook and the route read one namesake-counting rule (F119, 113de914, addendum 1392)
    "882",    # FOLDED_DONE - the ordering admission rule has one owner; outside repair needs no prediction (F219, 04187c83, addendum 1393)
    "909",    # FOLDED_DONE - the artifact-records question reads its blobs through one git process (F118, 27ace47f, addendum 1394)
    "917",    # FOLDED_DONE - the breadth cache producer settles a reused symbol, as ruled (F14, 46d176fb, addendum 1396)
    "902",    # FOLDED_DONE - a cycle is named; a not-blocked cell declares only with BLOCKED-BY: (F242, a366f96e, addendum 1390)
    "928",    # FOLDED_DONE - the order tool reads a one-digit Seq handle (F242, 90966f23, addendum 1390)
    "933",    # FOLDED_DONE - the rulings sitting names only real register rows (F242, d6c690f9, addendum 1390)
    "888",    # FOLDED_DONE - a note born after the build declares its simulation leg by path (F236, f8eee8ef)
    "895",    # FOLDED_DONE - pilot callers and re-judges read completed round trips on the dev span (F240, 84ef5d7c, addendum 1403)
    "865",    # FOLDED_DONE - the commit route's target decides its guards, an empty --repo refused (F21, 52442571, addendum 1404)
    "907",    # FOLDED_DONE - the import check carries what a module reads and names what it cannot see (F21, 52442571, addendum 1404)
    "859",    # FOLDED_DONE - the CL-655 gate's timing readings sit outside its I6 digest (F158, 442dc8eb, addendum 1398)
    "812",    # FOLDED_DONE - aimed plants scored per question family; ARCH.append_only proven (F20, b9a8694d, addendum 1380)
    "824",    # FOLDED_DONE - the interval receipt reads X24's ratified file (F20, a8ad1c76, addendum 1343)
    "879",    # FOLDED_DONE - the plant power line counts TREND over the families it is owed to (F20, 7eb6d33d, addendum 1409)
    "896",    # FOLDED_DONE - an estate copy carries the live append-only baseline (F20, ff02173d, addendum 1380)
    "921",    # FOLDED_DONE - the claim route refuses a cluster key its ruling check cannot read (F247, 8f43de27, addendum 1408)
    "930",    # FOLDED_DONE - waits re-read at a release, ordinary waits reserve, overrides carried (F247, 8f43de27, addendum 1408)
    "947",    # FOLDED_DONE - provisional build of a ruling-held cluster on a READY note (F247, 8f43de27, addendum 1408)
    "924",    # FOLDED_DONE - EVT-013's persistence window delays a one-bar change, not deletes it (F248, 5f85c397, addendum 1412)
    "937",    # FOLDED_DONE - the data gate's prior is in completed round trips, PROVISIONAL (F254, 363ca9e4, addendum 1413)
    "952",    # FOLDED_DONE - a submitted hand's joined rows are read against the register when printed (F160, 439a3399, addendum 1415)
    "941",    # FOLDED_DONE - a junk leading bar neutralised in place, PROVISIONAL (F03, e8931db2)
    "948",    # FOLDED_DONE - a junk leading block neutralised in place, PROVISIONAL (F03, e8931db2)
    "814",    # FOLDED_DONE - the T2 gate reads (h) and (i); the counted re-check ran (F03, 8988307f)
    "963",    # FOLDED_DONE - an uncut 15m cache is a cache miss, re-fetched and cut (F14, 00931386, addendum 1430)
    "966",    # FOLDED_DONE - a weekend FX return folded into the next weekday before a join (F14, 1e488098, addendum 1430)
    "967",    # FOLDED_DONE - the FX candle reader reports the store's age (F14, f08f2d02, addendum 1440)
    "970",    # FOLDED_DONE - the report says what the data gate refuses (F03, 0b14549d)
    "977",    # FOLDED_DONE - a relook runs no replay and carries the first look's recorded figures (F01, 2e846532)
    "988",    # FOLDED_DONE - the replay ledger index counts a look once (F01, 2e846532)
    "922",    # FOLDED_DONE - a step is dated by the words it heads; a heading-only rename cures (F249, b0bf728c, addendum 1416)
    "923",    # FOLDED_DONE - levels 1 to 4, results outside parentheses, unread step heading printed at landing (F249, b0bf728c)
    "938",    # FOLDED_DONE - a note with no results is told IN PROGRESS or no step read (F249, b0bf728c, addendum 1416)
    "943",    # FOLDED_DONE - the 19 ruled-behaviour survivors read: 22 declared plants, 2 readings (F256, 245af6d6, addendum 1422)
    "944",    # FOLDED_DONE - the ruled-behaviour record renewed nightly on what changed (F256, 245af6d6, addendum 1422)
    "959",    # FOLDED_DONE - R-CL-12's first-dial order pinned by a test and a plant (F256, 245af6d6, addendum 1422)
    "936",    # FOLDED_DONE - a module that never imported retired; every package module imported standing (F255, e7d35815, addendum 1425)
    "980",    # FOLDED_DONE - the close reads a package subfolder built at run time, so an arrival meets the decline tripwire at its own close (F74, fa0f03df, addendum 1429)
    "961",    # FOLDED_DONE - the close refuses a hand whose fold left a register item OPEN with no open carrier (F74, e99effff, addendum 1439)
    "981",    # FOLDED_DONE - scripts with a non-ASCII output path set UTF-8 stdio first in main (F21, 9c06f151, addendum 1444)
    "958",    # FOLDED_DONE - every failing promotion node routed to an owner by a declared key and a kind; UNOWNED named nightly (F74, 96d55447, addendum 1449)
    "910",    # FOLDED_DONE - section 18's registration record populated as ruled, P1.1/P1.2 re-pointed with planted exercises (F243, 26f8b0b2 + 892a17c1 + b814ca36, addenda 1441 and 1446)
    "969",    # FOLDED_DONE - a stale family fix register fails CLOSED wherever it is read (F199, 3db8d2f2, addendum 1434)
    "972",    # FOLDED_DONE - the PIT replay's strict as-of leg, R-CL972-1 (a'), record-only (F199, b04827d8, addendum 1451)
    "913",    # FOLDED_DONE - the F10 gate's I8 plants its own world; UNMEASURED without stores (F10, 799cb54f, addendum 1452)
    "1005",   # FOLDED_DONE - the knowledge-and-bounds gate names a missing series UNMEASURED (F10, 6b06b4d3, addendum 1462)
    "926",    # FOLDED_DONE - declared turn states, the RUNNABLE re-prompt, release notices; wired 66d48b6d (F250, af8ab8af, addenda 1397 and 1463)
    "940",    # FOLDED_DONE - the ruled 30/55-minute timer waking amos-assistant; wired 66d48b6d (F250, 0f4cc3f4, addenda 1406 and 1463)
    "1008",   # FOLDED_DONE - the notices record stamps each post and delivery with the poll's instant and date (F250, b83e5ffd, addendum 1463)
    "1004",   # FOLDED_DONE - a run day collapsing the fresh seed into a fixed one is named on the gate's result (F236, 02b1e619, addendum 1467)
    "1012",   # FOLDED_DONE - a malformed R24 seeds field is named, never a crash (F236, 02b1e619, addendum 1467)
    "1013",   # FOLDED_DONE - verify_citations fails an addendum citing a file a clone cannot carry (F45, 90976e57, addendum 1468)
    "1011",   # FOLDED_DONE - the health benchmark copies the LIVE stores, never a worktree's empty ones (F20, 72805209, addendum 1466)
    "1010",   # FOLDED_DONE - both gate runners send a write over an existing record to scratch (F22, ef7ae37b, addendum 1472)
    "997",    # FOLDED_DONE - the F03 data gate refuses where its live stores are absent (F03, 03042391, addendum 1471)
    "962",    # FOLDED_DONE - the FX basket on the own FX candle, PROVISIONAL on R-CL962-1 (F03, df2881b3, addendum 1476)
    "978",    # FOLDED_DONE - the walk-forward-only Sharpe recorded; the re-admission built OFF, PROVISIONAL R-CL978-1 (F184, a9014685, addendum 1477)
    "998",    # FOLDED_DONE - the loop no-op gate's world holds its own credential (F239, 5a72378c, addendum 1470)
    "1001",   # FOLDED_DONE - a stale queued close is skipped; option A built PROVISIONAL (F265, 967b1dfe + 977f0182, addenda 1455, 1483)
    "1019",   # FOLDED_DONE - the stale test and REOPENED reading read fold-noted rows as check R does (F265, d0158250, addendum 1485)
    "993",    # FOLDED_DONE - HC.reach raises what joined since the last run, backlog counted; K03 CAUGHT live (F20, eb6ea4bf, addendum 1487)
    "1018",   # FOLDED_DONE - field_reach, blank_fields, structure on the same two tiers (F20, eb6ea4bf, addendum 1487)
    "784",    # FOLDED_DONE - a holed 24/7 series refused at load; BTC 2025-11 restored; 44 fed trials named (F70, f3db4d16, addendum 1498)
    "816",    # FOLDED_DONE - intraday tier-1 named; R-CL816-1 PROVISIONAL; venue route split to F270 (F70, f3db4d16, addendum 1498)
    "987",    # FOLDED_DONE - a gate turn a later state contradicts reads UNATTRIBUTED and UNKNOWN, not OWN (F233, 97ff9599, addendum 1500)
    "1015",   # FOLDED_DONE - a stale hint (GREEN since in the suite record) only narrows the search; PROVISIONAL R-CL1015-1 (F233, c5d305d9, addendum 1513)
    "1037",   # FOLDED_DONE - the LIVE_BYTES plants make their own one-digit row in a copy (F22, d0ebf224, addendum 1530)
    "964",    # FOLDED_DONE - R-CL964-1 PROVISIONAL, IOC stays; fresh-window gate FAILS all T (F153, 68806b28, addendum 1497)
    "1028",   # FOLDED_DONE - HC.plants.harness names a dark harness, ages its reading (F20, f2a6c950, addendum 1503)
    "828",    # FOLDED_DONE - the F53 gate's oracle and worlds match the readers; GREEN (F53, 0c0b7f26, addendum 1515)
    "516",    # FOLDED_DONE - F59's gate re-registered on the live labeller, GREEN; R-CL516-1 PROVISIONAL (F130, 4abfcd5d, addendum 1519)
    "914",    # FOLDED_DONE - the authority ladder steps once a night; R-CL914-1 (S7) PROVISIONAL (F245, fce3c8e1, addendum 1525)
    "1142",   # FOLDED_DONE - dual prices replayed per tick by line period; R-CL1142-1 (O7r) PROVISIONAL (F245, 01f49a18 + d9dccbc6, addendum 1709)
    "1424",   # FOLDED_DONE - a per-day line's spend read as today's (F245, 01f49a18 + d9dccbc6, addendum 1709)
    "1425",   # FOLDED_DONE - a failed acquisition fetch charged its call (F245, d9dccbc6, addendum 1709)
    "994",    # FOLDED_DONE - the nested look counted in its own cell, named on every reading; R-CL994-1 PROVISIONAL (F266, 9c64a5a5, addendum 1529)
    "467",    # FOLDED_DONE - mc_size_verdict arm 2 bound + arm 3 accepted RED; R-CL467-1 RULED (F123, 0df636be + 66046776, addendum 1520)
    "588",    # FOLDED_DONE - mc_cl490 J1 on the ruled 5 bp domain; R-CL588-1 PROVISIONAL (F123, 6de4c302, addendum 1520)
    "996",    # FOLDED_DONE - the CL-577 gate checks the register rule, not states a ruled wave moved; absent world ERROR (F142, dc59b782, addendum 1543)
    "1035",   # FOLDED_DONE - a release parked on its waits is not re-handed until the record moves (F160, 96f4f700, addendum 1552)
    "1025",   # FOLDED_DONE - a ruling hold says four steps then a PROVISIONAL build, not research only (F160, 4f07718c, addendum 1553)
    "1046",   # FOLDED_DONE - the one-hand reading reads a held close's rows open now, not the stale snapshot (F160, 3946cd1f, addendum 1561)
    "790",   # FOLDED_DONE - §28 D5 environment ceiling + §12 scope axis §51.6 BLOCKED (F203, 934635d0, addendum 1564)
    "791",   # FOLDED_DONE - closed on the record, §21 v1.1 (F203, A15 addendum 1517)
    "792",   # FOLDED_DONE - closed on the record, §28 D6 (F203, A15 addendum 1517)
    "793",   # FOLDED_DONE - G4-3 APPLICABLE, BLOCKED on an order; GOV-G5 closed with GOV-Q2 (F203, 934635d0, addendum 1564)
    "794",   # FOLDED_DONE - five order-only scenarios §46.3 BLOCKED (F203, 934635d0, addendum 1564)
    "795",   # FOLDED_DONE - four design-code id spaces declared (F203, 934635d0, addendum 1564)
    "1047",  # FOLDED_DONE - ruled-id reader: no id from a 'Not ruled' sentence (F203, 934635d0, addendum 1564)
    "875",  # FOLDED_DONE - GICS leg keys the 2023 names, an unknown sub-industry reads UNMEASURED (F218, 1c9c9874, addendum 1568)
    "1052",  # FOLDED_DONE - check T reads a deleted test as retired, named with its commit (F38, 33b54f91, addendum 1569)
    "973",   # FOLDED_DONE - CROSS-2 back-label from its floor 2012-03-19; R-CL973-1 (a) PROVISIONAL (F32, f782c9ab, addendum 1573)
    "1040",  # FOLDED_DONE - git silence reads GIT-UNANSWERED, never a refusal, never cached (F22, f793e504, addendum 1574)
    "1050",  # FOLDED_DONE - BUILT_DATE reads one status word before the date (F22, f793e504, addendum 1574)
    "1053",  # FOLDED_DONE - the citation gate reads a deleted file as RETIRED, carried in history (F38, 7e6f0282, addendum 1575)
    "1042",  # FOLDED_DONE - ask_readiness G1 reads the pre-registration with its heading (F249, faaade2e, addendum 1579)
    "780",  # FOLDED_DONE - the stalled cross-asset panel judged by the adopted ALIVE pass, the seed gap proven graded (F211, f28b929d, addendum 1584)
    "935",  # FOLDED_DONE - the hands-off launcher of R-CL935-1, NOT WIRED, PROVISIONAL under 0766b79b (F252, a509fbc4, addendum 1582)
    "1060",  # FOLDED_DONE - ask_readiness G1 reads a blob-pinned existing gate as the gate under test (F249, f015dc98, addendum 1607)
    "1056",  # FOLDED_DONE - tools/nightly_phases.py sets the UTF-8 console first in main (F120, dd3b2724, addendum 1608)
    "1057",  # FOLDED_DONE - sub-day baskets studied, none built; R-CL1057-1 (A) ruled 1609 (F176, research only, addendum 1610)
    "1058",  # FOLDED_DONE - the leg key gets one grammar, testing/leg_keys.py owns build and parse (F16, bf664a6b, addendum 1604)
    "1068",  # FOLDED_DONE - fix_blast's before-copy built by the after-copy's builder; empty blast NOT A READING (F20, 3cef024a, addendum 1616)
    "955",  # FOLDED_DONE - TURNOVER labelled as data, re-measure keyed on a trace, no schedule (F260, 42b32490, addendum 1617)
    "965",  # FOLDED_DONE - the six run-start entries re-measured in flips on their own ETF basket (F260, 42b32490, addendum 1617)
    "1067",  # FOLDED_DONE - the 2026-09-01 entries labelled mean through their cut, all reproduce (F260, b18d4844, addendum 1617)
    "1026",  # FOLDED_DONE - zero-volume bars read by the data gate (F03, 2cb13a03, addendum 1545)
    "918",  # FOLDED_DONE - R-COV-12 is LEDGER_FORMULATION with a dated correction (F25, 8ccc9431, addendum 1508)
    "1032",  # FOLDED_DONE - H37 dated note corrects the awaited opportunity list (F25, 8ccc9431, addendum 1508)
    "813",  # FOLDED_DONE - ISUS proxy experiments run, R-F57-1 ruled 1595 (F57, e99e9427, addendum 1562)
    "1069",  # FOLDED_DONE - addendum numbers issued, the ledger rebased in the landing turn (F192, dd8145ab, addendum 1638)
    "1088",  # FOLDED_DONE - fix_blast --after REV / --commit SHA blasts one landed commit alone (F20, 34d67a69, addendum 1644)
    "1101",  # FOLDED_DONE - fix_blast tracked_at names files from the revision, git ls-tree (F20, 34d67a69, addendum 1644)
    "1345",  # FOLDED_DONE - theme map reads a family parked when it has only parked since it last progressed (F142, 0f5a6104, addendum 1660)
    "1228",  # FOLDED_DONE - the fault door's shared-locus screen asks and records a relation per OPEN row (F27, 28f06a15, addendum 1665)
    "1262",  # FOLDED_DONE - external findings intake lists read against the register, PROVISIONAL R-CL1262-1 (F27, 28f06a15, addendum 1665)
    "1380",  # FOLDED_DONE - the scenario declines re-read against runtime/cash_ledger.py, harvest NIL (F74, e2ac9265, addendum 1667)
    "1083",  # FOLDED_DONE - word-only kept-kind keeps lifted only by another session's recorded clear, PROVISIONAL R-CL1083-1 (F272, 3c1f1da1, addendum 1670)
    "1184",  # FOLDED_DONE - pre-control creation passes closed at p = 1 and held at T1, PROVISIONAL R-CL1184-1 (F176, 47cefec8, addendum 1673)
    "1270",  # FOLDED_STRUCK - WITHDRAWN by the R10 judge, no build owed (F176, addendum 1673)
    "1367",  # FOLDED_DONE - the universe writer derives listing status and records departures (F314, d69aa54f, addendum 1680)
    "1366",  # FOLDED_DONE - the PIT companion runs a station's averaged position, dates compared by date, intraday unmeasured, PROVISIONAL R-CL1366-1 (F313, f13feac8, addendum 1682)
    "1064",  # FOLDED_DONE - queue_ab_readout.py sets utf8 stdio first (F08, 75afd2b3, addendum 1685)
    "1394",  # FOLDED_DONE - batch_close.py sets utf8 stdio first (F08, 457d5f6f, addendum 1685)
    "1161",  # FOLDED_DONE - the fee-change watcher reads the engine's own verdict on each date (F74, 93607baf, addendum 1690)
    "1136",  # FOLDED_DONE - gate scenario E1-3 passes again, its cause CL-1161 fixed (F74, 93607baf, addendum 1690)
    "1162",  # FOLDED_DONE - a registry schedule change is told when an admitted strategy stands on the old schedule, PROVISIONAL R-CL1162-1 (F74, 0fae9efb, addendum 1705)
    "1430",  # FOLDED_DONE - the ratchet pair is adjacent again and held by apply_pin's own rule, every automatic fold lands (F140, dd4b6ca8, addendum 1707)
    "1263",  # FOLDED_DONE - every Loop Manager act is a recorded row and the down page names the recorded cause, PROVISIONAL R-CL1263-1 (F120, 396a94dc, addendum 1718)
    "1229",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1230",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1231",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1278",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1282",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1283",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1291",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1292",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1357",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1376",  # FOLDED_DONE - a non-finite gate input refused by name (F286, 5fa948af, addendum 1694)
    "1043",  # FOLDED_DONE - check A re-reads a self-resolved reading's four-step note at the close (F272, 175e710a, addendum 1565; recorded with 1746)
    "1438",  # FOLDED_DONE - a hand-off record takes back an earlier one only by naming it (F272, 760edb8c, addendum 1748)
    "1449",  # FOLDED_DONE - DUPLICATE of CL-1438, no build owed (A11, F320; F272, 760edb8c, addendum 1748)
    "1402",  # FOLDED_DONE - long-leg share produced, a short-leg-only patch scores exactly zero (C-O8), PROVISIONAL R-CL1402-1 (F321, b5109ae2, addendum 1722)
    "1433",  # FOLDED_DONE - diversification is the slot score's D from g4 (C-O10); C-O9 latency reported, no factor, PROVISIONAL R-CL1433-1 (F321, f05e6bcb, addendum 1735)
    "1346",  # FOLDED_DONE - door_p kept, its measured over-rejection recorded at each week's bar, PROVISIONAL R-CL1346-1 E3 (F340, 525ffa4c, addendum 1756)
    "1445",  # FOLDED_DONE - the scanner finder reads the glob module form, so the readback census meets its folders (F74, 4ac6752c, addendum 1764)
    "1457",  # FOLDED_DONE - each standing red no row owns is drafted once for the door, never logged or excused by the tool, PROVISIONAL R-CL1457-1 (F74, 6e604f05, addendum 1772)
    "1248",  # FOLDED_DONE - a loop recording its own failure is read from the tail, capped to AMBER and paged once per episode, PROVISIONAL R-CL1248-1 (F211, 6732bd96, addendum 1787)
    "1453",  # FOLDED_DONE - the three registry readers go through the void list (F74, f0af9bb9, addendum 1760, note under 1772)
    "1454",  # FOLDED_DONE - the Kraken fee ladder prices the ruled Assets-on-Platform rung through a committed AopRung (F269, cd5e0157, addendum 1768)
    "1456",  # FOLDED_DONE - the fee writer records the venue's own AoP value (aop_usd), which cross-checks the AoP rung (F269, cd5e0157, addendum 1768)
    "695",  # FOLDED_DONE - CLOSED as studied, as ruled: R-CL695-1 no overlay form, R-CL695-3 (A) the per-strategy no; nothing built (F174, addendum 1777)
    "1108",  # FOLDED_DONE - Kraken kept the only crypto route, pinned with its re-raise route, PROVISIONAL R-CL1108-1 R0 (F212, 3c869d23, addendum 1778)
    "1110",  # FOLDED_DONE - the public Kraken schedule's refutation dated to addendum 360, text only (F212, 3c869d23, addendum 1778)
    "1400",  # FOLDED_DONE - L01's re-measurement reads the wired loop and is re-run; L01 and L04's Stage-1 re-score recorded (F262)
    "1473",  # FOLDED_DONE - a vendor-spelled INSTRUMENT stop holds the live loop's bare-carried order, PROVISIONAL R-CL796-4 (F204, d7b43f8f, addendum 1802)
    "1114",  # FOLDED_DONE - the located witness step for small intraday splits, PROVISIONAL R-CL1114-1 (F70, 6ffc3806, addendum 1751)
    "1437",  # FOLDED_DONE - the young-seam ALREADY_ADJUSTED read, cured by LOCATED_STEP (F70, 4a8bfbf1, addendum 1794)
    "1442",  # FOLDED_DONE - the vendor split break in an adjusted daily read and declared, PROVISIONAL R-CL1442-1 (F70, c02ff031, addendum 1794)
    "1189",  # FOLDED_DONE - an ACK with no venue order id is resolved by client id (F268, 392e9afe, addendum 1818)
    "1190",  # FOLDED_DONE - the resolver's deadline only for Kraken, the caller's clock verification, one tick per call (F268, 392e9afe, addendum 1818)
    "1256",  # FOLDED_DONE - a never_existed status is journaled and resolved by client id, never straight to ABSENT (F268, 392e9afe, addendum 1818)
    "1257",  # FOLDED_DONE - every answer after the send is journaled (F268, 392e9afe, addendum 1818)
    "1335",  # FOLDED_DONE - a typed venue refusal is journaled SUBMIT_REFUSED, never polled (F268, 392e9afe, addendum 1818)
    "1188",  # FOLDED_DONE - under --live the position follows the venue's fills (F268, 392e9afe, addendum 1818)
    "1180",  # FOLDED_DONE - an exit sells the filled quantity on record (F268, 392e9afe, addendum 1818)
    "1249",  # FOLDED_DONE - the pending mark is written before the send and read against the journal at each live pass (F268, 392e9afe, addendum 1818)
    "1191",  # FOLDED_DONE - a given-up bar is recorded expired, with an observed cursor of its own (F268, 392e9afe, addendum 1818)
    "1187",  # FOLDED_DONE - one live pilot book on the order journal; no second entry for a strategy holding or working a pilot (F268, 6c25a946, addendum 1827)
    "1168",  # FOLDED_DONE - the book caps live entries at the ruled envelope's 40 pilots and GBP 1,000; residual CL-1501 (cash) (F268, 6c25a946, addendum 1827)
    "1117",  # FOLDED_DONE - every real-order sender builds its adapter from the system config (F268, 4bf588ab, addendum 1830)
    "1166",  # FOLDED_DONE - the venue is asked and sent in its own name, records keep the vendor name (F268, 58ae7f36, addendum 1831)
    "1330",  # FOLDED_DONE - T2 sizes from Kraken's price key and asks Kraken as BTC-USD (F268, 58ae7f36, addendum 1831)
    "1375",  # FOLDED_DONE - with no last trade T2 sizes from the uncrossed mid (F268, 58ae7f36, addendum 1831)
    "1476",  # FOLDED_DONE - a run-room command's duration read against its own limit, PROVISIONAL R-CL1476-1 (F120, 936ab9b7, addendum 1824)
    "1490",  # FOLDED_DONE - the emit lock covers the fence, mint and write, not the build (F120, 3fd05a99, addendum 1858)
    "1135",  # FOLDED_DONE - a timing route sized on its intercept over its own instrument held, RULED R-CL1135-1 (F284, f787926b, addendum 1844)
    "1509",  # FOLDED_DONE - F284's benchmark read goes through the shared-read door, not a plain open (F284, 79915398, addendum 1844)
    "1501",  # FOLDED_DONE - T-R9 applied on the book before every entry at both live senders (F268, 93347e49, addendum 1867)
    "1208",  # FOLDED_DONE - the probe re-sends a SELL only on a TRANSIENT answer, retries reads only once accepted (F268, afdd305c, addendum 1868)
    "1209",  # FOLDED_DONE - the probe guards raise ProbeHalt, no bare assert (F268, afdd305c, addendum 1868)
    "1119",  # FOLDED_DONE - Kraken 0.001 BTC cap kept as RULED R-CL1119-1, refusal names it (F268, e9742667, addendum 1887)
    "1557",  # FOLDED_DONE - the fault door asks the break-test lens whether a covering test missed the fault (F231, 67eefe7ad, addendum 1894)
    "1560",  # FOLDED_DONE - the lens record is read through jsonl_rows.lines (F231, 8dace7b1e, addendum 1897)
    "1463",  # FOLDED_DONE - T reads an unexcused red at the fold's base and the submitted head, W3 as RULED (F347, 9f7ac316, addendum 1925)
    "1564",  # FOLDED_DONE - the merge-forward holds at a delivered landing the copy edited in place (F119, 93547e82, addendum 1929)
    "1567",  # FOLDED_DONE - the deploy gate compares content with HEAD, not a stale index (F119, c5c94b18, addendum 1938)
    "1549",  # FOLDED_DONE - misplaced_prints deletes only what a stale print can be (F70, 93fb4eea, addendum 1879)
    "1552",  # FOLDED_DONE - round 5d's stale-close skip follows misplaced_prints' identity (F70, c0e5c44e, addendum 1889)
    "1520",  # FOLDED_DONE - the F70 gate's S9 plant takes both defences off, as RULED (F70, f6266ddf, addendum 1920)
    "1522",  # FOLDED_DONE - re-diagnosed, E0 as RULED in addendum 1921; no check changed (F70, addendum 1922)
    "1601",  # FOLDED_DONE - the CL-1442 break reading reads lock-free, no .rwlock beside the live store (F70, 8f1e6847, addendum 1941)
    "1554",  # FOLDED_DONE - the runner's comment on a benchmark hole matches the owner, the record stays cash-sized (F284, be834314)
    "1661",  # FOLDED_DONE - a gate needing positional inputs reads NEEDS_ARGS on a bare run, never an IndexError RED (F140, 0e41cded)
    "1104",  # FOLDED_DONE - the store-write census reads the scheduled scripts, provisional settled (F140, 4d7bf9fb, addendum 1692)
    "1390",  # FOLDED_DONE - the builder's focused set selects the decline tripwire by its own surface walk (F140, 2abb0153)
    "1687",  # FOLDED_DONE - runtime/pilot_quantity.py re-read against the declines, HARVEST NIL (F140, 2abb0153)
    "1333",  # FOLDED_DONE - IBKR field 31 parsed by parse_price, a prefixed or N/A last no longer loses the event (F268, bb1e5866, addendum 1936)
    "1332",  # FOLDED_DONE - a missing bid or ask stays None, no zero-width quote, spread None not 0.0 (F268, bb1e5866, addendum 1936)
    "1372",  # FOLDED_DONE - a pilot sized by the higher of quote and decision price, basis named (F268, bb1e5866, addendum 1936)
    "1202",  # FOLDED_DONE - the quote's grade and age on the record, a delayed reference gives no cost (F268, bb1e5866, addendum 1936)
    "1604",  # FOLDED_DONE - a declared token migration recorded with its successor, not as an exit (F314, 854acd08, addendum 1967)
    "1510",  # FOLDED_DONE - T2's order edge refuses a quote over 20% from the decision price (F268, d178a70f, addendum 1954)
    "1254",  # FOLDED_DONE - an IBKR answer with no order id raises a may-exist submit error (F268, aed094e8, addendum 1976)
    "1344",  # FOLDED_DONE - the broker bar reader refuses a non-finite, inconsistent, duplicated or wrong-pair read (F268, a4ab09a6, addendum 1978)
    "1331",  # FOLDED_DONE - T2 reads a fill as whole only when the venue says the order will not trade again (F268, 6efc3063, addendum 1989)
    "1301",  # FOLDED_DONE - the quarterly kill drill and the drift survey run from the nightly (F268, 61911de7, addendum 2002)
    "1118",  # FOLDED_DONE - T2 sizes the GBP pilot in the listing's currency and price unit (F268, e7e17af6, addendum 2007)
    "1260",  # FOLDED_DONE - the bar loop sizes through the same pilot_quantity (F268, e7e17af6, addendum 2007)
    "1572",  # FOLDED_DONE - a WAITING-CLEAR from an earlier context launches nothing, RECAST (F252, 5405b6e3, addendum 1959)
    "1573",  # FOLDED_DONE - claude stop is given the short job id (F252, 5405b6e3, addendum 1959)
    "1623",  # FOLDED_DONE - the hook path vouches a peer-named builder in its bound tree (F252, 5405b6e3, addendum 1959)
    "1630",  # FOLDED_DONE - the stop is confirmed before the start (F252, bd362479, addendum 1983)
    "1631",  # FOLDED_DONE - the launcher's pass nudges waiting builders every 10 minutes (F252, 52e53f94, addendum 1983)
    "1632",  # FOLDED_DONE - a released WAITING claim tells the claims behind it (F252, 86cc60f2, addendum 1983)
    "1635",  # FOLDED_DONE - a hand made by the assistant is a hand to launch onto (F252, bd52486d, addendum 1983)
    "1636",  # FOLDED_DONE - a vanished builder holding a hand is flagged and restarted (F252, bd52486d + cbc4e4f8, addendum 1983)
    "1302",  # FOLDED_DONE - a loop's first error episode on a release names the adoption and the rollback check (F119, 5e06961e, addendum 2000)
    "1303",  # FOLDED_DONE - the rollback drill, HC.release.rollback (F119, f962cf6f, session A10, addendum 1785)
    "1502",  # FOLDED_DONE - a dated venue equity record S1-6 reads inside its window (F357, f4205dc8, addendum 2005)
    "1679",  # FOLDED_DONE - the missing-agent notice is sent after the revive and says what it did (F252, a2213a13, addendum 2027)
    "1315",  # FOLDED_DONE - the judged row records its complexity; a family-level reader measures its holdout cost (F306, fe580568, addendum 2035)
    "1235",  # FOLDED_DONE - forward_intake.max_drawdown reads a path to zero or below as the loss it is (F290, 3cc8c1f0, addendum 2049)
    "1289",  # FOLDED_DONE - the alignment window refuses backward bar closes; no older bar is handed out as the latest (F299, ed586159)
    "1236",  # FOLDED_DONE - BucketModel fits at its own round-trip cost and refuses statistics computed at another (F291, 869a2ce7, addendum 2058)
    "1310",  # FOLDED_DONE - a judged calendar rule records its timing luck over its own lagged calendars (F303, ffa20c4a)
    "1311",  # FOLDED_DONE - a judged row records its path through ten named, sourced crisis windows (F303, ffa20c4a)
    "1696",  # FOLDED_DONE - the release replay's unchanged and unmeasured lists name strategies, not leg keys (F16, 28a82827, addendum 2066)
    "1233",  # FOLDED_DONE - a config key no code reads is legal only at the value the code implements (F288, f322a558)
    "1325",  # FOLDED_DONE - the decision configuration is validated against a declared schema; code switches are censused (F288, f322a558, d02565f2)
    "1286",  # FOLDED_DONE - close_queue.py status and report are reads; starting the runner is the named `start` act (F296, b7070901)
    "1285",  # FOLDED_DONE - a FIXED row's reach against the adopted release is derived from git ancestry and said daily (F295, 5fc4127e1)
    "1379",  # FOLDED_DONE - the framework sizes no routeless leg and none below one venue unit (F317, 8e22bdc56)
    "1304",  # FOLDED_DONE - CPCV paths of the development span recorded beside the walk-forward (F300, 18bbdc58, addendum 2076)
    "1312",  # FOLDED_DONE - a capacity reading recorded beside every T2 budget, never gating (F304, 0b6a3f2f8, addendum 2079)
    "1365",  # FOLDED_DONE - tester intake reads identity against the spawn record, absences halt (F312, f2a88e05)
    "1368",  # FOLDED_DONE - fill receipts reconciled against the held fills they attest; the book refuses a contradiction (F315, c6b7306d4)
    "1224",  # FOLDED_DONE - a daily standing-incidents list names every unresolved P1 with its age, PROVISIONAL R-CL1224-1 (F285, f77d85738)
    "1225",  # FOLDED_DONE - an acknowledged key resolves when its condition leaves and its recurrence pages (F285, f77d85738)
    "1226",  # FOLDED_DONE - an unread source holds its keys unobserved, never resolved (F285, f77d85738)
    "1280",  # FOLDED_DONE - an ack or mute row carries its update id, act and a sender reference (F285, f77d85738)
    "1356",  # FOLDED_DONE - a ruling raise resolves by its answer, not by a newer addendum (F285, f77d85738)
    "1701",  # FOLDED_DONE - a gate's state names (UNDECIDED) never read as deciding inputs; keys read by words (F197, fe19e4513, addendum 2088)
})

#: ~~FOLDED_CL_BASELINE = 26~~ — SUPERSEDED 2026-10-06 by `FOLDED_CL_IDS`
#: above, and kept struck because the file's history is how a reader tells a
#: fold from a logging. **The 26 was the `fx` session's line**, its second
#: raise of that day, for CL-114 (the freeze path written, honoured and
#: observed by nothing) logged AND folded onto `I59 HC-ZERO-TOLERANCE-RAISE`
#: in one act — which is why only the folded side moved. Carried here with its
#: attribution on that session's explicit agreement; it declined to commit on
#: a peer's ask, correctly, that being its user's call. The earlier raise the
#: same day, to 25, was this session's L09 fold of CL-22 and CL-76 (addendum
#: 609). Both are now ids in the set, where neither can overwrite the other.
FOLDED_CL_BASELINE = len(FOLDED_CL_IDS)   # derived; no longer hand-maintained
#: `R-7` (addendum 608's sitting): CL-114 — the freeze path is written,
#: honoured and observed by nothing — is logged AND folded onto `I59
#: HC-ZERO-TOLERANCE-RAISE` in the same act, so `UNFOLDED_CL_BASELINE` stays at
#: 88 and only this count moves. That is the case the note above describes:
#: a logged-and-folded fault is invisible to the unfolded count, and this is
#: the ratchet that sees it. The earlier raise, same day, was:
#: RAISED 2026-10-06 by the L09 fold (addendum 609):
#: CL-22 and CL-76 both map to `CR-SCREEN-CORE`. MEASURED at 25 of 113 active
#: CL issuances. **CL-76's own row is in `MISSHAPED_ROWS` and carries no
#: "folded as" note** — it cannot be written safely and L08 refused mechanical
#: repair of such rows on principle, so `CL_DISPOSITION` is the record of its
#: fold, which is what this test reads in any case.
#:
#: The previous occupant, kept because the file is append-only:
#: ~~23~~  # MEASURED 2026-10-06: raised by the L08 fold of
#: CL-107 and by the concurrent session's CL-108..110 (HC-DETECTOR-REPAIR),
#: which that session asked be counted here so the two commits do not fight
#: over one literal. 19 of the 23 pre-date today.


def _cl(index):
    return [i for i in index.issuances if i.prefix == "CL"]


def test_the_fault_log_parses_as_an_issuance_site(index):
    """The probe that NOTHING ISSUES IT used to print: every bold CL id is seen.

    ~~`assert ids and ids[0] == 1 and ids == list(range(1, len(ids) + 1))`~~ —
    struck 2026-10-07 by F27 (CL-117), as a CHECK repair recorded apart from the
    intake door's build (R3). Contiguity asserted something the docstring does
    not claim and the estate's issuance cannot support: CL-124..CL-127 were
    issued to no row by the abolished wave-1 id block (addendum 614) while
    CL-128/CL-129 were PUBLISHED, so the old check could never pass again and
    no renumbering is allowed (RFC 8141 §5). The repair keeps every protection
    the old line gave and states its claim: a row the parser misses fails; an
    id that is neither issued nor DECLARED withdrawn, with a reason, fails; a
    withdrawn id that is issued fails (CNA Rules v4.0 §4.5.3.5). The rule and
    its plants: `fault_intake.id_space_problems`, `tests/test_fault_intake.py`.
    """
    import re as _re
    from adaptive_apex.governance.fault_intake import (WITHDRAWN_FAULT_IDS,
                                                       id_space_problems)
    from adaptive_apex.governance.id_registry import BUILD_DIR, DEFAULT_VAULT
    ids = sorted(int(i.local) for i in _cl(index))
    assert ids and ids[0] == 1, ids[:5]
    log = DEFAULT_VAULT.joinpath(*BUILD_DIR, "open-items.md")
    carried = [int(n) for n in _re.findall(r"(?m)^\| \*{0,2}CL-(\d+)\*{0,2} \|",
                                           log.read_text(encoding="utf-8"))]
    assert id_space_problems(ids, carried, WITHDRAWN_FAULT_IDS) == []


def test_the_folded_fault_set_may_only_grow(index):
    """The invariant the unfolded count cannot carry: a fold is never undone.

    A fault id that HAD a disposition and lost one is a fold reverted — the
    register row renamed, retired or deleted while the fault still points at
    it. The unfolded count rises on that AND on an ordinary logged fault, so
    it cannot separate them; this can, because logging a fault does not change
    the folded count at all.
    """
    folded = {i.local for i in _cl(index)
              if i.is_active and i.local in CL_DISPOSITION}

    # THE RATCHET IS A GROW-ONLY SET, NOT A COUNT. `declared` is a watermark:
    # every id that has ever been folded. The claim is containment, which is
    # monotone and merges by union (Shapiro et al. 2011 G-Set), so two
    # sessions folding concurrently cannot lose each other's update. The
    # COUNT form could not say that: each session recomputed one literal from
    # a register the other was writing, and it broke twice on 2026-10-06.
    # Research: `research/R-ORCH-monotonic-ratchet.md`.
    missing = sorted(FOLDED_CL_IDS - folded, key=int)
    if missing:
        # TWO CAUSES, SEPARATED — the `fx` session's condition. An id that the
        # disposition map NEVER had is a typo in this set and would fail
        # forever while reading as an undone fold.
        never = sorted((i for i in missing if i not in CL_DISPOSITION),
                       key=int)
        left = sorted((i for i in missing if i in CL_DISPOSITION), key=int)
        raise AssertionError(
            f"the folded set lost {len(missing)} id(s): {missing}. "
            + (f"FOLD UNDONE for {left} — these ids still carry a disposition "
               f"but their fault row is no longer active, so a register row "
               f"was renamed, retired or deleted. " if left else "")
            + (f"NEVER DECLARED: {never} — these ids are in FOLDED_CL_IDS and "
               f"have no CL_DISPOSITION entry at all, which is a TYPO in that "
               f"set rather than an undone fold. Do not go looking for a fold "
               f"that never existed. " if never else "")
            + "A logged fault cannot cause either: logging leaves the folded "
              "set untouched.")


def test_a_planted_undone_fold_is_caught(index):
    """The probe must fire before its zero is worth anything."""
    planted = dict(CL_DISPOSITION)
    planted.pop("57")
    folded = {i.local for i in _cl(index) if i.is_active and i.local in planted}
    # The SET form names the id that left, which the count form could not.
    missing = FOLDED_CL_IDS - folded
    assert missing == {"57"}, missing
    assert len(folded) == len(FOLDED_CL_IDS) - 1


@pytest.fixture(scope="module")
def pinned_index():
    """The registers AT `UNFOLDED_CL_VAULT` (CL-335). Raises, naming the commit,
    when the vault does not hold it - a pin is refused, never read as empty."""
    from adaptive_apex.governance.id_registry import build_index_at
    return build_index_at(DEFAULT_VAULT, UNFOLDED_CL_VAULT)


def test_the_ratchet_pin_is_a_full_commit_id():
    """A pin that can move is no pin: "HEAD" or a branch name is option A,
    which the replay read RED on most commits (research/R-CL335 §4)."""
    import re as _re
    assert _re.fullmatch(r"[0-9a-f]{40}", UNFOLDED_CL_VAULT), UNFOLDED_CL_VAULT


def test_the_ratchet_pair_is_the_shape_the_fold_applier_writes():
    """CL-1430 (F140, session A14, 2026-12-11). A hand fold (7c9b94c9) put a
    comment line between UNFOLDED_CL_BASELINE and UNFOLDED_CL_VAULT; this file's
    own tests stayed green, and `fold_apply.apply_pin` then refused EVERY
    automatic fold ("the ratchet pair is not one UNFOLDED_CL_BASELINE line
    followed by its UNFOLDED_CL_VAULT"). The applier owns the shape, so this
    asks the applier itself, at the pair's own values: a fold that breaks the
    pair now fails here, in the folding session's own focused set."""
    from adaptive_apex.governance import fold_apply as _FA
    text = Path(__file__).read_bytes().decode("utf-8")
    measured = {"count": UNFOLDED_CL_BASELINE, "pin": UNFOLDED_CL_VAULT, "left": [], "arrived": []}
    assert _FA.apply_pin(text, measured, on="2026-12-11", cluster="F140-CLOSE-COST",
                         session="A14", addendum=0) == text


def test_the_unfolded_fault_set_may_only_shrink(pinned_index, index):
    """Read AT THE PIN (CL-335). The rows logged since the pin are NAMED by a
    non-gating warning and fail nothing: each is held the day it is logged by
    its FAULT_CLASS entry and its cluster, and the next fold re-pins."""
    import warnings
    from adaptive_apex.governance.id_registry import (cl_ids_since_pin,
                                                      unfolded_cl_ids)
    undeclared = unfolded_cl_ids(pinned_index, CL_DISPOSITION)
    since = cl_ids_since_pin(pinned_index, index)
    if since:
        warnings.warn(
            f"CL-335 (non-gating): {len(since)} fault row(s) on the vault working "
            f"copy are not at the ratchet pin {UNFOLDED_CL_VAULT[:7]}: "
            + ", ".join(f"CL-{n}" for n in since)
            + " - each is its own cluster's to fold; the next fold re-pins.")
    assert len(undeclared) <= UNFOLDED_CL_BASELINE, (
        f"{len(undeclared)} fault ids have no disposition against a baseline of "
        f"{UNFOLDED_CL_BASELINE}: a fault was logged or a fold was undone — "
        f"either fold it (vault 05-build/fault-build-order.md) or lower the "
        f"baseline only when a cluster lands")


def test_every_register_id_a_fault_disposition_names_is_a_live_register_row(index):
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    dangling = [f"CL-{local} -> {row}"
                for local, disposition in sorted(CL_DISPOSITION.items())
                if disposition not in LITERALS
                for row in disposition.split() if row not in live]
    assert not dangling, dangling


def test_a_planted_unfolded_fault_is_caught(pinned_index, index):
    """The probe must fire before its zero is worth anything.

    Read AT THE PIN (CL-335): the equality with the literal now holds the
    literal tight against a fixed commit - a fold that adds a disposition and
    leaves the literal high reads RED here - and no peer's uncommitted row
    can move it. The disposition-name half below still reads the live index:
    it asks whether a NAME is a live row, which the pin does not change."""
    from adaptive_apex.governance.id_registry import unfolded_cl_ids
    planted = dict(CL_DISPOSITION)
    planted.pop("37")
    undeclared = unfolded_cl_ids(pinned_index, planted)
    assert "37" in undeclared and len(undeclared) == UNFOLDED_CL_BASELINE + 1
    planted = dict(CL_DISPOSITION)
    planted["37"] = "CR-PILOT-TRADE-UNIT-RENAMED"
    key = ISSUANCE_SITES[0].key
    live = {i.qualified for i in index.issuances if i.site_key == key}
    assert planted["37"] not in live


def test_the_fault_disposition_map_does_not_invent_faults(index):
    issued = {i.local for i in _cl(index)}
    phantom = sorted(set(CL_DISPOSITION) - issued)
    assert not phantom, phantom
