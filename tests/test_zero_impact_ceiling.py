r"""`G32 CP-IMPACT-PROFILE` — **both of the row's options are refuted by
measurement**, so the answer is a third one: a DERIVED SIZE BOUND.

THE ROW OFFERED TWO
===================
*"a profile registered per instrument from its OWN sampled measurement with
`impact_threshold_usd` set to that instrument's measured top-of-book notional,
dated, PROVISIONAL pending confirmation; **or** the 0.0 point recorded as a
RULED choice with the ladder cited as the reason it is safe."*

Measured before choosing, and the numbers close both:

      2026-09-22  BTC-USD      USD    171
      2026-09-22  BTC-USD      USD    172
      2026-10-01  BTC-USD      USD  2,347
      2026-10-02  BTC-USD      USD 15,213
      2026-10-02  ETH-USD      USD  6,486
      2026-10-02  XRP-USD      USD  4,637

**OPTION 2 IS REFUTED BY THE PILOT CEILING.** Impact beyond the touch is exactly
0.0 only while the order fits at the touch. The ratified order is GBP 7 (about
USD 9), which clears the WORST observation by 19x — so 0.0 is exact *today*. But
the **GBP 1,000 pilot ceiling is about USD 1,300, which exceeds the worst
measured top-of-book of USD 171 by 7.6x**, and `config/system.yaml`'s own
`placeholder_notional_usd = 1000` exceeds it too. A blanket ruled 0.0 would be
false at a ceiling the programme already has.

**OPTION 1 IS REFUTED BY THE SAME NUMBERS.** The top-of-book ranges USD 171 to
USD 15,213 across four measured days — an **89x spread** — so registering one
day's value as `impact_threshold_usd` is the stale-figure defect, on a quantity
the store's own basis calls second-to-second variable.

THE THIRD OPTION
================
Report the size below which 0.0 is **provable from the worst observation ever
recorded**. Below it no second level is consumed on ANY measured day, so 0.0 is
arithmetic rather than a model. Above it the answer is **not "some impact"** —
it is UNKNOWN on a thin day, which is a different claim and the one `G28`'s
ladder already refuses to extrapolate past.

**The MINIMUM is used, not the median, and the direction is why**: a median
ceiling would be wrong on half the days, and that error admits cells that cannot
pay.
"""
from __future__ import annotations

import json
import pathlib

import pytest

from adaptive_apex.execution.impact_estimate import (
    ImpactBoundUnmeasured,
    ImpactMisuse,
    zero_impact_ceiling_usd,
    zero_impact_holds,
)

STORE = (pathlib.Path(__file__).resolve().parents[1]
         / "data" / "health" / "impact_measurements.jsonl")


def live_rows():
    if not STORE.exists():
        pytest.skip("no impact measurement store in this environment")
    return [json.loads(l) for l in
            STORE.read_text(encoding="utf-8").splitlines() if l.strip()]


# ------------------------------------------- the bound is the MINIMUM

def test_the_ceiling_is_the_SMALLEST_measured_top_of_book_not_the_median():
    """**The direction is the whole safety argument.** A median ceiling would be
    wrong on half the days, and that error admits cells that cannot pay."""
    rows = [{"top_of_book_usd": 171.0, "run_on": "2026-09-22", "instrument": "A"},
            {"top_of_book_usd": 15213.0, "run_on": "2026-10-02", "instrument": "A"},
            {"top_of_book_usd": 4637.0, "run_on": "2026-10-02", "instrument": "B"}]
    c = zero_impact_ceiling_usd(rows)
    assert c["ceiling_usd"] == 171.0
    assert c["worst_on"] == "2026-09-22"
    assert c["observations"] == 3


def test_the_basis_states_the_SPREAD_so_the_variability_is_visible():
    """An 89x spread is the reason a registered threshold would be stale. A
    bound that hid it would look far more solid than it is."""
    c = zero_impact_ceiling_usd(live_rows())
    assert c["spread_ratio"] > 10.0
    assert "spread across days" in c["basis"]
    assert "MINIMUM is used and not the median" in c["basis"]


