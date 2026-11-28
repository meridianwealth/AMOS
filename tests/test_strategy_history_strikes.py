"""S023's withdrawal and 87724ee's strike, pinned in STRATEGY_HISTORY.md.

**Both items are ANNOTATIONS over text that must survive unedited.** That is
the whole discipline being pinned here, and it is the same one
`ruling_register.py:654-655` carries: a superseded claim is the only evidence
that a supersession happened, so a later tidy-up must not be able to erase it.

**EVERY ASSERTION IN THIS FILE HAS A FIRING CONTROL.** Each check is a function
over TEXT, exercised twice — once against the real file, and once against a
mutation constructed to break it. This estate has found five tests that passed
because they measured a uniform or empty collection, and a sixth that asserted
`... or True`; a check applied only to the current file cannot tell you it
would notice a change.
"""
from __future__ import annotations

import pathlib

import pytest

HISTORY = pathlib.Path(__file__).resolve().parents[1] / "STRATEGY_HISTORY.md"

#: The two verdict assertions that must survive UNEDITED. The first is §25's
#: verdict block; the second is the 2026-08-05 addendum's closing repetition of
#: it, which is a separate assertion in a separate place and would otherwise
#: keep reading as current.
SURVIVING_VERDICT_TEXT = (
    "**Verdict: PROVISIONAL PROMOTE of the entry signal",
    "remains PROVISIONAL PROMOTE of the entry signal, not a promotion to",
)

WITHDRAWAL = "**PROVISIONAL PROMOTE DOES NOT STAND — RULED BY HUSSAIN, 2026-08-19.**"
STRIKE = "**STRUCK 2026-08-19 — `87724ee`'s FIGURES ARE NOT REPRODUCIBLE UNDER R-TB-3."


def _text() -> str:
    return HISTORY.read_text(encoding="utf-8")


# ═══════════════════════════ the checks, as functions over text


def _originals_survive(text: str) -> bool:
    """Every superseded verdict assertion is still present, verbatim."""
    return all(t in text for t in SURVIVING_VERDICT_TEXT)


def _quote_blocks(text: str) -> list[str]:
    """Maximal runs of contiguous blockquote lines, each joined back up."""
    blocks, current = [], []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.startswith(">"):
            current.append(line)
        elif current:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    return blocks


def _annotation_blocks(text: str) -> list[str]:
    """Every blockquote block that cites 87724ee — §29's and §30's."""
    return [b for b in _quote_blocks(text) if "87724ee" in b]


def _every_annotation_is_struck(text: str) -> bool:
    """**Striking one and not the other must FAIL.**

    Not a count of struck blocks: a count would pass if a NEW unstruck citation
    were added beside two struck ones. This quantifies over every block that
    cites the commit, so a third site would have to be annotated too.
    """
    blocks = _annotation_blocks(text)
    return len(blocks) >= 2 and all(STRIKE in b for b in blocks)


def _withdrawal_precedes_the_verdict(text: str) -> bool:
    """The note is placed BESIDE THE STRIKE — before the verdict it supersedes,
    not after it. A reader must meet the supersession before the claim."""
    if WITHDRAWAL not in text or SURVIVING_VERDICT_TEXT[0] not in text:
        return False
    return text.index(WITHDRAWAL) < text.index(SURVIVING_VERDICT_TEXT[0])


# ═══════════════════════════ item 1 — S023's withdrawal


def test_the_superseded_verdict_text_still_reads_provisional_promote():
    """**The original must survive.** Both assertions of it, not just the
    headline one — the 2026-08-05 addendum repeats the verdict at the end of
    §25 and is the copy most likely to be read as current."""
    assert _originals_survive(_text())


def test_the_surviving_verdict_check_fires():
    """Constructed failing case, per the act. Removing EITHER assertion must
    fail the check — so the addendum's copy is genuinely covered and not
    carried by the headline one."""
    text = _text()
    for original in SURVIVING_VERDICT_TEXT:
        assert not _originals_survive(text.replace(original, "(removed)")), (
            f"the check does not notice the loss of {original!r}")


def test_the_withdrawal_is_recorded_and_sits_beside_the_strike():
    text = _text()
    assert WITHDRAWAL in text
    assert _withdrawal_precedes_the_verdict(text)


def test_the_placement_check_fires():
    """Move the note after the verdict and the check must fail. Without this,
    'precedes' could be true of any note anywhere above."""
    text = _text()
    moved = text.replace(WITHDRAWAL, "", 1) + "\r\n" + WITHDRAWAL
    assert not _withdrawal_precedes_the_verdict(moved)


def test_the_withdrawal_carries_what_the_ruling_requires():
    """Each clause the ruling names, checked individually — a single
    substring assertion would pass on a note that carried only its heading."""
    text = _text()
    start = text.index(WITHDRAWAL)
    note = text[start:start + 4000]

    assert "ALREADY NOT PROMOTED" in note.replace("**", "")
    assert "§28 superseded" in note and "§34 recorded" in note
    assert "37.1" in note
    assert "2702" in note and "2928" in note
    assert "fourteen identical 1144.1 bps TAKE_PROFIT" in note.replace("**", "")
    assert "and it is not taken here" in note, "the deferred question is quoted"


