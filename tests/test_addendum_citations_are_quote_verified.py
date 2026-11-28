r"""REG-35e's guardrail: a claim about the code carries a quote that is there.

The row's pin is **"QUOTE-verified citations, never keyword detection
(0 of 6)"**, and the parenthesis is the whole history: 35e was first written
as a keyword gate, and its break-test found the gate caught **none** of the
six real false alarms it was built for, because real defect claims are
phrased as findings - *unstable, unscoreable, refuted, has not reached,
contested.*

**SO THIS TEST NEVER LOOKS AT THE LANGUAGE OF A CLAIM.** It asks whether the
newest addendum names a code file and whether one of its quoted spans
literally appears in one. That question has no language judgement in it at
all, which is why the keyword attack cannot reach it.

IT BINDS THE NEWEST ADDENDUM ONLY
===================================
Stated as a choice, not discovered as a limit. Verifying every historical
addendum against the working tree goes RED whenever code legitimately moves
under a quote that was true when written - and a check that fires on correct
behaviour gets muted, which is the failure 35e's break-test named twice.
`audit_all` reports over the whole file and asserts nothing.

**THE BREAK-TEST IS BELOW, AND ONE ATTACK LANDS.** It is recorded rather than
hidden, because 35e exists precisely because its author *"verified existence
facts and never tried to defeat them"*.
"""

from __future__ import annotations

import pytest

from adaptive_apex.governance import citation_check as cc
from adaptive_apex.governance.citation_check import (
    Addendum, audit_all, ledger_text, newest, split_addenda,
    unresolvable_paths, verify,
)


@pytest.fixture()
def ledger():
    return ledger_text()


# --------------------------------------------------------------------------
# THE GATE
# --------------------------------------------------------------------------

def test_the_newest_addendum_carries_a_verified_citation(ledger):
    """The gate, at the only moment the fix is still cheap."""
    head = newest(ledger)
    assert head is not None, "no addendum found - the ledger's shape changed"
    verdict = verify(head)
    assert verdict.ok, (
        f"addendum {verdict.number} names code files "
        f"{list(verdict.paths_named)} and not one of its "
        f"{verdict.quotes_considered} quoted spans appears in any of them. "
        "Either the basis is missing or it is fabricated; this check cannot "
        "tell those apart, which is why it says UNVERIFIED."
    )


def test_every_code_path_the_newest_addendum_names_resolves(ledger):
    """A citation to a file that does not exist must not read as EXEMPT.

    Kept separate from the gate on purpose: if an unresolvable path simply
    dropped out, a typo would remove the only evidence an addendum had and
    the addendum would then pass as making no claim about the code.
    """
    head = newest(ledger)
    bad = unresolvable_paths(head.text)
    assert not bad, f"addendum {head.number} cites missing files: {bad}"


# --------------------------------------------------------------------------
# THE BREAK-TEST - five attacks, and the one that lands is recorded
# --------------------------------------------------------------------------

def _addendum(body: str) -> Addendum:
    return Addendum(999, "## Addendum 999 - planted", body, 1)


def test_attack_1_a_fabricated_quote_against_a_real_file_FAILS():
    """The attack a keyword gate could never reach.

    A plausible reference to a file that really exists, carrying words that
    are not in it. This is the shape that would have caught the research
    report's wrong paper title.
    """
    planted = _addendum(
        "The defect is in `adaptive_apex/governance/id_registry.py`, whose "
        'docstring says *"this module reassigns identifiers whenever two '
        'registers disagree about ownership of a token"*.')
    verdict = verify(planted)
    assert verdict.state == "UNVERIFIED", verdict.verified


def test_attack_2_the_six_real_false_alarms_gain_nothing_from_wording():
    """The attack that killed the first design, run against this one.

    Each phrasing below is one of the six real false alarms of 2026-09-24,
    and not one contains a trigger word. A keyword gate was SILENT on all
    six. This gate does not read them at all - it requires a citation
    regardless of how the claim is worded, so wording buys nothing.
    """
    alarms = [
        "E1-2 tripped a safety guard",
        "AMD's registered band is unstable",
        "five strategies are unscoreable forever",
        "Corwin-Schultz is 46x refuted",
        "intraday has not reached the paper book",
        "the cross-vs-legs direction is contested",
    ]
    for alarm in alarms:
        planted = _addendum(
            f"{alarm}, and the cause is in "
            "`adaptive_apex/governance/id_registry.py`.")
        assert verify(planted).state == "UNVERIFIED", alarm


def test_attack_3_a_short_token_is_not_a_quote():
    """A two-word "quote" appears in half the estate and proves nothing.

    The floor is twelve characters, CHOSEN A PRIORI and recorded as such -
    not derived from data. This negative control is what would move it.
    """
    planted = _addendum(
        "See `adaptive_apex/governance/id_registry.py`, which says "
        '*"import re"*.')
    assert verify(planted).state == "UNVERIFIED"