def test_the_basis_NAMES_the_day_and_instrument_of_the_worst_observation():
    c = zero_impact_ceiling_usd(live_rows())
    assert c["worst_on"] in c["basis"]
    assert c["worst_instrument"] in c["basis"]


# ------------------------------------------- what holds and what does not

def test_the_ratified_order_size_is_INSIDE_the_bound():
    """GBP 7 is about USD 9. 0.0 is exact at today's order size, and that is
    worth asserting because it is the half of the row that IS safe."""
    v = zero_impact_holds(9.10, live_rows())
    assert v["holds"] is True
    assert v["margin"] > 10.0
    assert "PROVABLE" in v["verdict"]


def test_the_PILOT_CEILING_is_OUTSIDE_the_bound_which_refutes_a_blanket_zero():
    """**The refutation of the row's option 2.** GBP 1,000 is about USD 1,300
    against a worst measured top-of-book of USD 171."""
    v = zero_impact_holds(1_300.0, live_rows())
    assert v["holds"] is False
    assert "NOT provable" in v["verdict"]
    assert "walks the book" in v["verdict"]


def test_the_CONFIG_placeholder_notional_is_also_OUTSIDE_the_bound():
    """`config/system.yaml`'s `placeholder_notional_usd = 1000`. The estate's
    own default size is past the point where 0.0 is provable."""
    v = zero_impact_holds(1_000.0, live_rows())
    assert v["holds"] is False


def test_exactly_AT_the_bound_still_holds():
    """The order fits at the touch when it equals the resting notional, so the
    boundary is inclusive. An off-by-one here would refuse a provable case."""
    rows = [{"top_of_book_usd": 171.0, "run_on": "d", "instrument": "A"}]
    assert zero_impact_holds(171.0, rows)["holds"] is True
    assert zero_impact_holds(171.01, rows)["holds"] is False


# ------------------------------------------- refusals

def test_NO_measurement_is_an_ABSENCE_not_an_infinite_bound():
    """A missing bound must not read as "any size is fine", and must not read as
    zero either."""
    with pytest.raises(ImpactBoundUnmeasured, match="ABSENT, not infinite"):
        zero_impact_ceiling_usd([])
    with pytest.raises(ImpactBoundUnmeasured):
        zero_impact_ceiling_usd([{"run_on": "d"}])


def test_malformed_rows_are_SKIPPED_rather_than_killing_the_bound():
    """One bad row must not lose the others — the same blast-radius rule the
    fee-tier guard records."""
    rows = [{"top_of_book_usd": "not-a-number"}, {"top_of_book_usd": None},
            {"top_of_book_usd": -5.0}, "not-a-dict",
            {"top_of_book_usd": 171.0, "run_on": "d", "instrument": "A"}]
    c = zero_impact_ceiling_usd(rows)
    assert c["ceiling_usd"] == 171.0
    assert c["observations"] == 1


def test_a_non_positive_size_is_refused():
    with pytest.raises(ImpactMisuse, match="size must be positive"):
        zero_impact_holds(0.0, live_rows())


def test_the_verdict_carries_the_MARGIN_and_not_just_a_boolean():
    """A caller that learns only *no* cannot tell a size just over the bound
    from one far past the deepest book ever seen."""
    rows = live_rows()
    near = zero_impact_holds(200.0, rows)
    far = zero_impact_holds(1_000_000.0, rows)
    assert near["holds"] is far["holds"] is False
    assert near["verdict"] != far["verdict"]
    assert "1.2x" in near["verdict"] or "1.1x" in near["verdict"]


# ------------------------------------------- and no profile was registered

def test_NO_impact_profile_was_registered_which_is_the_rows_option_1_refused():
    """Option 1 is refused, not merely skipped: an 89x-variable quantity cannot
    be a dated constant."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    for s in build_default_registry().schedules:
        assert s.impact_profile == (), s.schedule_id
        assert s.impact_threshold_usd == 0.0, s.schedule_id
