"""F308 / CL-1322: a regression oracle on the engines' OUTPUTS.

THE GAP (research/R-F308-engine-oracles.md, Gap). No pinned backtest or paper
output failed a test when it changed: `tests/fixtures` held input CSVs only,
and the decision replay REPORTS changed signals but never fails (it recorded
`changed: []` on all 42 failed promotions in data/governance/promotion_acts.jsonl,
measured 2026-12-24, with no count of what it measured). A change that moved
every verdict was indistinguishable from an intended one.

WHAT THIS DOES. `tests/fixtures/f308_engine_golden.json` pins, on the committed
fixture series, every CLOSE_ONLY family's backtest returns (exact digest of
every float's hex form, so one ulp moves it) and three paper families' final
equity, trade count and path digest. Any change fails here, naming each moved
output, its pinned value and its new one.

REGENERATING IS A DELIBERATE ACT (Jest's own guidance, graded C in the note:
"fight against the habit of regenerating snapshots when test suites fail
instead of examining the root causes"; the snapshot-testing study of 2026,
arXiv:2610.29549, found accidental updates the commonest complaint): the test
never rewrites its file. `py -3.14 tests/test_f308_engine_golden.py --regen`
does, and the addendum of the change that needed it says which outputs moved
and why. The file moving is visible in the diff a reviewer reads.

WHAT IT DOES NOT DO. It detects CHANGE, not correctness (Software Engineering
at Google, ch. 14, graded B: "it is not clear whether diffs are a good or bad
thing"). Correctness relations are the metamorphic tests beside it. It does not
decide a verdict or block a release: the row says a threshold there is a
governance figure, and none is proposed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                      # the regen entry point, run as a script
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests import engine_oracles as EO


def _pinned() -> dict:
    return json.loads(EO.GOLDEN.read_text(encoding="utf-8"))


def test_the_fixture_is_the_committed_input_and_reads_back_whole():
    fx = EO.series()
    assert len(fx["A"]) == len(fx["B"]) == 700
    assert fx["A"][0][0] == "2022-01-03" and fx["A"] != fx["B"]


def test_the_engines_outputs_match_their_pinned_values():
    moved = EO.golden_diff(_pinned(), EO.golden_reading())
    assert not moved, (
        "the engines' outputs moved against tests/fixtures/f308_engine_golden.json:\n  "
        + "\n  ".join(moved)
        + f"\nIf the change was INTENDED, regenerate with `{EO.REGEN}` and say in the "
          "addendum which outputs moved and why. If it was not, it is a defect.")


def test_every_pinned_backtest_output_trades():
    """A pin on a flat signal would hold through any change to the rule."""
    flat = [f for f, v in _pinned()["backtest"].items() if v["trades"] == 0]
    assert not flat, f"pinned families that never trade on the fixture: {flat}"


def test_the_pin_covers_every_close_only_family_and_every_paper_family():
    p = _pinned()
    assert sorted(p["backtest"]) == sorted(EO.CLOSE_ONLY)
    assert sorted(p["paper"]) == sorted(EO.PAPER_FAMILIES)


# ------------------------------------------------------------------ plants
def test_plant_red_a_one_ulp_change_to_one_rule_is_caught_and_named(monkeypatch):
    """THE PLANT: macd's rule shifted by nothing a reader would see — its
    returns nudged by one ulp on one bar — must fail the oracle, by name."""
    import math
    m = EO.rs()
    real = m.single_returns

    def nudged(per, family, params, cost, fills=None):
        out = real(per, family, params, cost, fills)
        if family == "macd" and out:
            i = next(k for k, x in enumerate(out) if x != 0.0)
            out[i] = math.nextafter(out[i], math.inf)
        return out

    monkeypatch.setattr(m, "single_returns", nudged)
    moved = EO.golden_diff(_pinned(), EO.golden_reading())
    assert moved and all(line.startswith("backtest/macd.digest") for line in moved), moved


def test_plant_red_a_changed_paper_fill_is_caught(monkeypatch):
    """A paper engine that charges a side cost 1% higher moves the paper pins."""
    import adaptive_apex.testing.t1_paper as T1
    real = T1.step_paper
    monkeypatch.setattr(T1, "step_paper",
                        lambda *a, **k: real(*a, **dict(k, cost_side=k["cost_side"] * 1.01)))
    moved = EO.golden_diff(_pinned(), EO.golden_reading())
    assert any(line.startswith("paper/") for line in moved), moved


def test_twin_green_the_unchanged_engines_read_the_pins_exactly():
    assert EO.golden_diff(_pinned(), EO.golden_reading()) == []


def test_the_diff_names_a_family_dropped_or_added():
    pinned = {"backtest": {"x": {"n": 1}}, "paper": {}}
    assert EO.golden_diff(pinned, {"backtest": {}, "paper": {}}) == ["backtest/x: pinned but no longer produced"]
    assert EO.golden_diff({"backtest": {}, "paper": {}}, pinned) == ["backtest/x: produced but not pinned"]


def _regen() -> int:
    if not EO.FIXTURE.exists():
        EO.write_fixture()
    reading = EO.golden_reading()
    old = _pinned() if EO.GOLDEN.exists() else {"backtest": {}, "paper": {}}
    EO.GOLDEN.write_text(json.dumps(reading, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    moved = EO.golden_diff(old, reading)
    print(f"wrote {EO.GOLDEN.relative_to(EO.REPO)}; {len(moved)} output(s) moved")
    for line in moved:
        print("  " + line)
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--regen"]:
        sys.exit(f"usage: {EO.REGEN}")
    sys.exit(_regen())
