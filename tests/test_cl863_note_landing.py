"""F74 / CL-863 (session A6, 2026-11-19; a self-resolved PROVISIONAL under addendum 718): a commit that ADDS a
research note R-24 (c) does not admit is refused at landing, and the refusal carries the four-step marker and
its rule. Plants are RED on the base 911bec74 (nothing refused a new note); twins are GREEN on both."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
import r24_conformance as R  # noqa: E402

BARE = "# R-X\n\nA note with prose only.\n"
FULL = ("# R-X\n\n| A | Reiter 1978 | x |\n\nmeasured on our stores. scripts/mc_x.py ran.\n\n"
        "**Agreement:** the legs agree.\n")


def test_plant_a_new_nonconforming_note_is_refused_with_the_marker_and_the_rule():
    why = R.landing_reasons({"research/R-NEW.md": None}, {"research/R-NEW.md": BARE})
    assert len(why) == 1
    assert R.FOUR_STEP_LINE in why[0] and "step 4" in why[0] and "graded" in why[0]


def test_plant_a_declared_four_step_note_is_admitted_and_listed():
    text = "**Four-step: step 1 of 4**\n\n" + BARE
    assert R.landing_reasons({"research/R-NEW.md": None}, {"research/R-NEW.md": text}) == []
    assert R.four_step_step(text) == 1
    assert R.four_step_step("**Four-step: step 4 of 4**\n") is None      # step 4 must conform


def test_twin_a_conforming_new_note_and_an_existing_note_pass():
    assert R.landing_reasons({"research/R-NEW.md": None}, {"research/R-NEW.md": FULL}) == []
    assert R.landing_reasons({"research/R-OLD.md": BARE}, {"research/R-OLD.md": BARE + "x\n"}) == []
    assert R.landing_reasons({"tools/x.md": None}, {"tools/x.md": BARE}) == []
    assert R.landing_reasons({"research/sub/R-X.md": None}, {"research/sub/R-X.md": BARE}) == []


def test_the_route_calls_the_landing_check():
    src = (REPO / "tools" / "safe_commit.py").read_text(encoding="utf-8")
    # F236 / CL-888 (2026-11-20): the call now passes the landing tree's reader; the check it pins is the same
    assert "R24C.landing_reasons(heads, texts, read_landed)" in src
