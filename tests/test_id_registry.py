r"""REG-40's pin: no two registers may issue the same id.

**THE PIN IS SPLIT IN TWO, AND THE SPLIT IS THE FINDING.** Stated literally,
the pin is false today and cannot be made true: 27 bare tokens already
resolve into more than one declared space, every one of them is cited by
dated addenda in an append-only ledger, and reassigning an identifier is both
what RFC 8141 Section 5 forbids and not engineering's act on a governance
register. So the pin is enforced as:

  FORWARD     `bare_issuances_at_open_sites()` is EMPTY. Every site that
              issues bare tokens is declared CLOSED, so a new
              un-namespaced id cannot be created. This is the half that
              stops the next collision.
  HISTORICAL  the bare census is a RATCHET. It may shrink; it may not grow.

**IT DETECTS AND REPORTS; IT NEVER AMENDS.** Same posture and same reason as
`test_register_size_conformance.py`, which states it for itself.

SKIPPING
---------
These tests read the vault, which is granted by `--add-dir` and legitimately
absent in some environments. They skip on ABSENCE ONLY. A register that is
present but reshaped raises `RegisterShapeChanged` and FAILS, because a
silent empty parse reports zero collisions and reads exactly like a clean
register — and `test_a_reshaped_register_fails_rather_than_reading_clean`
plants that case to prove the distinction holds.
"""

from __future__ import annotations

import re
import shutil

import pytest

from adaptive_apex.governance import id_registry as idreg
from adaptive_apex.governance.id_registry import (
    BARE_LOCAL, ISSUANCE_SITES, NAMESPACES, QUALIFIED, RegisterShapeChanged,
    SpaceStatus, build_index, vault_present,
)

pytestmark = pytest.mark.skipif(
    not vault_present(),
    reason="vault not mounted; these read 05-build/ and skip by absence only",
)


#: MEASURED 2026-09-25 by `tools/id_namespace.py --report`, and cross-checked
#: against two figures the vault counted BY HAND: open-items' own struck
#: correction enumerates the eighteen legacy ids *"3, 4, 6, 7, 8, 9, 11, 13,
#: 15, 16, 21, 23, 28, 30, 35, 38, 43, 54 — counted"*, which this parser
#: returns exactly; and the live register's 59 rows. Two methods, one answer.
#:
#: **RAISED 74 -> 78 ON 2026-09-25, AND THE REASON MATTERS MORE THAN THE
#: NUMBER: a COVERAGE change is not an ISSUANCE change.** `32a` through `32d`
#: are issued inside a parent item's own ordered table, a shape the declared
#: sites did not read, so the tokens existed all along and the index could
#: not see them. Found by reading that table for `REG-36a` — whose pin needs
#: `32a` — and not by any check here.
#:
#: **THE HAZARD THIS CREATES, STATED:** the ratchet cannot tell "a new id was
#: issued" from "the parser learned to see an old one", and both grow this
#: set. So a rise here is only ever legitimate with a named coverage change
#: beside it, as above. A rise with no such note is the thing the test is
#: for.
BARE_CENSUS_BASELINE = frozenset(
    [str(n) for n in range(1, 59)]
    + ["32a", "32b", "32c", "32d",
       "35a", "35b", "35c", "35d", "35e", "36a", "36b",
       "37a", "37b", "37c",
       "39a", "39b", "39c", "39d", "39e", "39f"]
)


@pytest.fixture()
def index():
    return build_index()


@pytest.fixture()
def planted_vault(tmp_path):
    """A writable copy of the four registers, for the cases that MUST fire."""
    dst = tmp_path / "05-build"
    dst.mkdir(parents=True)
    src = idreg.DEFAULT_VAULT / "05-build"
    for site in ISSUANCE_SITES:
        target = dst / site.register
        if not target.exists():
            shutil.copy2(src / site.register, target)
    return tmp_path


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

def test_no_new_bare_id_can_be_issued(index):
    """FORWARD HALF. A bare token at an open site is the next collision."""
    offenders = index.bare_issuances_at_open_sites()
    assert offenders == (), (
        "a register issued an id without a namespace prefix: "
        + "; ".join(f"{i.register}:{i.line} {i.local!r}" for i in offenders)
    )


def test_every_bare_issuing_site_is_declared_closed():
    """The mechanism BEHIND the forward half, asserted directly.

    The previous test passes vacuously if no site issues bare tokens at all.
    This one states the structural reason it passes: bareness is confined to
    sites that may not issue again.
    """
    for site in ISSUANCE_SITES:
        if site.default_prefix is not None:
            assert site.closed, f"{site.key} issues bare tokens while open"


def test_the_bare_census_is_a_ratchet_that_may_only_shrink(index):
    """HISTORICAL HALF.

    The UNION across closed sites, not a per-site set: a retirement MOVES a
    token from open-items' legacy table to retired-items, which grows one
    site and shrinks another while leaving the union unchanged. A per-site
    pin would turn red on a legitimate retirement, and a check that fires on
    correct behaviour gets switched off.
    """
    union = set()
    for locals_ in index.bare_census().values():
        union |= locals_
    grew = union - BARE_CENSUS_BASELINE
    assert not grew, (
        f"new bare ids issued since the baseline: {sorted(grew)}. "
        "Namespace them — see adaptive_apex/governance/id_registry.py."
    )


