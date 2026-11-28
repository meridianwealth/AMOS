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

from adaptive_apex.governance import git_env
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


@pytest.fixture(scope="module")
def verdicts():
    """The live index, built ONCE per module per worker (F22 / CL-698).

    It was function-scoped, so each of the eight tests taking it rebuilt the
    whole index; at about ten minutes a build, a worker that drew them ran
    for over an hour (measured 2026-11-12/13, research/R-F22-cl698-cl700.md
    Part B). The verdicts are frozen dataclasses in a tuple and no test taking
    this fixture patches anything, so sharing one build changes no assertion."""
    return build_done_index(ledger=ledger_text())


# --------------------------------------------------------------------------
# THE TWO PINS, VERBATIM FROM THE BUILD ORDER
# --------------------------------------------------------------------------

def _cells(**named):
    """The live register's cells, built BY NAME from its declared header.

    **The positional tuples this replaces were silently wrong the moment a
    column was inserted.** `Order` landed after `Seq` on 2026-10-02 and every
    cell shifted one right, so `Status` was read from `Item`'s position and a
    plant asserting CLAIMED-NOT-VERIFIED quietly became NOT-CLAIMED — the plant
    still ran, and no longer tested the thing in its own name.

    Keys are header names lowercased with spaces as underscores
    (`blocked_on`, `verified_by`). An unknown key raises rather than being
    dropped, because a silently ignored cell is how a plant stops planting.
    """
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES
    header = ISSUANCE_SITES[0].header
    slots = {h.lower().replace(" ", "_"): i for i, h in enumerate(header)}
    unknown = set(named) - set(slots)
    if unknown:
        raise AssertionError(
            f"no such register column(s): {sorted(unknown)}; "
            f"the header is {header}")
    out = [""] * len(header)
    for key, value in named.items():
        out[slots[key]] = value
    return tuple(out)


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
    # ~~assert verdict.commit == "9b0f0a2"~~ (2026-10-23, F22: compared by identity, see _same_commit)
    assert _same_commit(verdict.commit, "9b0f0a2"), (verdict.commit, verdict.why)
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
        cells=_cells(
            seq="Z99", id="REG-999", item="a build that never happened",
            owner="engineering", status="**BUILT 2099-01-01**",
            blocked_on="none", tier="1", workstream="multiplier",
            milestone="all", pinned_by="pinned",
            verified_by="`adaptive_apex/governance/authority.py`",
            source="999"),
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
        cells=_cells(
            seq="Z98", id="REG-998", item="names nothing",
            owner="engineering", status="**BUILT 2026-09-25**",
            blocked_on="none", tier="1", workstream="multiplier",
            milestone="all", pinned_by="pinned", verified_by="—",
            source="998"),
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
        cells=_cells(
            seq="Z97", id="REG-997", item="still open", owner="engineering",
            status="OPEN", blocked_on="none", tier="1",
            workstream="multiplier", milestone="all", pinned_by="pinned",
            verified_by="—", source="997"),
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


def test_the_by_name_cell_builder_is_IMMUNE_to_a_shifted_column(monkeypatch):
    """`_cells` claims values land by NAME, not position. Claims get checked.

    **The positional tuples this replaced failed silently**: `Order` landed
    after `Seq` on 2026-10-02, every cell shifted one right, `Status` was read
    from `Item`'s slot, and a plant asserting CLAIMED-NOT-VERIFIED quietly
    became NOT-CLAIMED. The plant still ran and no longer tested its own name,
    which is the worst way for a test to break.

    So the immunity is exercised rather than asserted: a column is inserted at
    the FRONT, shifting everything, and each value must still land under its own
    name. An unmentioned column must come back blank, and an unknown name must
    RAISE — a silently dropped cell is how a plant stops planting.
    """
    from adaptive_apex.governance import id_registry as idreg

    site = idreg.ISSUANCE_SITES[0]
    before = _cells(seq="S", id="ID", status="ST", source="SRC")
    assert before[site.header.index("Status")] == "ST"

    shifted = idreg.Site(
        register=site.register, kind=site.kind,
        header=("Zzz",) + site.header, id_column=site.id_column + 1,
        heading_pattern=site.heading_pattern,
        default_prefix=site.default_prefix, closed=site.closed, what=site.what)
    monkeypatch.setattr(idreg, "ISSUANCE_SITES",
                        (shifted,) + idreg.ISSUANCE_SITES[1:])

    after = _cells(seq="S", id="ID", status="ST", source="SRC")
    assert len(after) == len(before) + 1
    assert after[shifted.header.index("Status")] == "ST"
    assert after[shifted.header.index("id")] == "ID"
    assert after[shifted.header.index("Seq")] == "S"
    assert after[0] == "", "an unmentioned column must be blank, not shifted into"

    with pytest.raises(AssertionError, match="no such register column"):
        _cells(not_a_column="x")


