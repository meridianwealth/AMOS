"""F213 / CL-779 (G39 CP-PRICEABLE-SPAN), PROVISIONAL R-CL779-1: every judged row states its priced span
beside its available span, and the convention its cost was charged under.

Research note: research/R-CL779-priceable-span.md (rule pre-registered in section 4, passed by
scripts/mc_cl779_priced_span.py). The plant test fails on a tree without the build; the twin proves the
charged figure is unchanged.
"""
from __future__ import annotations

import datetime as dt

from adaptive_apex.execution.cost_registry import build_default_registry
from adaptive_apex.research import cell_cost as cc

AS_OF = "2026-12-01"


def _days(first, last, step=1):
    d, out = dt.date.fromisoformat(first), []
    end = dt.date.fromisoformat(last)
    while d <= end:
        out.append(d.isoformat())
        d += dt.timedelta(days=step)
    return out


def _btc_from():
    """BTC-USD's first schedule known by AS_OF, read from the registry, never typed here."""
    reg = build_default_registry()
    day = dt.date.fromisoformat(AS_OF)
    return min(s.effective_from for s in reg.schedules
               if s.instrument_id == "BTC-USD" and s.recorded_at <= day)


def test_plant_judged_row_states_priced_span_beside_available_span():
    """PLANT (R-CL779-1): a BTC series running from 2017 has almost none of its bars inside a registered
    schedule; the cost record must say so, counted bar by bar, with its convention."""
    dates = _days("2017-08-17", AS_OF)
    span = cc.priced_span(instrument="BTC-USD", dates=dates, as_of=AS_OF)
    rec = cc.cost_record(cost=0.016, source=cc.REGISTRY, basis="b", span=span)
    rf = _btc_from()
    assert rec["span"]["convention"] == "decision_date"
    assert rec["span"]["charged_as_of"] == AS_OF
    assert rec["span"]["registered_from"] == rf.isoformat()
    assert rec["span"]["available_bars"] == len(dates)
    assert rec["span"]["priced_bars"] == sum(1 for d in dates if d >= rf.isoformat())
    assert rec["span"]["priced_share"] < 0.10
    assert rec["span"]["gates"] is False


def test_twin_cost_fields_unchanged_with_and_without_span():
    """TWIN (R-CL779-1): the span is recorded beside the cost and moves no charged figure."""
    span = cc.priced_span(instrument="BTC-USD", dates=_days("2020-01-01", "2020-01-10"), as_of=AS_OF)
    a = cc.cost_record(cost=0.016, source=cc.REGISTRY, basis="b")
    b = cc.cost_record(cost=0.016, source=cc.REGISTRY, basis="b", span=span)
    assert {k: v for k, v in b.items() if k != "span"} == a
    assert "span" not in a


def test_bar_on_registered_from_is_priced_and_counts_are_exact_with_gaps():
    """R-CL779-1 rule: a bar ON registered_from counts; density changes do not move the count (the
    calendar-share approximation of the step-1 script is not used)."""
    rf = _btc_from()
    before = _days("2026-01-01", (rf - dt.timedelta(days=1)).isoformat())
    after = _days(rf.isoformat(), AS_OF, step=5)
    span = cc.priced_span(instrument="BTC-USD", dates=before + after, as_of=AS_OF)
    assert span["priced_bars"] == len(after)
    assert span["available_bars"] == len(before) + len(after)


def test_unregistered_instrument_is_never_read_as_priced():
    """R-CL779-1 rule: no schedule means registered_from None and zero priced bars."""
    span = cc.priced_span(instrument="NOSUCH.US", dates=_days("2020-01-01", "2020-02-01"), as_of=AS_OF)
    assert span["registered_from"] is None and span["priced_bars"] == 0


def test_crypto_vendor_alias_followed_and_hindsight_refused():
    """R-CL779-1 rule: the .CC vendor spelling matches as T2's oracle matches it; a schedule not yet
    recorded on as_of is not counted."""
    rf = _btc_from()
    dates = _days("2026-01-01", AS_OF)
    alias = cc.priced_span(instrument="BTC-USD.CC", dates=dates, as_of=AS_OF)
    assert alias["registered_from"] == rf.isoformat()
    early = cc.priced_span(instrument="BTC-USD", dates=dates, as_of="2026-01-01")
    assert early["registered_from"] is None and early["priced_bars"] == 0


def test_creation_judge_passes_the_span_over_the_judged_series():
    """WIRING (R-CL779-1): `run_cell_pipeline` hands `cost_record` the span over the same `series` the
    judge consumed (the `data.consumed` digest's series), read from the function's own source."""
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "run_cell_pipeline")
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", "") == "cost_record"]
    assert calls, "run_cell_pipeline no longer records the charged cost"
    span = [k.value for c in calls for k in c.keywords if k.arg == "span"]
    assert span and all(getattr(v.func, "attr", "") == "priced_span" for v in span)
    text = ast.unparse(span[0])
    assert "series" in text and "run_on" in text and "sym" in text