def test_a_planted_bare_id_at_an_open_site_is_caught(planted_vault):
    """THE PROBE MUST FIRE BEFORE ITS ZERO IS WORTH ANYTHING.

    The live register is the only open site. A bare id written into it is
    exactly the defect that struck open-items' row `38` inside an hour.
    """
    reg = planted_vault / "05-build" / "open-items.md"
    text = reg.read_text(encoding="utf-8").splitlines()
    # **Planted by CELL, not by literal substring.** The first draft
    # searched for `"| A01 | REG-40 |"` and broke the moment the register
    # was column-aligned: the parser strips padding and the test did not,
    # so a cosmetic edit turned a real probe red. Structure over text —
    # the fourth time that lesson landed in one session.
    for n, line in enumerate(text):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # DERIVED from the declared site, not restated: `Order` landed after
        # `Seq` on 2026-10-02 and both the width and the id's index moved. A
        # literal 12 and a literal 1 here turned a real probe red for a reason
        # that had nothing to do with what it probes.
        ncols = len(ISSUANCE_SITES[0].header)
        id_col = ISSUANCE_SITES[0].id_column
        if len(cells) == ncols and cells[0] == "A01" and cells[id_col] == "REG-40":
            cells[id_col] = "40"
            text[n] = "| " + " | ".join(cells) + " |"
            break
    else:                                                      # pragma: no cover
        pytest.fail("could not find the A01 row to plant into")
    reg.write_text("\n".join(text), encoding="utf-8")

    offenders = build_index(planted_vault).bare_issuances_at_open_sites()
    assert [i.local for i in offenders] == ["40"]


def test_a_planted_new_bare_id_grows_the_census(planted_vault):
    """The ratchet fires on a genuinely new bare id, not only on a move."""
    reg = planted_vault / "05-build" / "retired-items.md"
    text = reg.read_text(encoding="utf-8")
    # The anchor is whitespace-tolerant since F46 (2026-10-09, addendum 669):
    # ~~`"| 1   | **Sharia authority named**"`~~ matched the padding an editor's
    # table re-render left on that row, which F46 removed — and a `replace`
    # that matches nothing plants nothing, so the test failed for a reason
    # unrelated to its claim. The assertion below is unchanged.
    anchor = re.compile(r"^\| 1 +\| \*\*Sharia authority named\*\*", re.M)
    assert anchor.search(text), "the row this test plants beside is gone"
    text = anchor.sub(lambda m: "| 59  | A planted retirement that never happened |  |  |  |\n"
                      + m.group(0), text, count=1)
    reg.write_text(text, encoding="utf-8")

    union = set()
    for locals_ in build_index(planted_vault).bare_census().values():
        union |= locals_
    assert "59" in union - BARE_CENSUS_BASELINE


# --------------------------------------------------------------------------
# A RESHAPED REGISTER MUST FAIL, NOT READ CLEAN
# --------------------------------------------------------------------------

def test_a_reshaped_register_fails_rather_than_reading_clean(planted_vault):
    """The distinction the skip depends on.

    A register that is ABSENT is an environment without the vault, and the
    module's `vault_present()` is what the skip consults. A register that is
    PRESENT but no longer parses is a real divergence, and it must not be
    allowed to read as "nothing found" — which is indistinguishable from a
    clean register.
    """
    reg = planted_vault / "05-build" / "open-items.md"
    lines = reg.read_text(encoding="utf-8").splitlines()
    # **Reshaped by CELL, not by literal substring.** The first draft
    # matched `"| Seq | id | Item | Owner |"`, which stopped matching the
    # moment the register was column-aligned — so the test planted
    # nothing and passed while reshaping no register at all. A probe that
    # silently stops probing is worse than no probe.
    for n, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if tuple(cells) == ISSUANCE_SITES[0].header:
            cells[0] = "Order"
            lines[n] = "| " + " | ".join(cells) + " |"
            break
    else:                                                      # pragma: no cover
        pytest.fail("could not find the live header to reshape")
    reg.write_text("\n".join(lines), encoding="utf-8")

    with pytest.raises(RegisterShapeChanged) as exc:
        build_index(planted_vault)
    assert "open-items.md" in str(exc.value)


def test_an_absent_register_raises_and_does_not_read_clean(tmp_path):
    (tmp_path / "05-build").mkdir()
    with pytest.raises(RegisterShapeChanged):
        build_index(tmp_path)


def test_vault_present_is_what_the_skip_consults(tmp_path):
    assert vault_present() is True
    assert vault_present(tmp_path) is False


# --------------------------------------------------------------------------
# RESOLUTION — the part the pin does not require, and the defect's real cost
# --------------------------------------------------------------------------