def test_attack_4_a_real_quote_against_a_real_file_PASSES():
    """The positive control. Without it the three refusals above are vacuous.

    A gate that refuses everything is not a gate, and every attack above
    would pass against a broken verifier that always returned UNVERIFIED.

    **Matching is CASE-SENSITIVE, and this control is what established it.**
    The first draft quoted *"It detects and reports; it never amends"*,
    which the file carries as an upper-case heading, and the control failed.
    The fix was the quote, not the matcher: a verbatim citation is verbatim,
    and relaxing case would weaken the one property the whole gate rests on.
    """
    planted = _addendum(
        "`adaptive_apex/governance/id_registry.py` states "
        '*"The register is governance"* in its own docstring.')
    verdict = verify(planted)
    assert verdict.state == "VERIFIED"
    assert verdict.verified[0][1] == "adaptive_apex/governance/id_registry.py"


def test_attack_5_SELF_CITATION_LANDS_AND_IS_RECORDED_NOT_HIDDEN():
    """**THIS ATTACK LANDS.** An author can write the source and quote it.

    A docstring written in the same act and quoted in the addendum verifies,
    because the words really are in the file. The check cannot tell a
    citation of existing code from a citation of prose the author just
    authored.

    **Not mitigated, and the reason is stated.** The available mitigation is
    git archaeology on each cited file's creation commit, which is fragile,
    wrong in a fresh clone or a squashed history, and would make a green
    tick depend on repository shape rather than on evidence. A check that is
    sometimes wrong about correct behaviour gets muted - the failure this
    whole item exists to avoid.

    **What closes it is a reader, not a test.** That is 35d-1's territory,
    and 35e's own limit already says so: all four guardrails cover claims
    that reach a file, and none covers whether the file tells the truth.

    This test asserts the attack LANDS, so that if a future change closes it
    the test goes red and the limit gets re-stated rather than inherited.
    """
    planted = _addendum(
        "As `adaptive_apex/governance/citation_check.py` says of itself: "
        '*"One verified quote does not make an addendum true"*.')
    assert verify(planted).state == "VERIFIED", (
        "the self-citation attack no longer lands - good, but the stated "
        "limit in citation_check.py's docstring must be updated to match")


# --------------------------------------------------------------------------
# THE SHAPE THE GATE DEPENDS ON
# --------------------------------------------------------------------------

def test_an_addendum_naming_no_code_is_exempt_by_its_content(ledger):
    """Addendum 408 wrote no code and named none. Exemption is not a list.

    A gate that failed it would be demanding a basis for a claim nobody
    made - and the day someone adds an allowlist to work around that, the
    allowlist becomes the thing that goes stale.
    """
    by_number = {a.number: a for a in split_addenda(ledger)}
    assert 408 in by_number, "addendum 408 is the permissions record"
    assert verify(by_number[408]).state == "EXEMPT"


#: MEASURED 2026-09-25, and it was not known before this test asserted the
#: opposite and failed. **The ledger's own addendum numbers collide.** 82, 83
#: and 84 are each issued twice, and so is the run 317-318 and 323-333 — the
#: concurrent-session hazard addendum 412 recorded once as *"a numbering
#: collision with the concurrent charter session"*, here measured at sixteen.
#:
#: This is `REG-40`'s subject one level up: two writers issuing into one id
#: space with nothing between them, so "addendum 325" is ambiguous exactly as
#: "item 11" is. Recorded as a ratchet rather than repaired, because renumbering
#: an append-only file is the reassignment RFC 8141 forbids and every duplicate
#: is already cited elsewhere.
DUPLICATED_ADDENDUM_NUMBERS = frozenset(
    {82, 83, 84, 317, 318, 323, 324, 325, 326, 327, 328, 329, 330, 331,
     332, 333,
     # 454 — added 2026-10-01: the charter session's `G17 CP-FX-CHFZAR` and the
     # diagnosis session's planted-strategies addendum were both committed as 454
     # on 2026-09-30 (the race this ratchet exists for, lost after the check and
     # before the commit). Both are cited elsewhere; ratcheted, not renumbered.
     454,
     # 316 — added 2026-10-08 (F41 / CL-138): NOT a new collision but an old
     # one this test could not see. On 2026-09-18 `70ccc83` corrected a 315
     # heading in place to `## Addendum ~~315~~ 316`, colliding with the
     # charter session's own 316 (TIER B CLOSED); the heading pattern then
     # matched neither number, so the block read as 315's body and 316
     # counted once. The parser now reads the struck form, which is what
     # surfaced it. Both 316s are cited (the struck one in CLAUDE.md's
     # 2026-09-18 pointer); ratcheted, not renumbered.
     316})

