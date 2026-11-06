"""A strategy is run with ITS OWN parameters, and as its own KIND of rule.

**THE DEFECT.** `signature()` grouped specifications on `(family, instruments)`
while its docstring claimed it also grouped on *"the params that will actually
be swept"*. It did not. Every member of a group therefore ran with the
FAMILY's candidate parameters, and nine tested strategies that state their own
entry value were run with something else — S171 asked for a 10-period line and
was tested at 252.

**THE PART THAT MATTERS MORE.** Seven of those nine were not parameter defects
at all. They were classified into families whose FORM does not match their
stated rule: a two-line crossover run as a one-line filter, a Donchian
breakout run as trailing-return momentum, a Stochastic RSI run as plain RSI.

Correcting the parameter alone would have made those seven WORSE. Setting
S171's N to 10 yields `close > SMA(10)` — a rule nobody wrote, now carrying a
parameter that matches the spec, so the record reads as correct on inspection.
The original defect at least looked wrong.

Found 2026-08-25 by Hussain asking whether each strategy had been checked for
rules of its own before being grouped. It had not, and the docstring had been
asserting that it had.
"""
import json
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
# CL-575: the library is retired; these specifications are kept for these tests.
SPEC_FILE = (REPO / "tests" / "fixtures"
             / "library_specs_subset_2026-11-06.json")


@pytest.fixture(scope="module")
def specs():
    doc = json.loads(SPEC_FILE.read_text(encoding="utf-8"))
    return {s["strategy_id"]: s for s in doc["specifications"]}


@pytest.fixture(scope="module")
def runner():
    import importlib
    import sys
    sys.path.insert(0, str(REPO))
    return importlib.import_module("scripts.run_specifications")


# ── the signature must group on what it claims to group on ───────────────────

def test_the_signature_includes_the_parameters(runner, specs):
    """**THE REGRESSION GUARD.** Two strategies in the same family on the same
    universe with DIFFERENT stated parameters are different tests, and were
    being merged into one."""
    a, b = specs["S171"], specs["S172"]      # 10/30 and 50/200
    assert a["family"] == b["family"] == "ma_crossover"
    assert runner.signature(a) != runner.signature(b), (
        "S171 (10/30) and S172 (50/200) still share a signature, so one is "
        "being run as the other")


def test_a_stated_candidate_beats_the_family_default(runner, specs):
    """E15's precedence decides. SPEC means the strategy said so."""
    _, cand = runner.candidate_for(specs["S171"])
    assert cand == {"fast": 10, "slow": 30, "mode": "sma"}, (
        f"S171 would be run with {cand}, not the 10/30 its spec states")


def test_a_convention_filled_spec_still_uses_the_family_grid(runner, specs):
    """**THE HALF THAT MUST NOT CHANGE.** 40 of the collapsed strategies had
    no stated parameters and were correctly filled by E15a's conventions. This
    is the ratified behaviour, not a fallback, and the fix must not disturb
    it."""
    conv = [s for s in specs.values()
            if s.get("E15_candidate_and_sweep", {}).get("precedence") != "SPEC"
            and s["family"] in runner.GRIDS
            # **STRUCTURAL PARAMETERS ARE NEVER TAKEN FROM THE GRID**, so a
            # spec carrying one is not a test of the convention default.
            # Added 2026-08-26: without this, the first match was S020, whose
            # `legs` are BTC/GLD — its OWN — against a family default of
            # GLD/SLV, the example the grid happens to carry. Asserting they
            # match would have demanded the runner substitute one strategy's
            # legs for another's, which is the defect the structural carve-out
            # exists to prevent.
            and not (set(s.get("E15_candidate_and_sweep", {})
                         .get("value", {}).get("candidate", {}))
                     & {"legs", "ticker", "leader", "series", "map", "kind"})]
    assert conv, "no convention-filled specs left to check"
    s = conv[0]
    grid, cand = runner.candidate_for(s)
    assert cand == runner.GRIDS[s["family"]][1]


def test_a_stated_candidate_is_reachable_in_the_swept_grid(runner, specs):
    """R-KILL-4 counts k as every configuration compared. A candidate outside
    its own grid would be a chosen configuration the trial count never saw."""
    for sid in ("S171", "S172", "S242", "S226"):
        grid, cand = runner.candidate_for(specs[sid])
        assert cand in grid, f"{sid}'s candidate is not in its own sweep"


# ── the reclassified seven ───────────────────────────────────────────────────

RECLASSIFIED = {
    "S211": "ma_cross", "S168": "breakout", "S167": "breakout",
    "S172": "ma_crossover", "S171": "ma_crossover", "S242": "ma_crossover",
    "S226": "stoch_rsi",
}