def test_the_items_33_and_34_defect_is_now_answerable(index):
    """Addendum 412 section 2(iii), reproduced and closed.

    `REG-35c` named its blocker as *"items 33 and 34"*. Resolved inside
    open-items those are retired rows about scorecard columns that no longer
    exist, so the row read as having NO BLOCKER. Both spaces now come back
    from one call, and neither is picked for the reader.
    """
    for token in ("33", "34"):
        spaces = {i.prefix for i in index.resolve(token)}
        assert "CPB" in spaces, f"{token}: the live build item is missing"
        assert "RET" in spaces, f"{token}: the retired row is missing"


def test_the_struck_38_is_still_issued_and_still_resolvable(index):
    """RFC 8141 Section 5: never reassigned to a different resource.

    open-items' namespaced row `38` collided with legacy #38 and was struck
    the same day. A struck id is ISSUED — it is the record of a token that
    was reused, and it is the reason the token may never be issued again.
    """
    hits = index.resolve("38")
    assert len(hits) >= 3, [h.qualified for h in hits]
    assert any(not h.is_active for h in hits), (
        "the struck row vanished from the index; it was dropped once "
        "already, by a draft that returned None for a token belonging to "
        "no declared space")
    assert {h.prefix for h in hits} >= {"LEG", "M14", "CPB"}


def test_candidates_never_collapse_to_one_answer(index):
    """The guard on the measured wrong answer.

    A draft that returned the unique candidate resolved cost-and-paper's
    item 35 — the ROUTING item — to `LEG-35`, a different item, because the
    live register issues `REG-35a` through `REG-35e` and never a bare
    `REG-35`. That is the very defect this module exists to catch,
    reproduced by the module.
    """
    assert set(index.candidates_for("35")) >= {"CPB-35", "LEG-35"}
    assert "REG-35" not in index.candidates_for("35")


# --------------------------------------------------------------------------
# THE DECLARATION ITSELF
# --------------------------------------------------------------------------

def test_every_prefix_is_declared_once_and_is_matchable():
    prefixes = [n.prefix for n in NAMESPACES]
    assert len(prefixes) == len(set(prefixes)), "a prefix was reassigned"
    for prefix in prefixes:
        m = QUALIFIED.match(f"{prefix}-x")
        assert m and m.group(1) == prefix, (
            f"{prefix} is declared but QUALIFIED cannot match it — a "
            f"namespace nothing can parse is not a namespace")


def test_every_declared_namespace_names_its_issuing_authority():
    """RFC 8141 Section 5.1's question, asked of each space.

    A space with no named authority cannot answer "who may issue into
    this?", which is the question that decides whether a new row is
    legitimate.
    """
    for n in NAMESPACES:
        assert n.authority.strip(), n.prefix
        assert n.note.strip(), n.prefix
        assert isinstance(n.status, SpaceStatus)


def test_every_site_declares_a_header_or_a_heading_pattern():
    for site in ISSUANCE_SITES:
        if site.kind == "table":
            assert site.header and site.id_column >= 0, site.key
        else:
            assert site.heading_pattern, site.key
            re.compile(site.heading_pattern)


def test_a_citation_heading_is_not_read_as_an_issuance(index):
    """The parser defect the first measurement made, pinned so it stays fixed.

    `## FIRST — items 35 AND 36 go above everything` argues ABOUT two items
    and issues neither; `#### DATED REVERSAL ... item 37's RECOMMENDATION` is
    a dated note inside item 37's own section. Both read as second issuances
    until the heading pattern required the singular, the top level and a
    non-possessive.
    """
    cpb = [i for i in index.issuances
           if i.register == "cost-and-paper-build-order.md"]
    for local in ("35", "37"):
        same = [i for i in cpb if i.local == local]
        assert len(same) == 1, (
            f"item {local} reads as issued {len(same)} times: "
            + "; ".join(f"line {i.line}" for i in same))


def test_the_legacy_count_matches_the_figure_the_vault_counted_by_hand(index):
    """Two methods, one answer — the parser's own validation.

    open-items' struck correction enumerates the legacy ids and says
    *"counted"*. This parser reaches the same set structurally. Where a
    hand count and a parse agree, both are worth more than either alone;
    where they disagree, this test says so before anything is built on it.
    """
    stated = {"3", "4", "6", "7", "8", "9", "11", "13", "15", "16",
              "21", "23", "28", "30", "35", "38", "43", "54"}
    legacy = {i.local for i in index.issuances if i.prefix == "LEG"}
    assert legacy == stated


def test_a_token_belonging_to_no_declared_space_is_named_not_dropped(index):
    """`?` is a finding, not a parse failure.

    The one member today is open-items' struck `38`, written into the
    superseded namespaced table under no prefix at all — which is why it
    could collide. Recording it is what makes the collision visible; the
    draft that dropped it reported a clean register.
    """
    orphans = [i for i in index.issuances if i.prefix == "?"]
    assert [(i.local, i.state.value) for i in orphans] == [("38", "STRUCK")]


def test_bare_local_still_describes_what_the_registers_write(index):
    """The shape assumption, asserted rather than assumed."""
    for i in index.issuances:
        if not i.qualified_at_source and i.prefix != "?":
            assert BARE_LOCAL.match(i.local), (
                f"{i.register}:{i.line} issues {i.local!r}, which BARE_LOCAL "
                f"does not describe")
