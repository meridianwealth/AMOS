"""F131 / CL-1179 (R-CL1179-1 O1', PROVISIONAL): a bar size the hunt does not step is refused by name, with its evidence.

Before: `scripts/loop_background.py` read `hunt_ivs.get(c, ["1d"])`. No exclusion existed, and the longer sizes
were absent from a list with nothing saying why. A size `get_bars` does not serve was not refused at the
reader. After: `research/hunt_intervals.class_intervals` is the one reader. The config's `excluded_intervals`
(1w, 1mo) carry a basis and research/ evidence, and an exclusion without them is itself refused.

PLANTS fail on HEAD a8082da2 (no module, no exclusion block, the loop reads the bare list). TWINS keep today's
five sizes stepped exactly as before.
"""
from __future__ import annotations

import pathlib

import yaml

REPO = pathlib.Path(__file__).resolve().parents[1]
CFG = REPO / "config" / "hunt_config.yaml"
FIVE = ["1d", "8h", "4h", "1h", "15m"]


def _hunt(**extra):
    h = {"intervals": {"crypto": list(FIVE)},
         "excluded_intervals": {"1w": {"basis": "measured, adds no counted power",
                                       "evidence": "research/R-CL1179-weekly-monthly-arms.md"}}}
    h.update(extra)
    return h


def test_plant_an_excluded_size_listed_for_a_class_is_refused_with_its_evidence():
    from adaptive_apex.research.hunt_intervals import class_intervals
    h = _hunt(intervals={"crypto": FIVE + ["1w"]})
    kept, refused = class_intervals(h, "crypto")
    assert "1w" not in kept and kept == FIVE
    assert any("crypto@1w refused: excluded" in r and "R-CL1179" in r for r in refused)


def test_plant_a_size_get_bars_does_not_serve_is_refused_at_the_reader():
    from adaptive_apex.research.hunt_intervals import class_intervals
    kept, refused = class_intervals(_hunt(intervals={"forex": ["1d", "3d"]}), "forex")
    assert kept == ["1d"] and any("forex@3d refused: get_bars serves" in r for r in refused)


def test_plant_an_exclusion_without_evidence_is_itself_refused():
    from adaptive_apex.research.hunt_intervals import exclusions
    good, bad = exclusions({"excluded_intervals": {"1mo": {"basis": "seems slow"}}})
    assert good == {} and any("1mo" in b and "CL-1179" in b for b in bad)


def test_twin_todays_five_sizes_are_stepped_unchanged():
    from adaptive_apex.research.hunt_intervals import class_intervals
    assert class_intervals(_hunt(), "crypto") == (FIVE, [])
    assert class_intervals({}, "unlisted_class") == (["1d"], [])


def test_the_live_config_excludes_1w_and_1mo_with_evidence_and_hunts_every_class_as_before():
    from adaptive_apex.research.hunt_intervals import class_intervals, exclusions
    h = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    good, bad = exclusions(h)
    assert set(good) == {"1w", "1mo"} and bad == []
    for iv, e in good.items():
        assert (REPO / e["evidence"]).exists(), iv
    for klass, ivs in h["intervals"].items():
        assert class_intervals(h, klass) == (ivs, []), klass


def test_plant_the_loop_reads_its_bar_sizes_through_the_reader():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert 'for iv in hunt_ivs.get(c, ["1d"])' not in src
    assert "_class_ivs(hunt, c)" in src and 'log(f"hunt interval {_why}")' in src
