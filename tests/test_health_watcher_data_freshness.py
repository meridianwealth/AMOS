"""Break-tests for the watcher's data-freshness check (H76, addendum 268).

The gap this closes, named (R3): nothing in the estate compared the
newest daily bar to the calendar, so the 2026-09-01..11 freeze ran ten
days with every loop green while the stall alarm blamed intake
(addendum 263). What the mechanism does that the check did not require:
it watches EVERY admitted leg (multi-leg strategies included), resolves
the ISUS-style series proxy, treats a MISSING cache as staler than
stale, and re-attributes a concurrent funnel-stall finding to the data
— none of which the original finding demanded.

Planted worlds throughout; the cycle day is threaded, never the wall
clock, so every case is deterministic.
"""

import json
import os

from adaptive_apex.health.watcher import (
    FRESHNESS_MAX_AGE_DAYS, data_freshness, run_cycle)


def _w(root, rel, obj, jsonl=False):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if jsonl:
            for r in obj:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(obj, fh)


def _cache(root, symbol, last_bars):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = os.path.join(str(root), "data", "cache", f"{safe}_daily.csv")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        for d in last_bars:
            fh.write(f"{d},100.0\n")


def _base_estate(root):
    _w(root, "data/kill_switch.json", {"enabled": True})
    _w(root, "data/compliance/authority_signoff.json",
       {"authority": "Hussain", "signed_on": "2026-08-31"})


def _registry(root, instruments):
    _w(root, "data/tester/registry.jsonl",
       [{"strategy_id": f"S-{i}", "family": "f", "instrument": inst,
         "verified_on": "2026-08-30"} for i, inst in enumerate(instruments)],
       jsonl=True)


def _cycle(root, day):
    return run_cycle(day, now=1.8e9, root=str(root),
                     health_root=str(root / "health"))


# ------------------------------------------------------- the frozen world


def test_the_september_freeze_replayed_fires_on_every_stale_leg(tmp_path):
    """The exact incident: equity and fx legs frozen at 09-01, cycle day
    09-11 — ten days old, over every class limit. One alarm per leg."""
    _base_estate(tmp_path)
    _registry(tmp_path, ["AMD.US", "CHFSGD.FOREX"])
    _cache(tmp_path, "AMD.US", ["2026-08-31", "2026-09-01"])
    _cache(tmp_path, "CHFSGD.FOREX", ["2026-08-31", "2026-09-01"])
    receipts, _ = _cycle(tmp_path, "2026-09-11")
    fresh = [r for r in receipts
             if r.question_id == "WATCH.funnel_data_freshness"]
    assert len(fresh) == 2
    assert all(r.outcome == "AMBER" for r in fresh)
    assert any("AMD.US" in r.detail and "10d old" in r.detail
               for r in fresh)


def test_weekend_and_holiday_gaps_stay_quiet(tmp_path):
    """The false-alarm half of the design: a Friday bar read on Monday
    (age 3) is inside every class limit; an equity leg at the measured
    Swiss-holiday worst (6d) plus margin boundary (8d) still passes."""
    _base_estate(tmp_path)
    _registry(tmp_path, ["AMD.US", "CHFSGD.FOREX", "BTC-USD.CC"])
    _cache(tmp_path, "AMD.US", ["2026-09-03"])        # 8d on the 11th
    _cache(tmp_path, "CHFSGD.FOREX", ["2026-09-08"])  # 3d — a weekend
    _cache(tmp_path, "BTC-USD.CC", ["2026-09-09"])    # 2d, crypto limit 3
    receipts, _ = _cycle(tmp_path, "2026-09-11")
    assert not [r for r in receipts
                if r.question_id == "WATCH.funnel_data_freshness"]


def test_crypto_limit_is_tighter_than_equity(tmp_path):
    """Class-awareness is the point: 5 days stale is a breach for a 24/7
    crypto leg and quiet for an equity leg on the same cycle day."""
    _base_estate(tmp_path)
    _registry(tmp_path, ["BTC-USD.CC", "AMD.US"])
    _cache(tmp_path, "BTC-USD.CC", ["2026-09-06"])
    _cache(tmp_path, "AMD.US", ["2026-09-06"])
    receipts, _ = _cycle(tmp_path, "2026-09-11")
    fresh = [r for r in receipts
             if r.question_id == "WATCH.funnel_data_freshness"]
    assert len(fresh) == 1 and "BTC-USD.CC" in fresh[0].detail