# --------------------------------------------------------------------------
# F21 / CL-111 — the claim is the Status cell's LEADING word, never prose
# --------------------------------------------------------------------------
#
# `test_no_row_in_the_register_is_a_false_done` asks whether a claim is
# BACKED. CL-111 is a defect in whether a claim was MADE, so that test was
# green over four rows that declared OPEN and graded DONE (2026-10-06). These
# ask the other question, each with a RED plant and a GREEN twin on one path.

def _plant(status, verified_by="`adaptive_apex/research/pilot_test.py`",
           local="995"):
    return Issuance(
        qualified=f"REG-{local}", prefix="REG", local=local,
        register="open-items.md", line=1, state=IssuanceState.ACTIVE,
        text="F21 plant", qualified_at_source=True, site_key=LIVE_SITE,
        cells=_cells(seq="Z95", id=f"REG-{local}", item="F21 plant",
                     owner="engineering", status=status, blocked_on="none",
                     tier="1", workstream="multiplier", milestone="all",
                     pinned_by="pinned", verified_by=verified_by,
                     source=local))


def test_a_row_declaring_OPEN_with_BUILT_in_its_prose_is_not_graded_done(
        ledger):
    """RED plant: L01's own Status, verbatim in shape. Before F21 this read
    BUILT-AND-VERIFIED against `b449fb6` — DONE, for a row whose first word
    is OPEN and whose open work is named in the same cell."""
    from adaptive_apex.governance.done_index import part_built
    v = verify_item(_plant(
        "**OPEN — mechanism BUILT 2026-10-05 (addendum 580)**; the live "
        "loop's wiring is NOT done"), ledger)
    assert v.state == NOT_CLAIMED, v.why
    assert v.declared == "OPEN" and v.built_in_prose
    assert part_built((v,)) == (v,)


def test_its_twin_declaring_BUILT_on_the_same_files_is_verified(ledger):
    """GREEN twin: the same date, the same file, BUILT as the leading word —
    so the plant above is refused for what it DECLARES, not for its files."""
    v = verify_item(_plant("**BUILT 2026-10-05 (addendum 580)**"), ledger)
    assert v.state == BUILT_AND_VERIFIED, v.why
    assert v.declared == "BUILT" and not v.built_in_prose


@pytest.mark.parametrize("status, declared", [
    ("BUILT 2026-09-25 (addendum 413)", "BUILT"),
    ("**OPEN — mechanism BUILT 2026-10-05**", "OPEN"),
    ("record BUILT 2026-10-05 (addendum 571); wiring OPEN", "RECORD"),
    ("☑ **CLOSED** — conditions met", "CLOSED"),
    ("✅ **BUILT 2026-09-24**", "BUILT"),
    ("OPEN-NOT-BLOCKING 2026-10-01", "OPEN-NOT-BLOCKING"),
    # the ledger's own rule: struck text is retracted, so it declares nothing
    ("~~OPEN~~ **BUILT 2026-10-06**", "BUILT"),
    ("~~BUILT 2026-10-01~~ OPEN — reverted", "OPEN"),
    ("", ""),
])
def test_declared_state_reads_the_first_unstruck_word_only(status, declared):
    from adaptive_apex.governance.done_index import declared_state
    assert declared_state(status) == declared


def test_no_live_row_is_graded_on_a_word_it_does_not_declare(verdicts):
    """The estate-wide half: every verdict that grades a claim declares BUILT,
    and every row carrying BUILT only in prose is listed, never silent."""
    from adaptive_apex.governance.done_index import part_built
    for v in claimed(verdicts):
        assert v.declared == "BUILT", (v.item, v.declared, v.why)
    for v in part_built(verdicts):
        assert v.state == NOT_CLAIMED and v.declared != "BUILT", v.item


# --------------------------------------------------------------------------
# F21 / CL-101 — a commit verifies only if its content SURVIVES
# --------------------------------------------------------------------------
#
# Replayed on the logged instance, in real history that cannot move:
# `a01186d` added `scripts/mc_cost_block_symbol_ns.py` on 2026-10-03 and
# `e0eef19` deleted it 24 seconds later.

