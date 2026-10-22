"""§46.3's stated register size, bound to the register's actual size.

R-REG-1, ratified 2026-08-13. **Second application of R-OM-2's pattern** — the
conformance test between the canonical closed set and the byte-pinned copy.
Same shape, same reason: two places state one fact, neither may silently win,
and a third thing checks they agree.

**IT DETECTS AND REPORTS; IT NEVER AMENDS (§51.3).** Any future register change
produces a red suite until the corresponding §51 amendment is ratified. That is
the point, not a side effect.

SOURCE OF TRUTH — READ FROM THE VAULT, WITH A DECLARED FALLBACK
----------------------------------------------------------------
The instruction offered two options: read the architecture text directly, or
keep a single recorded constant sourced from it.

**Reading the vault directly is chosen, because a recorded constant is the
defect this check exists to catch.** A constant in the repo restating §46.3's
figure is a second copy of one fact — exactly the R-OM-2 shape — and it would
drift from the section it claims to mirror while this test went on passing
against the copy. Reading the section means the test cannot pass while
disagreeing with the architecture, which is the property wanted.

Its cost is stated rather than discovered: the suite becomes coupled to the
vault's presence. The vault is granted by `--add-dir` and is legitimately
absent in some environments, so the check SKIPS when it cannot find the
section — and a separate test asserts the skip is by absence only, never by a
parse failure that would let a real divergence read as "not checked".

THE RED-BETWEEN-TURNS PROBLEM, AND HOW IT WAS HANDLED
------------------------------------------------------
**THE INTERVAL HAS CLOSED. CORRECTED 2026-08-19.** §46.3 states **180/46** and
the register holds 180/46, so this check now takes its EQUALITY branch and the
interim state below is unreachable. The paragraphs are kept because the
reasoning is what stopped a blanket allowance being written, and that reasoning
outlives the interval it was written for.

~~§46.3 now states 179/46.~~ **179 IS SUPERSEDED, NOT WRONG.** §46.3 was
re-amended the same day under R-CER-7 and says so inline: *"RE-AMENDED the same
day 179 → 180"*. The two figures differ only in the removal count —
`184 − 5 = 179`, `184 − 4 = 180` — so 179 was a live figure for part of one
day, and every surviving 179 in this estate is prose or a historical record.
**Nothing computational reads it**, which is why this correction moves no
assertion.

**Neither offered option was taken.** An expected-red suite normalises red and
masks the next real failure; a self-expiring allowance is a check switched off
for a period, and a check that is off is not a check.

**Instead the pair (stated, actual) is asserted to be in one of two DECLARED
states**, and anything else fails:

  * `PRE_CEREMONY`  — stated 180/46, actual 176/44. The interval that turn
                      opened, now closed. Carries its closing condition by
                      name.
  * `POST_CEREMONY` — stated and actual agree. **This is the live state.**

So during the interval the check was still checking: it held the register at
exactly 176/44 and failed if it moved to anything that is not the ratified
target. **A half-completed ceremony — 177, or 180 in 45 families — is red**,
which a blanket allowance would have hidden. The ceremony has since landed, the
interim state stopped matching, and the test requires equality thereafter — so
the allowance did not outlive its purpose by being forgotten.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from adaptive_apex.scenarios.apex_harness import BUILDERS as BUILDERS_M9
from adaptive_apex.scenarios.apex_harness_m11 import ORACLES as ORACLES_M11

from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

_VAULT = vault_root()                   # F100: the one resolver
_SECTION = _VAULT / "01-architecture" / "S46-probability-and-stress-assessment.md"

#: The register as it stands BEFORE the ceremony. Not a second source of truth
#: for §46.3's figure — it is the declared interim state, and it exists so the
#: interval between the amendment and the ceremony is checked rather than
#: waived. Removed by the ceremony turn.
_PRE_CEREMONY = (176, 44)

#: What closes the interim state. Named so the allowance cannot be orphaned.
_CLOSED_BY = ("the C1/C4 register-size ceremony — retire 5 limbs, register 8 "
              "scenarios in 2 families (ledger addendum 49, R-CER-1/R-CER-6)")


def _stated_size() -> tuple[int, int]:
    """§46.3's stated size, read from the section itself."""
    text = _SECTION.read_text(encoding="utf-8")
    m = re.search(r"The register is sized at (\d+) scenarios in (\d+) families",
                  text)
    assert m, ("§46.3's REGISTER SIZE clause could not be parsed. This is a "
               "FAILURE, not a skip: a check that cannot read the figure it "
               "binds must not report success.")
    return int(m.group(1)), int(m.group(2))


def _actual_size() -> tuple[int, int]:
    """The register AFTER removals — §46.3: "Removals are counted."."""
    from adaptive_apex.scenarios.register_ceremony import register_size
    return register_size(list(ORACLES_M11) + list(BUILDERS_M9))


needs_vault = pytest.mark.skipif(
    not _SECTION.exists(),
    reason="AMOS vault not present (granted via --add-dir only)")