def test_a_missing_cache_is_staler_than_stale(tmp_path):
    _base_estate(tmp_path)
    _registry(tmp_path, ["AMD.US"])
    receipts, _ = _cycle(tmp_path, "2026-09-11")
    fresh = [r for r in receipts
             if r.question_id == "WATCH.funnel_data_freshness"]
    assert len(fresh) == 1
    assert "no cached daily series" in fresh[0].detail


def test_series_proxy_is_resolved_not_read_literally(tmp_path):
    """ISUS steps on a declared series (t0_parity.SERIES_SPEC); freshness
    must judge the cache the tester actually reads, not a cache named
    after the instrument.

    F57 / CL-1250 (2026-12-10, session A1): this test read the literal
    "SPY.US", true until CL-813 moved T1 to score the leg on its trade
    route; since then the tester steps ISUS.LSE, so the series is read
    from `scoring_spec`, the declaration T1 itself reads. The intent in
    the first sentence is unchanged."""
    from adaptive_apex.testing.t0_parity import scoring_spec
    stepped = scoring_spec("ISUS")[1]
    _base_estate(tmp_path)
    _registry(tmp_path, ["ISUS"])
    _cache(tmp_path, stepped, ["2026-09-10"])
    rows = data_freshness(str(tmp_path), "2026-09-11")
    assert rows[0]["series_symbol"] == stepped
    assert rows[0]["breach"] is False


def test_multi_leg_strategies_cover_every_leg(tmp_path):
    _base_estate(tmp_path)
    _w(tmp_path, "data/tester/registry.jsonl",
       [{"strategy_id": "S-M", "family": "pair",
         "instrument": "AMD.US",
         "instruments": ["AMD.US", "BTC-USD.CC"],
         "verified_on": "2026-08-30"}], jsonl=True)
    _cache(tmp_path, "AMD.US", ["2026-09-10"])
    _cache(tmp_path, "BTC-USD.CC", ["2026-09-01"])
    rows = data_freshness(str(tmp_path), "2026-09-11")
    assert {r["instrument"] for r in rows} == {"AMD.US", "BTC-USD.CC"}
    assert [r["breach"] for r in rows
            if r["instrument"] == "BTC-USD.CC"] == [True]


def test_freshness_alarms_dedupe_per_day_and_refire_next_day(tmp_path):
    _base_estate(tmp_path)
    _registry(tmp_path, ["AMD.US"])
    _cache(tmp_path, "AMD.US", ["2026-09-01"])
    r1, _ = _cycle(tmp_path, "2026-09-11")
    r2, _ = _cycle(tmp_path, "2026-09-11")
    r3, _ = _cycle(tmp_path, "2026-09-12")
    key = "WATCH.funnel_data_freshness"
    assert [len([r for r in rs if r.question_id == key])
            for rs in (r1, r2, r3)] == [1, 0, 1]


def test_a_stall_with_stale_data_names_the_data_as_likely_cause(tmp_path):
    """The misattribution fix: three identical live funnel days AND
    frozen data — the stall detail must lead the diagnosis with the
    data, not with whatever intake reason sits first on the record."""
    _base_estate(tmp_path)
    _registry(tmp_path, ["AMD.US"])
    _cache(tmp_path, "AMD.US", ["2026-09-01"])
    _w(tmp_path, "data/tester/loop_progress.jsonl",
       [{"cycle_on": "2026-09-11",
         "intake": {"admitted": [], "halted": ["S-X: no scorecard row"]}}],
       jsonl=True)
    days = ["2026-09-11", "2026-09-12", "2026-09-13"]
    receipts = []
    for d in days:
        r, _ = _cycle(tmp_path, d)
        receipts.extend(r)
    stall = [r for r in receipts if r.question_id == "WATCH.funnel_stall"]
    assert stall, "three identical recorded days must raise the stall"
    assert "LIKELY CAUSE — DATA STALE" in stall[-1].detail
    assert "AMD.US" in stall[-1].detail


def test_limits_carry_their_measured_basis():
    """The thresholds are ruled figures with a stated basis (measured max
    gap + 2): a change here is a re-ruling, not a tweak."""
    assert FRESHNESS_MAX_AGE_DAYS == {"crypto": 3, "fx": 5, "equity": 8}