_CL101_FILE = "`scripts/mc_cost_block_symbol_ns.py`"


def test_a_claim_on_a_REVERTED_commit_is_not_verified(ledger):
    """RED plant: graded at `e0eef19`, the pre-F21 rule credited `a01186d`
    over a file that did not exist at that revision."""
    v = verify_item(_plant("BUILT 2026-10-03", _CL101_FILE, "994"),
                    ledger, rev="e0eef19")
    assert v.state == CLAIMED_NOT_VERIFIED, v.why
    assert "a01186d" in v.why and "CL-101" in v.why


def test_the_same_claim_before_the_revert_is_verified(ledger):
    """GREEN twin: the same row graded at `a01186d` itself, where the content
    exists — so the plant is refused for the revert, not for the row."""
    v = verify_item(_plant("BUILT 2026-10-03", _CL101_FILE, "994"),
                    ledger, rev="a01186d")
    assert v.state == BUILT_AND_VERIFIED, v.why
    assert _same_commit(v.commit, "a01186d"), v.commit   # ~~== "a01186d"~~ (2026-10-23, F22)


def test_a_NAMED_commit_that_was_reverted_names_nothing(ledger):
    """The named-commit path had the same hole: naming `a01186d` verified the
    row at `e0eef19` by touch alone."""
    v = verify_item(_plant("BUILT 2026-10-03 in `a01186d`", _CL101_FILE,
                           "993"), ledger, rev="e0eef19")
    assert v.state == CLAIMED_NOT_VERIFIED, v.why


def test_a_misdated_claim_is_refused_with_the_surviving_commit_named(ledger):
    """At HEAD the file exists — re-committed by `948fce9` on 2026-10-05 —
    so a claim dated 2026-10-03 is a claim dated before its code landed. It
    is refused (crediting a later day's commit would let any later edit stand
    in for a reverted build) and the refusal names the repair."""
    v = verify_item(_plant("BUILT 2026-10-03", _CL101_FILE, "992"), ledger)
    assert v.state == CLAIMED_NOT_VERIFIED, v.why
    assert "948fce9" in v.why and "mis-dated" in v.why


# --------------------------------------------------------------------------
# F56 / CL-160 — A COMMIT VERIFIES A CLAIM IT CAN CONTAIN, AND SAYS HOW
# --------------------------------------------------------------------------
#
# The verification asked whether a commit TOUCHED a file the claim names,
# never whether it could CONTAIN the claim. Measured 2026-10-09: five rows
# read BUILT-AND-VERIFIED while naming a module NO commit had ever held, four
# credited to `346b10c`, a WIP snapshot of 11:08 on 2026-10-08. The real-
# history pins below grade at `b457bcc`, the HEAD on which it was measured,
# so they cannot move when the builds are later committed.

_F56_REV = "b457bcc"
_F43_MODULE = "`adaptive_apex/series/trusted_series.py`"
_SHARED = "`scripts/loop_background.py`"


def test_a_claim_naming_a_file_no_commit_holds_is_not_verified_by_a_peer(
        ledger):
    """RED plant, CL-160's logged instance replayed: `trusted_series.py` is
    held by no commit reachable from `b457bcc`, and `loop_background.py` was
    touched that day by `346b10c`. Before F56 that commit verified the claim.
    """
    from adaptive_apex.governance.done_index import _resolve as resolve
    if resolve("adaptive_apex/series/trusted_series.py") is None:
        pytest.skip("the F43 module is no longer on disk; the replay needs it")
    v = verify_item(_plant("BUILT 2026-10-08", f"{_F43_MODULE} {_SHARED}",
                           "990"), ledger, rev=_F56_REV)
    assert v.state == CLAIMED_NOT_VERIFIED, v.why
    assert "held by NO commit" in v.why and "CL-160" in v.why
    assert v.commit is None


def test_its_twin_naming_only_the_shared_file_still_verifies_by_TOUCH(ledger):
    """GREEN twin, and the residual pinned in its own name: the same claim
    naming ONLY the shared file is credited to `346b10c` — no file-level
    reader can separate it from a peer's commit — and it says so: the basis
    is TOUCH, and the reason tells the reader to name the commit."""
    from adaptive_apex.governance.done_index import BASIS_TOUCH
    v = verify_item(_plant("BUILT 2026-10-08", _SHARED, "989"), ledger,
                    rev=_F56_REV)
    assert v.state == BUILT_AND_VERIFIED, v.why
    assert _same_commit(v.commit, "346b10c"), (v.commit, v.why)   # ~~== "346b10c"~~ (2026-10-23, F22)
    assert v.basis == BASIS_TOUCH
    assert "NOTHING ties" in v.why and "Name the commit" in v.why