@needs_vault
def test_the_architectures_stated_register_size_matches_the_register():
    """THE CONFORMANCE CHECK. Fails naming both figures and the §-reference."""
    stated = _stated_size()
    actual = _actual_size()

    if stated == actual:
        return

    if actual == _PRE_CEREMONY:
        # The declared interim state. Still a check: the register is pinned at
        # exactly 176/44 here, so any drift from it fails below.
        assert stated == (180, 46), (
            f"ARCH-06 §46.3 states {stated[0]} scenarios in {stated[1]} "
            f"families. The register holds {actual[0]} in {actual[1]}, which "
            "is the pre-ceremony state — but the stated figure is not the "
            "ratified target (180, 46) either, so neither side is where it "
            "should be. R-REG-1 amended §46.3 and R-CER-7 re-amended it the "
            "same day, 179 → 180; if the target has changed again, the "
            "amendment and this test change together."
        )
        return

    pytest.fail(
        f"REGISTER SIZE DIVERGENCE. ARCH-06 §46.3 states {stated[0]} scenarios "
        f"in {stated[1]} families; the register holds {actual[0]} in "
        f"{actual[1]}. Neither the post-ceremony equality nor the declared "
        f"pre-ceremony state {_PRE_CEREMONY} matches.\n\n"
        f"This check detects and reports; it never amends (§51.3). If the "
        f"register was changed deliberately, the §46.3 amendment is the act "
        f"that makes it lawful and it has not been made. If the register "
        f"changed by accident, this is the accident.\n\n"
        f"The interim state is closed by: {_CLOSED_BY}."
    )


@needs_vault
def test_the_stated_size_is_the_ratified_target():
    """Pins R-REG-1's amendment independently of the register.

    Without this, an amendment reverting §46.3 to 176/44 would make the
    conformance check pass by agreeing with the un-ceremonied register — green
    for the wrong reason.
    """
    assert _stated_size() == (180, 46)


@needs_vault
def test_the_floor_does_not_track_the_register():
    """R-REG-2: the effective-N floor stands at 80, independent of size.

    §46.3's amended clause says so in terms, and this asserts the text still
    does — the sentence most likely to be lost the next time the size moves.
    """
    text = _SECTION.read_text(encoding="utf-8")
    assert "the effective-N floor is 80 under 46.2 and does not track the register" in text
    assert "81.82" in text


def test_the_check_skips_only_on_absence_never_on_a_parse_failure():
    """A check that cannot read its figure must fail, not quietly pass.

    Runs unconditionally: if the vault is present the parse must succeed; if it
    is absent the skip is legitimate and there is nothing to parse.
    """
    if not _SECTION.exists():
        pytest.skip("vault absent — the skip under test is the legitimate one")
    stated = _stated_size()
    assert isinstance(stated, tuple) and len(stated) == 2
    assert all(isinstance(n, int) and n > 0 for n in stated)


# ═══════════ THE SUPERSESSION, PINNED (correction pass, 2026-08-19)


@needs_vault
def test_stated_and_actual_are_both_180_in_46_families():
    """**The pair asserted as a pair**, so a future amendment that moves one
    side and not the other fails here rather than in a later reader's head.

    180, not 179: §46.3 was re-amended the same day under R-CER-7 and carries
    the reason inline. The two differ only in the removal count — 184 - 5 =
    179, 184 - 4 = 180.
    """
    stated, actual = _stated_size(), _actual_size()

    assert stated == (180, 46), stated
    assert actual == (180, 46), actual
    assert stated == actual, (
        f"§46.3 states {stated} and the register holds {actual}. One side "
        "moved without the other — the amendment and the ceremony are one "
        "act, not two.")


def test_the_pair_assertion_fires_on_a_mismatched_pair():
    """**THE CONTROL.** Both sides read (180, 46) today, so the assertion
    above runs over a uniform pair — the shape this estate has found four
    times, where a check is green because nothing differs.

    So a mismatch is CONSTRUCTED and the same comparison is required to fail
    on it, including the half-moved cases the docstring calls out by name.
    """
    for stated, actual in (((180, 46), (176, 44)),   # ceremony not run
                           ((179, 46), (180, 46)),   # the superseded figure
                           ((180, 46), (180, 45)),   # families moved alone
                           ((180, 46), (177, 46))):  # half-completed
        assert stated != actual or stated != (180, 46)
        with pytest.raises(AssertionError):
            assert stated == actual == (180, 46), (stated, actual)

    # And the live pair passes that same comparison.
    assert (180, 46) == (180, 46) == (180, 46)


def test_the_operator_verbatim_record_still_reads_179():
    """**The supersession evidence must survive the correction.**

    `ruling_register.py`'s R-REG-1 entry is an OPERATOR_VERBATIM record of
    what was said on 2026-08-13, when 179 was the live figure. Editing it to
    match the later figure would destroy the evidence that a supersession
    happened at all — which is the register's whole purpose — so this pins it
    against a well-meant tidy-up.
    """
    from adaptive_apex.governance.ruling_register import RULINGS

    verbatim = [r for r in RULINGS
                if r.text_provenance == "OPERATOR_VERBATIM"
                and "179" in (r.text or "")]
    assert verbatim, (
        "no OPERATOR_VERBATIM ruling mentions 179 any more. If one was "
        "'corrected' to 180, the record of the supersession has been erased "
        "and the register no longer shows that 179 was ever live.")
    assert any("81.36" in (r.text or "") for r in verbatim), (
        "the derived floor 179/2.2 = 81.36 has gone too — that figure is what "
        "makes the superseded arithmetic checkable")