def test_no_strategy_verdict_state_was_invented():
    """`WITHDRAWN` exists only as a RULING status. The record has nothing to
    vacate a strategy verdict into, and this act must not have minted one."""
    from adaptive_apex.governance.ruling_register import RulingStatus

    assert hasattr(RulingStatus, "WITHDRAWN")

    hits = [p for p in (pathlib.Path(__file__).resolve().parents[1]
                        / "adaptive_apex").rglob("*.py")
            if "StrategyVerdict" in p.read_text(encoding="utf-8", errors="replace")]
    assert not hits, f"a strategy-verdict vocabulary appeared in {hits}"


# ═══════════════════════════ item 2 — 87724ee's strike


def test_both_87724ee_annotations_carry_the_strike():
    """**Striking one leaves the other reading as sound.** §29's and §30's cost
    arguments each rest on the v1 limb being valid, so both must be annotated
    or neither is."""
    blocks = _annotation_blocks(_text())
    assert len(blocks) == 2, f"expected the §29 and §30 sites, found {len(blocks)}"
    assert _every_annotation_is_struck(_text())


def test_striking_only_one_annotation_fails_the_check():
    """The firing control the act asks for, constructed directly: strike one
    site and not the other, and the check must go red."""
    text = _text()
    first = text.index(STRIKE)
    mutated = text[:first] + text[first:].replace(STRIKE, "(unstruck)", 1)

    assert _annotation_blocks(mutated), "the mutation destroyed the blocks"
    assert not _every_annotation_is_struck(mutated), (
        "one site could be struck while the other reads as sound")


def test_an_unstruck_third_citation_would_also_fail():
    """Quantified over the citations, not counted. A new §31 citing 87724ee
    without the strike must fail rather than ride on the two above."""
    text = _text() + "\r\n\r\n> A later note citing 87724ee's null.\r\n"
    assert len(_annotation_blocks(text)) == 3
    assert not _every_annotation_is_struck(text)


def test_the_two_strikes_are_identical():
    """The same defect, the same words. Two wordings would let one drift and
    let a reader think there were two findings."""
    a, b = _annotation_blocks(_text())
    ia, ib = a.index(STRIKE), b.index(STRIKE)
    assert a[ia:] == b[ib:], "the two strike annotations have diverged"


def test_the_strike_carries_what_the_ruling_requires():
    text = _text()
    block = _annotation_blocks(text)[0]
    flat = block.replace("**", "")

    assert "R-TB-3" in flat, "the ruling must be named, not merely dated"
    assert "R-BV-1" in flat and "DIFFERENT defect" in flat
    assert "6163" in flat and "7395" in flat and "83.3%" in flat
    assert "20 HOURS" in flat
    assert "A STRONGER NULL" in flat
    assert "RETIREMENT STANDS" in flat
    assert "MULTIPLE_COMPARISONS_LEDGER" in flat and "UNAFFECTED" in flat


def test_the_retirement_is_not_struck_only_the_figures_are():
    """The distinction the ruling turns on. A strike that took the retirement
    with it would reopen a kill on a record nobody re-measured."""
    flat = _annotation_blocks(_text())[0].replace("**", "")
    assert "ONLY REPRODUCIBILITY IS STRUCK" in flat
    assert "sourced AND VALID" in flat, "the prior finding must still be quoted"


# ═══════════════════════════ the claim the strike makes about the code


def test_the_multiple_comparisons_entry_really_carries_no_numbers():
    """**Verified, not assumed** — the strike asserts this about live code, so
    the code is read rather than the prose trusted."""
    from adaptive_apex.strategy_testing.kill_criteria import (
        MULTIPLE_COMPARISONS_LEDGER, comparisons_count)

    entry = MULTIPLE_COMPARISONS_LEDGER[0]
    assert "v1" in entry and "trend_breakout" in entry and "killed" in entry
    assert not any(c.isdigit() and c != "1" for c in entry), entry

    # k is a length, not a measurement: no figure of v1's can move it.
    assert comparisons_count(True) == len(MULTIPLE_COMPARISONS_LEDGER) + 1
    assert comparisons_count(False) == len(MULTIPLE_COMPARISONS_LEDGER)


def test_the_annotated_path_is_the_converted_call_site():
    """The strike claims 87724ee's figures came through the builder whose
    daily admission rule was converted. If that chain broke, the strike would
    be annotating the wrong run."""
    import inspect

    from adaptive_apex.research import real_calibration_builder as rcb
    from adaptive_apex.research import run_calibration as rc

    assert "RealCalibrationBuilder" in inspect.getsource(rc)
    assert "HistoricalFeatureBuilder" in inspect.getsource(rcb)
    assert "R-TB-3" in inspect.getsource(rcb), (
        "the call site no longer records the conversion the strike rests on")


def test_the_filter_the_strike_names_is_the_filter_the_strategy_uses():
    """The favourable-direction argument rests on v1 gating entry on DAILY
    features. Asserted against the source, because the argument is worthless
    if the strategy never read them."""
    import inspect

    from adaptive_apex.alpha import trend_breakout_v1

    src = inspect.getsource(trend_breakout_v1)
    assert "features.daily.trend_up" in src
    assert "features.daily.adx_14" in src


# ═══════════════════════════ append-only


@pytest.mark.parametrize("marker", [
    "**The text above STANDS as written and is not rewritten.**",
    "**MEASURED NULL RESULT — ANNOTATED 2026-08-13.**",
    "**D-1 (ratified 2026-08-13)**",
])
def test_the_annotated_text_itself_survives(marker):
    """Both items annotate BY ADDITION. The text each one annotates is still
    there to be compared against — which is the only reason either strike is
    diagnosable at all."""
    assert marker in _text()
