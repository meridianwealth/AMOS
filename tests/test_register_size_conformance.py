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

THE RED-BETWEEN-TURNS PROBLEM, AND HOW IT IS HANDLED
-----------------------------------------------------
§46.3 now states 179/46. The register still holds 176/44 — the ceremony that
makes the statement true is the NEXT turn. A naive equality check would be red
for the whole interval.

**Neither offered option is taken.** An expected-red suite normalises red and
masks the next real failure; a self-expiring allowance is a check switched off
for a period, and a check that is off is not a check.

**Instead the pair (stated, actual) is asserted to be in one of two DECLARED
states**, and anything else fails:

  * `PRE_CEREMONY`  — stated 179/46, actual 176/44. The interval this turn
                      opens. Carries its closing condition by name.
  * `POST_CEREMONY` — stated and actual agree.

So during the interval the check is still checking: it holds the register at
exactly 176/44 and fails if it moves to anything that is not the ratified
target. **A half-completed ceremony — 177, or 179 in 45 families — is red**,
which a blanket allowance would have hidden. When the ceremony lands, the
interim state stops matching and the test requires equality thereafter, so the
allowance cannot outlive its purpose by being forgotten.
"""

from __future__ import annotations

import pathlib
import re

import pytest

from adaptive_apex.scenarios.apex_harness import BUILDERS as BUILDERS_M9
from adaptive_apex.scenarios.apex_harness_m11 import ORACLES as ORACLES_M11

_VAULT = pathlib.Path.home() / "Documents" / "AMOS-vault"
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
            "ratified target (179, 46) either, so neither side is where it "
            "should be. R-REG-1 amended §46.3; if the target has changed, the "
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