@pytest.mark.parametrize("sid,family", sorted(RECLASSIFIED.items()))
def test_each_reclassified_strategy_records_why_it_moved(specs, sid, family):
    """A spec that changed family with no note on it is a spec nobody can
    audit later. The note must quote the strategy's OWN words — a
    reclassification justified by anything else is another classifier guess."""
    s = specs[sid]
    assert s["family"] == family
    note = s.get("reclassified_2026_08_25")
    assert note, f"{sid} moved family with no record of why"
    assert note["to_family"] == family
    assert "spec" in note["why"].lower()
    assert "MAF05" in note["ruling"]


def test_the_two_correctly_classified_strategies_were_not_touched(specs):
    """**S155 AND S199 WERE CHECKED AND LEFT ALONE.** Retracting them to be
    tidy would destroy valid evidence. S155 says 'price vs 200dma' and ran at
    N=200; S199 says 'RSI(14) enter <30' and ran at n=14, 30/70."""
    assert specs["S155"]["family"] == "ma_cross"
    assert specs["S199"]["family"] == "rsi_reversion"
    for sid in ("S155", "S199"):
        assert "reclassified_2026_08_25" not in specs[sid]


# ── the two rules that had to be built ───────────────────────────────────────

def test_the_crossover_is_two_lines_not_price_against_one(runner):
    """**THE WHOLE POINT OF `ma_crossover`.** `ma_cross` is `close > SMA(N)`,
    a price-versus-average filter. A crossover compares two AVERAGES, and the
    two disagree on real data — if they agreed, the family would be
    unnecessary."""
    prices = runner.load_prices()
    s = runner.series_for(prices, ("SPY",))["SPY"]
    p_cross = {"fast": 50, "slow": 200, "mode": "sma"}
    p_filt = {"N": 200}
    disagree = sum(
        1 for i in range(runner.WARMUP, len(s))
        if runner.r_ma_crossover(s, i, p_cross, 0)
        != runner.r_ma_cross(s, i, p_filt, 0))
    assert disagree > 100, (
        f"the crossover and the filter agree on all but {disagree} bars, so "
        "the new family is not actually a different rule")


def test_the_triple_ema_requires_all_three_stacked(runner):
    """`third` is an ALIGNMENT, not a second cross: fast > mid > slow."""
    s = [(f"d{i}", float(v)) for i, v in enumerate(
        list(range(100, 160)) + list(range(160, 100, -1)))]
    p = {"fast": 3, "slow": 9, "third": 5, "mode": "sma"}
    rising = runner.r_ma_crossover(s, 55, p, 0)
    falling = runner.r_ma_crossover(s, 100, p, 0)
    assert rising == 1 and falling == 0


def test_stoch_rsi_spans_its_range_where_plain_rsi_does_not(runner):
    """**WHY THE SUBSTITUTION MATTERED.** StochRSI rescales RSI against its
    own recent range, so it reaches its extremes constantly; plain RSI rarely
    does. A 30/70 band and a 0.2/0.8 band are not the same threshold in
    different units, and running one as the other changes how often the rule
    fires by an order of magnitude."""
    prices = runner.load_prices()
    s = runner.series_for(prices, ("SPY",))["SPY"]
    stoch = [runner.r_stoch_rsi(s, i, {"n": 14, "lower": 0.2, "upper": 0.8}, 0)
             for i in range(runner.WARMUP, len(s))]
    plain = [runner.r_rsi(s, i, {"n": 14, "lower": 30, "upper": 70}, 0)
             for i in range(runner.WARMUP, len(s))]
    assert sum(stoch) > sum(plain) * 2, (
        f"StochRSI fired {sum(stoch)} times and RSI {sum(plain)}; if these "
        "are comparable the two indicators are not distinct here")


def test_the_new_families_are_registered_and_gridded(runner):
    for fam in ("ma_crossover", "stoch_rsi"):
        assert fam in runner.SINGLE, f"{fam} has no rule"
        assert fam in runner.GRIDS, f"{fam} has no grid"
        grid, cand = runner.GRIDS[fam]
        assert cand in grid, f"{fam}'s candidate is outside its own sweep"


def test_the_ema_is_seeded_on_the_sma_not_the_first_close(runner):
    """A 200-period EMA seeded on one close carries that price with weight
    (1-alpha)^k for hundreds of bars. Seeded on the first n closes' SMA, which
    is the convention."""
    s = [(f"d{i}", 100.0) for i in range(50)]
    assert runner._ema(s, 30, 10) == pytest.approx(100.0)