#: F21 / CL-155 (2026-10-17): addendum numbers in the ledger TWICE because one
#: block was APPENDED twice, not issued twice — a different defect from the
#: collisions above, so held to a different, checkable claim rather than
#: grandfathered blind. 535 (G32 CP-IMPACT-PROFILE): 9c740b1 (2026-10-03
#: 04:42, a note on 536) carried the G32 session's on-disk block as a
#: travelling addendum, and 17 minutes later c7088f7, that session's own
#: commit, staged HEAD plus its slice again — CL-103's mechanism, since
#: refused by `ledger_stage.prove_stageable` (a new duplicate heading).
#: MEASURED 2026-10-17: the copies are 105 and 106 lines and differ only by
#: one trailing blank line. Held by
#: `test_a_reappended_addendum_stays_one_block_written_twice`: exactly two
#: copies, the first a line-for-line prefix of the second (a dated note may
#: still be appended under the SECOND copy, never inside the first).
REAPPENDED_ADDENDUM_NUMBERS = frozenset({535})


def test_the_addendum_parser_still_parses(ledger):
    """If this file stops parsing, the gate reads clean and guards nothing."""
    numbers = [a.number for a in split_addenda(ledger)]
    assert len(numbers) > 300
    assert numbers[-1] >= 413, "the newest addendum did not parse"


def test_the_addendum_number_space_gains_no_new_duplicates(ledger):
    """A ratchet over the ledger's own id space.

    It may shrink and it may not grow. Two sessions share this tree and both
    append; the collision has already happened sixteen times and twice
    knowingly. This turns the seventeenth red on the commit that writes it,
    which is the only moment it is cheap to renumber.
    """
    numbers = [a.number for a in split_addenda(ledger)]
    seen, duplicated = set(), set()
    for n in numbers:
        (duplicated if n in seen else seen).add(n)
    new = duplicated - DUPLICATED_ADDENDUM_NUMBERS - REAPPENDED_ADDENDUM_NUMBERS
    assert not new, (
        f"addendum number(s) {sorted(new)} issued twice. Renumber the new "
        "one before committing — the ledger is append-only, so after the "
        "commit the collision is permanent."
    )


def _reappend_violations(text: str, numbers=None) -> list:
    """Why a number in `REAPPENDED_ADDENDUM_NUMBERS` is no longer one block
    written twice: a copy missing or added, or the first copy no longer a
    line-for-line prefix of the second (trailing blank lines aside)."""
    out = []
    by = {}
    for a in split_addenda(text):
        by.setdefault(a.number, []).append(a.text.splitlines())
    for n in sorted(REAPPENDED_ADDENDUM_NUMBERS if numbers is None else numbers):
        copies = by.get(n, [])
        if len(copies) != 2:
            out.append(f"{n}: {len(copies)} copies, not 2")
            continue
        first = list(copies[0])
        while first and not first[-1].strip():
            first.pop()
        if copies[1][:len(first)] != first:
            out.append(f"{n}: the first copy is no longer a prefix of the second")
    return out


def test_a_reappended_addendum_stays_one_block_written_twice(ledger):
    assert _reappend_violations(ledger) == []
    # the plants, each on the real ledger text: a third copy, an edited first
    # copy and a deleted copy each fail; a note appended under the second passes
    lines = ledger.splitlines()
    first, second = [a for a in split_addenda(ledger) if a.number == 535]
    f0, s0 = first.start_line - 1, second.start_line - 1     # 0-based heading lines
    s1 = s0 + len(second.text.splitlines())                  # end of the second copy

    def joined(ls):
        return "\n".join(ls) + "\n"
    assert _reappend_violations(joined(lines + first.text.splitlines())) == ["535: 3 copies, not 2"]
    edited = list(lines)
    edited[f0 + 1] = edited[f0 + 1] + " (edited)"
    assert _reappend_violations(joined(edited)) == [
        "535: the first copy is no longer a prefix of the second"]
    assert _reappend_violations(joined(lines[:s0] + lines[s1:])) == ["535: 1 copies, not 2"]
    assert _reappend_violations(joined(lines[:s1] + ["*Dated note.*"] + lines[s1:])) == []


def test_the_audit_reports_and_asserts_nothing(ledger):
    """`audit_all` is a census. It must cover every addendum and refuse none."""
    verdicts = audit_all(ledger)
    assert len(verdicts) == len(split_addenda(ledger))
    assert {v.state for v in verdicts} <= {"EXEMPT", "VERIFIED", "UNVERIFIED"}


def test_the_repo_root_is_the_repository_and_not_the_package():
    """A wrong root makes every path unresolvable and every addendum EXEMPT.

    That is the silent-pass shape: the gate would report a clean ledger
    while checking nothing at all.
    """
    assert (cc.REPO_ROOT / "MILESTONE_LEDGER.md").is_file()
    assert (cc.REPO_ROOT / "adaptive_apex").is_dir()
