"""F308 / CL-1324: metamorphic relations through the backtest and paper engines.

THE GAP (research/R-F308-engine-oracles.md, Gap). The scale, permutation and
duplicate relations in `adaptive_apex/health/checkers/correct.py` were applied
to toy inputs only; no test scaled prices or shifted dates through
`run_specifications.single_returns` or `t1_paper.step_paper`, the one class of
test that works where no correct answer is known (Kanewala & Bieman 2014,
IST 56(10), section 3.3, graded A).

WHAT THIS DOES, BEYOND WHAT THE ROW'S CHECK ASKS (R3). The row asked for scale
and date-shift relations. This also: (a) holds every registered family to a
CLASS (`tests/engine_oracles.py`), so a family added to `SINGLE` without one
fails here and a new rule cannot dodge the relations by not being listed;
(b) requires each relation to have POWER (the family trades on the fixture),
because a relation over a flat signal holds through any defect; (c) adds the
additivity relation M4 over two instruments and the paper engine's P2, that
stepping bar by bar, as the live loop does, gives exactly the path, trades and
final state of one step over every bar.

THE CLASSES' RELATIONS (measured 2026-12-24 before this test was written,
research/data/R-F308/metamorphic_measure.txt and paper_measure.txt): every
CLOSE_ONLY family held M1-M4 on the GBM fixture and on BTC's 2,958 daily bars;
the six date-shift breaks were exactly the AUX and CALENDAR families.

THE LIMIT, CARRIED WITH IT (Kanewala & Bieman, section 3.3: relations are
"manually identif[ied]"): a relation that holds says the engine is consistent
with itself under that transformation, not that its answer is right. A rule
with a legitimate absolute price level would break M1 and belong in a new class
with its reason, never be dropped from the table.
"""
from __future__ import annotations

import pytest

from tests import engine_oracles as EO


def test_every_family_is_classified_exactly_once():
    classes = EO.CLOSE_ONLY + EO.CALENDAR + EO.AUX + EO.QUIET
    assert len(classes) == len(set(classes)), "a family is in two classes"
    missing = sorted(set(EO.rs().SINGLE) - set(classes))
    stale = sorted(set(classes) - set(EO.rs().SINGLE))
    assert not missing, (f"families with no metamorphic class: {missing}; place each in "
                         "tests/engine_oracles.py with the reason it belongs there")
    assert not stale, f"classified families no longer registered: {stale}"


@pytest.mark.parametrize("family", EO.CLOSE_ONLY)
def test_close_only_family_keeps_all_four_relations(family):
    r = EO.relations(family)
    assert r["trades"] > 0, f"{family} is flat on the fixture: its relations would prove nothing"
    broken = [k for k in ("M1", "M2", "M3", "M4") if r[k] is not True]
    assert not broken, f"{family} breaks {broken} (M1 x2 exact, M2 x3 1e-12, M3 dates +7d, M4 additivity)"


@pytest.mark.parametrize("family", ("opex_week", "seasonality"))
def test_calendar_family_keeps_price_scaling(family):
    """A date shift legitimately moves a calendar rule; a price scale must not."""
    r = EO.relations(family)
    assert r["trades"] > 0 and r["M1"] is True and r["M2"] is True


@pytest.mark.parametrize("family", EO.PAPER_FAMILIES)
def test_paper_engine_keeps_scaling_and_incremental_equals_batch(family):
    r = EO.paper_relations(family)
    assert r["trades"] > 0, f"{family} never trades after admission on the fixture"
    assert r["P1"], f"{family}: paper equity moved when every close was doubled"
    assert r["P2"], f"{family}: stepping bar by bar differs from one step over every bar"


# ------------------------------------------------------------------ plants
def _plant_rule(monkeypatch, name, fn):
    monkeypatch.setitem(EO.rs().SINGLE, name, fn)
    monkeypatch.setitem(EO.rs().GRIDS, name, ([{}], {}))


def test_plant_red_an_absolute_price_threshold_breaks_m1(monkeypatch):
    """A rule that buys above a fixed price level (no scale-free rule does): the
    level is the fixture's own median close after warm-up, so it trades."""
    closes = sorted(c for _, c in EO.series()["A"][EO.rs().WARMUP:])
    level = closes[len(closes) // 2]
    _plant_rule(monkeypatch, "plant_level", lambda s, i, p, pos: 1 if s[i][1] > level else 0)
    r = EO.relations("plant_level")
    assert r["trades"] > 0 and r["M1"] is False and r["M2"] is False


def test_plant_red_a_rule_reading_the_date_breaks_m3(monkeypatch):
    """A close-only-looking rule that reads the weekday: the date shift keeps the
    weekday, so plant on the day of month."""
    import datetime as dt
    _plant_rule(monkeypatch, "plant_dated",
                lambda s, i, p, pos: 1 if dt.date.fromisoformat(s[i][0]).day <= 15 else 0)
    r = EO.relations("plant_dated")
    assert r["trades"] > 0 and r["M1"] is True and r["M3"] is False


def test_plant_red_a_rule_leaking_state_across_instruments_breaks_m4(monkeypatch):
    """A rule carrying a step counter across instruments (a module-level cache
    keyed on nothing, the shape of F67 / CL-297's EMA cache): B's decisions then
    depend on whether A was stepped first."""
    seen = {"n": 0}

    def leaky(s, i, p, pos):
        seen["n"] += 1
        return 1 if (seen["n"] // 50) % 2 == 0 else 0
    _plant_rule(monkeypatch, "plant_leak", leaky)
    assert EO.relations("plant_leak")["M4"] is False


def test_plant_red_a_paper_engine_that_reprices_on_restep_breaks_p2(monkeypatch):
    """A paper engine whose every step re-charges a side cost on resume."""
    import json
    from adaptive_apex.testing.t1_paper import step_paper

    def restep(state_path, telemetry_path, **kw):
        out = step_paper(state_path, telemetry_path, **kw)
        rows = state_path.read_text(encoding="utf-8").splitlines()
        last = json.loads(rows[-1])
        last["equity"] = last["equity"] * (1 - 1e-6)
        state_path.write_text("\n".join(rows[:-1] + [json.dumps(last)]) + "\n", encoding="utf-8")
        return out
    r = EO.paper_relations("breakout", step=restep)
    assert r["P2"] is False


def test_plant_red_a_flat_family_is_refused_as_powerless():
    """A relation on a flat signal holds through anything: the test says so."""
    assert EO.relations("abnormal_day_momentum")["trades"] == 0


def test_twin_green_a_real_family_holds_every_relation():
    r = EO.relations("ma_cross")
    assert r["trades"] > 0 and all(r[k] is True for k in ("M1", "M2", "M3", "M4"))