def _f56_repo(tmp_path, monkeypatch):
    """A throwaway repository the module grades instead of this one."""
    import subprocess
    from pathlib import Path

    from adaptive_apex.governance import done_index as di

    def g(*args, date=None):
        env = git_env.scrubbed()
        if date:
            env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
        return subprocess.run(["git", *args], cwd=tmp_path, env=env,
                              text=True, capture_output=True,
                              check=True).stdout.strip()

    (tmp_path / "scripts").mkdir()
    g("init", "-q")
    g("config", "user.email", "t@f56")
    g("config", "user.name", "t")
    shared = tmp_path / "scripts" / "shared_mod.py"
    shared.write_text("def shared_base():\n    return 1\n")
    g("add", "scripts/shared_mod.py")
    g("commit", "-qm", "base", date="2026-01-09T12:00:00")
    monkeypatch.setattr(di, "REPO_ROOT", Path(tmp_path))
    monkeypatch.setattr(di, "_resolve", lambda t: t if (tmp_path / t).is_file()
                        else None)
    di._clear_caches()
    return g, shared, tmp_path / "scripts" / "new_mod.py"


def _f56_row(files, status="BUILT 2026-01-10 (addendum 900)"):
    return _plant(status, " ".join(f"`{f}`" for f in files), "988")


def test_an_untracked_named_module_reads_UNCOMMITTED_at_HEAD(
        tmp_path, monkeypatch):
    """At HEAD a never-held file on disk is the window before the build's
    commit — CLAIMED-UNCOMMITTED, which the suite tolerates — never a
    verification by a peer's commit to the shared file."""
    from adaptive_apex.governance import done_index as di
    g, shared, new = _f56_repo(tmp_path, monkeypatch)
    shared.write_text(shared.read_text() + "def peer():\n    return 2\n")
    g("commit", "-qam", "F99 PEER (CL-999, addendum 901)",
      date="2026-01-10T09:00:00")
    new.write_text("def new_entry():\n    return 3\n")       # never committed
    v = di.verify_item(_f56_row(["scripts/shared_mod.py",
                                 "scripts/new_mod.py"]), "")
    assert v.state == CLAIMED_UNCOMMITTED, v.why
    assert "working tree" in v.why and "scripts/new_mod.py" in v.why


def test_a_same_day_commit_naming_the_claim_is_credited_over_a_peers(
        tmp_path, monkeypatch):
    """Two commits on ONE day were indistinguishable; one whose SUBJECT names
    the row is now preferred. Before F56 the peer's earlier commit took it."""
    from adaptive_apex.governance import done_index as di
    g, shared, new = _f56_repo(tmp_path, monkeypatch)
    shared.write_text(shared.read_text() + "def peer():\n    return 2\n")
    g("commit", "-qam", "F99 PEER (CL-999, addendum 901)",
      date="2026-01-10T09:00:00")
    shared.write_text(shared.read_text() + "def built():\n    return 4\n")
    new.write_text("def new_entry():\n    return 3\n")
    g("add", "scripts/new_mod.py")
    g("commit", "-qam", "Z95 REG-988 built (addendum 900)",
      date="2026-01-10T15:00:00")
    build = g("rev-parse", "--short=7", "HEAD")
    v = di.verify_item(_f56_row(["scripts/shared_mod.py",
                                 "scripts/new_mod.py"]), "")
    assert v.state == BUILT_AND_VERIFIED, v.why
    assert v.commit == build and v.basis == di.BASIS_LINKED, v.why


def test_a_commit_BODY_naming_the_addendum_is_not_a_tie(
        tmp_path, monkeypatch):
    """Measured on `9440a34`: *"NOT in this commit: … addenda 657-660, 662,
    663"*. A body names addenda a commit does NOT hold, so only the subject
    is read — the peer's commit stays TOUCH."""
    from adaptive_apex.governance import done_index as di
    g, shared, _ = _f56_repo(tmp_path, monkeypatch)
    shared.write_text(shared.read_text() + "def peer():\n    return 2\n")
    g("add", "scripts/shared_mod.py")
    g("commit", "-qm", "F99 PEER (CL-999, addendum 901)", "-m",
      "NOT in this commit: addenda 898, 899, 900 travel without evidence.",
      date="2026-01-10T09:00:00")
    v = di.verify_item(_f56_row(["scripts/shared_mod.py"]), "")
    assert v.state == BUILT_AND_VERIFIED and v.basis == di.BASIS_TOUCH, v.why


