"""F76 / CL-246 — the breadth screen leg reads as RULED: BH at q 0.15, read weekly.

Ruled by Hussain, "yes" (MILESTONE_LEDGER.md, dated note under addendum 1232, 2026-11-16), from
A6's measurement (research/R-CL246-CL247-breadth-ruling-words.md; scripts/mc_cl246_loss.py picks
BH q 0.15 weekly in both arms). Plants are RED on 0d9e3b85 (the literal any-look 5% reading, no
weekly mark); twins hold what must not move.
"""
import numpy as np

from adaptive_apex.research import breadth_admission as ba
from adaptive_apex.research import look_ledger as LL


def _looks(ps, date="2026-11-02"):
    return [LL.Look(trial_id=f"SCREEN-ABC 1D-TREND-MA_CROSS-{date}-{i:02d}", p_value=p)
            for i, p in enumerate(ps)]


# ---- plants -----------------------------------------------------------------------------
def test_plant_a_lucky_look_among_many_no_longer_admits():
    """The ruled literal reading admitted a null family on one lucky look (A6: 1.000 of
    null families a quarter at estate scale). Under BH 0.15 a lone 0.04 among 60 does not."""
    leg = ba.screen_leg(_looks([0.04] + [0.5] * 59), family="MA_CROSS")
    assert leg.state == "NOT_PASSED"
    assert leg.literal_state == "PASSED", "the old reading is still reported beside it"


def test_plant_the_bar_is_bh_at_015_not_the_literal_5pct():
    """A lone look at p 0.10: BH at q 0.15 over m = 1 discovers it; the literal 5% did not."""
    assert ba.SCREEN_FDR_Q == 0.15
    leg = ba.screen_leg(_looks([0.10]), family="MA_CROSS")
    assert leg.state == "PASSED" and leg.survivors == (_looks([0.10])[0].trial_id,)
    assert leg.literal_state == "NOT_PASSED"


def test_plant_a_look_from_the_current_week_waits_for_the_next_mark():
    """Read weekly: on Wednesday 2026-11-18 the mark is Monday 2026-11-16, so a look dated
    that week is not read until the next mark, whatever day `admit` is run."""
    old = _looks([0.5] * 9, date="2026-11-10")
    new = _looks([1e-6], date="2026-11-17")
    leg = ba.screen_leg(old + new, family="MA_CROSS", as_of="2026-11-18")
    assert leg.state == "NOT_PASSED" and leg.looks == 9 and leg.deferred == 1
    later = ba.screen_leg(old + new, family="MA_CROSS", as_of="2026-11-23")
    assert later.state == "PASSED" and later.looks == 10


def test_plant_a_look_with_no_placeable_date_counts_and_never_passes():
    """A look whose id carries no date cannot be placed before or after the mark: it counts in
    m at p = 1, as an unscored look does, and can never be the discovery."""
    undated = [LL.Look(trial_id="SCREEN-OLD-0001", p_value=1e-9)]
    leg = ba.screen_leg(undated + _looks([0.5] * 3), family="MA_CROSS", as_of="2026-11-18")
    assert leg.state == "NOT_PASSED" and leg.looks == 4 and leg.measured == 3


def test_plant_the_verdict_keeps_the_measured_count():
    """as_dict wrote the key "measured" twice and the text overwrote the count."""
    leg = ba.screen_leg(_looks([0.5, None, 0.01]), family="MA_CROSS")
    v = ba.assess("MA_CROSS", [], leg).as_dict()["screen"]
    assert v["measured"] == 2 and v["measurement"] == ba.SCREEN_LEG_MEASURED


# ---- twins ------------------------------------------------------------------------------
def test_twin_a_strong_family_passes_and_unmeasured_stays_unmeasured():
    assert ba.screen_leg(_looks([1e-4] + [0.5] * 19), family="x").state == "PASSED"
    assert ba.screen_leg(_looks([None] * 3), family="x").state == "UNMEASURED"
    assert ba.screen_leg([], family="x").state == "UNMEASURED"
    assert ba.screen_leg(_looks([0.5] * 10), family="x").state == "NOT_PASSED"


def test_twin_every_day_of_one_week_reads_the_same():
    looks = _looks([0.5] * 5, date="2026-11-09") + _looks([0.001], date="2026-11-16")
    days = [f"2026-11-{d}" for d in range(16, 23)]
    assert len({ba.screen_leg(looks, family="x", as_of=d).state for d in days}) == 1
    assert ba.week_mark("2026-11-16") == ba.week_mark("2026-11-22") == "2026-11-16"


def test_twin_no_as_of_reads_every_look():
    looks = _looks([0.5] * 5) + _looks([0.001], date="2099-01-05")
    assert ba.screen_leg(looks, family="x").looks == 6


def test_twin_the_shipped_reading_is_the_measured_one():
    """Simulated on the shipped path: the leg agrees with the gate's vectorised BH
    (scripts/mc_cl246_screen_leg.py fdr_pass, dependent=False) at q 0.15 on random vectors."""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location(
        "mc246", pathlib.Path(__file__).resolve().parents[1] / "scripts" / "mc_cl246_screen_leg.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    rng = np.random.default_rng(246)
    for i in range(80):
        m = int(rng.integers(1, 150))
        p = np.clip(rng.uniform(size=m) ** float(rng.choice([1, 3, 8])), 1e-12, 1)
        mine = bool(g.fdr_pass(np.sort(p)[None, :], ba.SCREEN_FDR_Q, False)[0])
        leg = ba.screen_leg(_looks([float(v) for v in p]), family="x")
        assert mine == (leg.state == "PASSED"), i