@pytest.mark.parametrize("subject,tied", [
    ("F48 CITED-EVIDENCE (CL-148, addendum 900): the stager refuses", True),
    ("Addendum 900: item 32's loophole closed", True),
    ("I53 + I54 built (addenda 899+900)", True),
    ("Z95 built: the reader", True),
    ("REG-988 built", True),
    ("900 of 1,340 series fitted past their prefix", False),
    ("addendum 9001 is unrelated", False),
    ("CL-Z95 is not the Seq", False),
    ("REG-9881 is a different row", False),
])
def test_the_subject_tie_reads_ids_and_the_numbers_after_addendum_only(
        monkeypatch, subject, tied):
    """A bare number in a subject is a count, never a citation; an id ties
    only as a whole token."""
    from adaptive_apex.governance import done_index as di
    monkeypatch.setattr(di, "_subject", lambda c: subject)
    assert di._subject_ties("x", ("REG-988", "Z95"), (900,)) is tied


def test_the_first_porcelain_line_is_read_whole(tmp_path, monkeypatch):
    """F56 found `_dirty` reading the FIRST status line stripped: `" M
    scripts/x.py"` became `"cripts/x.py"`, so the first dirty file was never
    seen. On this tree that line was `.gitignore`, read as `gitignore`."""
    from adaptive_apex.governance import done_index as di
    g, shared, _ = _f56_repo(tmp_path, monkeypatch)
    shared.write_text(shared.read_text() + "# dirty\n")
    assert "scripts/shared_mod.py" in di._dirty()


def test_every_live_verification_says_how_it_was_earned(verdicts):
    """A tick whose basis is unstated reads as the strongest kind. Every
    BUILT-AND-VERIFIED carries NAMED, LINKED or TOUCH, and `touch_only` is
    exactly the TOUCH ones — the weakest verifications, listed by name."""
    from adaptive_apex.governance.done_index import (
        BASIS_LINKED, BASIS_NAMED, BASIS_TOUCH, touch_only)
    verified = [v for v in verdicts if v.state == BUILT_AND_VERIFIED]
    assert verified
    assert all(v.basis in (BASIS_NAMED, BASIS_LINKED, BASIS_TOUCH)
               for v in verified), [v.item for v in verified if not v.basis]
    assert set(touch_only(verdicts)) == {v for v in verified
                                         if v.basis == BASIS_TOUCH}


def test_no_live_verification_rests_on_a_file_no_commit_holds(verdicts):
    """The estate-wide form of CL-160: no row reads BUILT-AND-VERIFIED while
    one of its files is held by no commit. Before F56, five did."""
    from adaptive_apex.governance.done_index import _never_held
    bad = [(v.item, f) for v in verdicts if v.state == BUILT_AND_VERIFIED
           for f in v.files if _never_held(f, "HEAD")]
    assert not bad, bad


def _same_commit(a: str, b: str) -> bool:
    """Do two commit references name the SAME commit? Resolved by git, never
    compared as text (2026-10-23, F22): `done_index` reports `%h`, git's
    automatic abbreviation, which grew from 7 to 8 characters once this
    repository passed 2^14 objects, so `9b0f0a23` failed `== "9b0f0a2"` though
    both name one commit, and three tests read red at HEAD on repository SIZE
    alone. The module was right; it resolves cited hashes through git."""
    import subprocess
    def full(r):
        out = subprocess.run(["git", "rev-parse", "--verify", f"{r}^{{commit}}"], capture_output=True,
                             text=True, env=git_env.scrubbed())
        return out.stdout.strip() if out.returncode == 0 else None
    fa, fb = full(a), full(b)
    return fa is not None and fa == fb


def test_a_commit_is_compared_by_identity_never_by_its_abbreviation():
    """Twin: a 7- and an 8-character abbreviation of one commit are the same
    commit. Plant: two different commits are not, and a reference git cannot
    resolve never matches."""
    assert _same_commit("9b0f0a2", "9b0f0a23")
    assert not _same_commit("9b0f0a2", "a01186d")
    assert not _same_commit("0000000", "0000000")
