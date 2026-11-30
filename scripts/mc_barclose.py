r"""STATION 6 for the L04 cluster — break the completeness owner before the row.

Seven invariants over `adaptive_apex/data_vendors/bar_completeness.py`, five
planted controls that MUST go RED, and a policy arm that measures what the
open bar is worth to a strategy with no edge at all.

THE DISCIPLINE THIS FILE EXISTS FOR
=====================================
**Each invariant is written down and then attacked on a KNOWN-GOOD world
before it is trusted.** Two invariants of this programme's own making were
FALSE: L02's I2 asserted the paper engine cannot out-score the backtest, and
L03's first span check would have breached a perfectly regular series. A
false invariant does not merely fail to catch a defect — it HIDES one,
because a green run reads as evidence. So `break_tests()` runs first and its
findings are reported even when every invariant passes.

THE POLICY ARM
================
The literature disagrees about the DEFAULT (`research/R-CL62-83-barclose.md`
section 2): Daniel, Sornette & Wöhrmann price a filtration breach at up to
8% a year with *"a gross overestimation of … the Sharpe ratio"*, while
Bańbura, Giannone & Reichlin hold that *"the timeliness of data matters"* and
that discarding the ragged edge costs accuracy. Both are about different
questions — fitting versus the present — so the arm measures the one that
bears on §43 G6-2's definition of edge: **the Sharpe a strategy with NO
planted edge earns purely from reading a bar that had not closed.**

Seeded; worlds and seeds stated in `artifacts/mc_barclose.json`.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import pathlib
import random
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)
from adaptive_apex.series.provenance import (  # noqa: E402
    SeriesProvenance, TailExclusion, trusted_prefix,
)

#: R1 — BASIS: chosen a priori. 4,000 is the world count every other mc_
#: script in this estate uses for a per-world boolean, and nothing here is
#: more delicate than those; the seeds are fixed so a re-run is identical.
WORLDS = 4000
SEEDS = (20261005, 20261006, 20261007)

CAL = build_default_session_calendar()


# ───────────────────────────────────────────────────────── world generation

def _daily_world(rng, *, symbol: str, days: int = 40):
    """A daily series ending on `end_day`, and an observation moment."""
    end_day = _dt.date(2026, 9, 14) + _dt.timedelta(days=rng.randrange(0, 21))
    bars = [((end_day - _dt.timedelta(days=days - 1 - i)).isoformat(),
             100.0 + i) for i in range(days)]
    return bars, end_day


def _intraday_world(rng, *, interval: str = "1h", n: int = 50):
    seconds = bc.INTERVAL_SECONDS[interval]
    start = _dt.datetime(2026, 9, 20, 0, 0, tzinfo=_dt.timezone.utc)
    bars = [((start + _dt.timedelta(seconds=seconds * i)).strftime(
        "%Y-%m-%d %H:%M"), 100.0 + i) for i in range(n)]
    last_open = start + _dt.timedelta(seconds=seconds * (n - 1))
    return bars, last_open, seconds


# ─────────────────────────────────────────────────────────────── invariants

def i1_known_good(rng) -> bool:
    """A series every bar of which closed long before we looked is trusted
    WHOLE — no basis, no venue and no interval may withhold a bar from it."""
    symbol = rng.choice(["BTC-USD.CC", "AMD.US", "ISUS.LSE"])
    bars, end_day = _daily_world(rng, symbol=symbol)
    observed = _dt.datetime.combine(
        end_day + _dt.timedelta(days=4), _dt.time(23, 0),
        tzinfo=_dt.timezone.utc)
    r = bc.completeness(bars, observed_at=observed, symbol=symbol,
                        interval="1d", calendar=CAL)
    return r.trusted_bars == len(bars) and r.basis in (
        "SESSION_CALENDAR", "UTC_GRID")


#: The gap between the naive grid and a vendor's STATED close, in seconds.
#: R1 — BASIS: chosen a priori, to make the two answers DIFFER IN VALUE and
#: not merely in label. A plant that discards the vendor's statement must
#: change the trusted COUNT, or the invariant is only checking a string.
VENDOR_GRID_GAP_SECONDS = 1800


def i2_vendor_close_decides(rng) -> bool:
    """Where the vendor STATES the close, that statement decides — and it
    decides against the grid when the two give DIFFERENT counts."""
    bars, last_open, seconds = _intraday_world(rng)
    closes = [(_dt.datetime.strptime(b[0], "%Y-%m-%d %H:%M").replace(
        tzinfo=_dt.timezone.utc) + _dt.timedelta(
            seconds=seconds + VENDOR_GRID_GAP_SECONDS)).timestamp()
        for b in bars]
    observed = last_open + _dt.timedelta(seconds=seconds + 60)
    grid = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                           interval="1h")
    stated = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                             interval="1h", vendor_close_times=closes)
    return (stated.trusted_bars == len(bars) - 1
            and grid.trusted_bars == len(bars)
            and stated.basis == "VENDOR_CLOSE_TIME")


def i3_session_calendar(rng) -> bool:
    """An equity daily bar dated the observation day is open BEFORE that
    venue's close and complete AFTER it. Both halves, every time."""
    symbol = rng.choice(["AMD.US", "ISUS.LSE"])
    bars, end_day = _daily_world(rng, symbol=symbol)
    close = bc.session_close_utc(bc.venue_for(symbol), end_day, CAL)
    if close is None:
        return False
    before = bc.completeness(bars, observed_at=close - _dt.timedelta(hours=1),
                             symbol=symbol, interval="1d", calendar=CAL)
    after = bc.completeness(bars, observed_at=close + _dt.timedelta(hours=1),
                            symbol=symbol, interval="1d", calendar=CAL)
    return (before.trusted_bars == len(bars) - 1
            and after.trusted_bars == len(bars)
            and after.basis == "SESSION_CALENDAR")


#: The symbols I4's world treats as UNDETERMINED (no calendar in
#: `bc.EQUITY_SUFFIX_VENUE`). R1 — BASIS: the suite's own list
#: (`tests/test_bar_completeness.py`), as cd93f6e2 and aae23b25 chose it. A
#: ruled registration of one of these suffixes STALES this world (CL-421,
#: CL-957), and `world_check` names it.
I4_UNDETERMINED = ("ASML.AS", "ABBN.SW", "7203.TSE", "D05.SG")


def world_check() -> dict:
    """Which of I4's examples the module's RULED table now registers.

    REPORTED, never part of the verdict. A suffix in `EQUITY_SUFFIX_VENUE`
    got there by a ruling (addendum 768, CL-62), so an I4 RED on it is this
    gate's world gone stale, and its repair is R-F118-1's (addendum 939).
    This reads the TABLE, not `venue_for`'s answer: a `venue_for` that gives
    a venue to a suffix the table does not hold (plant P1's shape, a real
    defect) is NOT named here, and stays the module's. Mirrors `venue_for`'s
    equity match (a suffix match on the upper-cased symbol). CL-957,
    `research/R-CL957-barclose-stale-world.md`.
    """
    stale = [s for s in I4_UNDETERMINED
             if any(s.strip().upper().endswith(suffix)
                    for suffix in bc.EQUITY_SUFFIX_VENUE)]
    return {"i4_examples": list(I4_UNDETERMINED),
            "registered_in_table": stale,
            "reading": ("STALE WORLD: an I4 RED on these is the gate's, not "
                        "the module's; repair the draw under R-F118-1"
                        if stale else "every I4 example is unregistered")}


def i4_undetermined_is_conservative(rng) -> bool:
    """No calendar and no vendor close: the final bar is WITHHELD. Never
    trusted, whatever the observation moment — including one years later,
    because the absence is of evidence, not of time."""
    symbol = rng.choice(list(I4_UNDETERMINED))
    bars, end_day = _daily_world(rng, symbol=symbol)
    late = _dt.datetime.combine(end_day + _dt.timedelta(days=rng.randrange(
        1, 900)), _dt.time(12, 0), tzinfo=_dt.timezone.utc)
    r = bc.completeness(bars, observed_at=late, symbol=symbol,
                        interval="1d", calendar=CAL)
    return (r.trusted_bars == len(bars) - 1
            and r.basis == "UNDETERMINED"
            and r.origin_close is None)


def i5_bounds(rng) -> bool:
    """0 <= trusted <= present, for an empty series, a one-bar series, and a
    series every bar of which is still open."""
    empty = bc.completeness([], observed_at="2026-10-05T00:00:00+00:00",
                            symbol="BTC-USD.CC", interval="1d")
    if not (empty.bars_present == 0 and empty.trusted_bars == 0):
        return False
    one = bc.completeness([("2026-10-05", 1.0)],
                          observed_at="2026-10-05T01:00:00+00:00",
                          symbol="BTC-USD.CC", interval="1d", calendar=CAL)
    if not (0 <= one.trusted_bars <= 1):
        return False
    bars, last_open, seconds = _intraday_world(rng, n=6)
    early = _dt.datetime.strptime(bars[0][0], "%Y-%m-%d %H:%M").replace(
        tzinfo=_dt.timezone.utc)
    allopen = bc.completeness(bars, observed_at=early, symbol="BTC-USD.CC",
                              interval="1h")
    return 0 <= allopen.trusted_bars <= len(bars) and allopen.trusted_bars == 0


def i6_round_trip(rng) -> bool:
    """A sidecar this module writes is readable by `series/provenance.py`,
    and `trusted_prefix` returns exactly the declared count with the
    exclusion VISIBLE — R-TB-4's whole point."""
    bars, last_open, seconds = _intraday_world(rng, n=30)
    observed = last_open + _dt.timedelta(seconds=seconds // 3)
    r = bc.completeness(bars, observed_at=observed, symbol="BTC-USD.CC",
                        interval="1h")
    fields = bc.sidecar_fields(r, symbol="BTC-USD.CC", venue="kraken",
                               source="binance-public-klines",
                               series_id="BTC-USD.CC@1h")
    if any(k not in fields for k in (
            "schema_version", "series_id", "bar_interval_seconds",
            "timestamp_unit", "timestamp_convention", "interval_declared_by",
            "symbol", "venue", "source", "trusted_bars")):
        return False
    prov = SeriesProvenance(
        series_id=fields["series_id"],
        bar_interval_seconds=fields["bar_interval_seconds"],
        timestamp_unit=fields["timestamp_unit"],
        timestamp_convention=fields["timestamp_convention"],
        interval_declared_by=fields["interval_declared_by"],
        symbol=fields["symbol"], venue=fields["venue"],
        source=fields["source"], trusted_bars=fields["trusted_bars"])
    kept, exclusion = trusted_prefix(bars, prov, reason="mc")
    return (len(kept) == r.trusted_bars
            and isinstance(exclusion, TailExclusion)
            and exclusion.any_excluded == (r.bars_excluded > 0)
            and exclusion.bars_excluded == r.bars_excluded)


def i7_legacy_is_undeclared(rng) -> bool:
    """A sidecar written before this module declares NOTHING — it must not
    read as all-bars-trusted. 3,087 of them are on disk."""
    legacy = {"symbol": "BTC-USD.CC", "vendor": "EODHD", "bars": 900,
              "fetched_on": "2026-10-05", "first": "2024-01-01",
              "last": "2026-10-05"}
    r = bc.read_sidecar(legacy)
    return (r.trusted_bars is None and r.basis == "UNDECLARED"
            and not r.declared and r.bars_present == 900)


INVARIANTS = {
    "I1 a fully-closed series is trusted whole": i1_known_good,
    "I2 a stated vendor close decides, over the grid": i2_vendor_close_decides,
    "I3 the session calendar opens and closes the equity day": i3_session_calendar,
    "I4 UNDETERMINED withholds the final bar, always": i4_undetermined_is_conservative,
    "I5 0 <= trusted <= present, empty and all-open included": i5_bounds,
    "I6 the declaration round-trips to a visible exclusion": i6_round_trip,
    "I7 a legacy sidecar reads UNDECLARED, never trusted-all": i7_legacy_is_undeclared,
}


# ─────────────────────────────────────── break tests, run BEFORE the plants

def break_tests() -> list:
    """Attack each invariant on a world where it MUST NOT fire.

    An invariant that fires on a known-good world is false, and a false
    invariant hides defects rather than finding them. Each entry says what
    was tried and what happened.
    """
    out = []

    # I3's tempting shorter form would be "an equity bar dated the
    # observation day is open". That is FALSE after the venue closes, and
    # the real I3 checks both halves for exactly this reason.
    close = bc.session_close_utc("ibkr", _dt.date(2026, 9, 16), CAL)
    bars = [((_dt.date(2026, 9, 16) - _dt.timedelta(days=9 - i)).isoformat(),
             100.0 + i) for i in range(10)]
    after = bc.completeness(bars, observed_at=close + _dt.timedelta(hours=2),
                            symbol="AMD.US", interval="1d", calendar=CAL)
    out.append({
        "attack": "I3 shortened to 'a bar dated the observation day is open'",
        "world": "AMD.US observed two hours AFTER the NYSE close",
        "would_the_short_form_fire": True,
        "does_the_real_invariant_fire": after.trusted_bars != len(bars),
        "verdict": "the short form is FALSE here; the real I3 passes"
                   if after.trusted_bars == len(bars) else
                   "THE REAL INVARIANT IS ALSO FALSE — do not trust it"})

    # R-TB-3 clause 2: a bar closing EXACTLY at the moment is admissible.
    # An invariant written with `<` instead of `<=` would withhold it, and
    # would do so on a perfectly ordinary series.
    exact = bc.completeness(bars, observed_at=close, symbol="AMD.US",
                            interval="1d", calendar=CAL)
    out.append({
        "attack": "a bar closing EXACTLY at the observation moment",
        "world": "AMD.US observed at the NYSE close to the second",
        "rule": "R-TB-3 clause 2 — at t is admissible, after t is not",
        "trusted": exact.trusted_bars, "present": exact.bars_present,
        "verdict": "admissible, as ratified" if exact.trusted_bars == len(bars)
                   else "WITHHELD — off by one against R-TB-3 clause 2"})

    # I4 on a world where the series is OLD. The absence of a calendar is an
    # absence of EVIDENCE, so time cannot cure it — but an invariant that
    # said "an undetermined tail is always a RECENT bar" would be false.
    old = [((_dt.date(2019, 1, 10) + _dt.timedelta(days=i)).isoformat(),
            100.0 + i) for i in range(10)]
    r = bc.completeness(old, observed_at="2026-10-05T00:00:00+00:00",
                        symbol=I4_UNDETERMINED[0], interval="1d", calendar=CAL)
    out.append({
        "attack": "I4 against a seven-year-old series on an uncalendared venue",
        "world": f"{I4_UNDETERMINED[0]}, last bar 2019-01-19, observed 2026-10-05",
        "trusted": r.trusted_bars, "present": r.bars_present,
        "verdict": "still withheld — the gap is evidence, not time; this is "
                   "the COST of the conservative default and is stated, not "
                   "hidden" if r.trusted_bars == len(old) - 1 else
                   "I4 does not hold here"})

    # The known-good world for the whole module: a crypto series fetched days
    # later. Nothing may be withheld.
    kg = [((_dt.date(2026, 9, 1) + _dt.timedelta(days=i)).isoformat(),
           100.0 + i) for i in range(30)]
    r = bc.completeness(kg, observed_at="2026-10-05T12:00:00+00:00",
                        symbol="BTC-USD.CC", interval="1d", calendar=CAL)
    out.append({
        "attack": "the module's own known-good world",
        "world": "BTC-USD.CC, last bar 2026-09-30, observed 2026-10-05",
        "trusted": r.trusted_bars, "present": r.bars_present,
        "basis": r.basis,
        "verdict": "nothing withheld, as it must be"
                   if r.trusted_bars == len(kg) else
                   "A COMPLETE SERIES WAS TRUNCATED — the owner is wrong"})
    return out


# ──────────────────────────────────────────────────────────────── the plants

def run_plants() -> dict:
    """Each plant is a MUTATION of the owner, applied and reverted. A plant
    that does not turn an invariant RED is a plant the invariant cannot see.
    """
    results = {}
    rng = random.Random(SEEDS[0])

    # P1 — UNDETERMINED becomes permissive.
    original = bc.venue_for
    try:
        bc.venue_for = lambda symbol: "kraken"   # every symbol gets a grid
        results["P1 UNDETERMINED made permissive (every symbol gets a venue)"] = {
            "I4": i4_undetermined_is_conservative(random.Random(1))}
    finally:
        bc.venue_for = original

    # P2 — the vendor's stated close is ignored.
    original_c = bc.completeness
    try:
        def no_vendor(*a, **k):
            k.pop("vendor_close_times", None)
            return original_c(*a, **k)
        bc.completeness = no_vendor
        results["P2 the vendor's stated close time is discarded"] = {
            "I2": i2_vendor_close_decides(random.Random(2))}
    finally:
        bc.completeness = original_c

    # P3 — the bar's close is taken to be the moment we observed it (the
    # defect itself: the observer's clock wearing the origin's name).
    try:
        def observer_clock(*a, **k):
            r = original_c(*a, **k)
            return bc.Completeness(
                r.bars_present, r.bars_present, r.basis, r.observed_at,
                r.observed_at, r.timestamp_convention,
                r.bar_interval_seconds, "planted: origin := observed")
        bc.completeness = observer_clock
        results["P3 origin time := observed time (the defect itself)"] = {
            "I2": i2_vendor_close_decides(random.Random(3)),
            "I3": i3_session_calendar(random.Random(3)),
            "I4": i4_undetermined_is_conservative(random.Random(3))}
    finally:
        bc.completeness = original_c

    # P4 — a legacy sidecar reads as fully trusted.
    original_r = bc.read_sidecar
    try:
        bc.read_sidecar = lambda s: bc.Completeness(
            int(s.get("bars") or 0), int(s.get("bars") or 0), "UNDETERMINED",
            "", None, "open", 86400, "planted: legacy blessed")
        results["P4 a legacy sidecar reads as fully trusted"] = {
            "I7": i7_legacy_is_undeclared(random.Random(4))}
    finally:
        bc.read_sidecar = original_r

    # P5 — strict inequality: a bar closing AT the moment is withheld,
    # against R-TB-3 clause 2.
    try:
        def strict(*a, **k):
            r = original_c(*a, **k)
            if r.trusted_bars and r.origin_close and r.origin_close == \
                    r.observed_at:
                return bc.Completeness(
                    r.bars_present, r.trusted_bars - 1, r.basis,
                    r.observed_at, r.origin_close, r.timestamp_convention,
                    r.bar_interval_seconds, "planted: close < moment")
            return r
        bc.completeness = strict
        close = bc.session_close_utc("ibkr", _dt.date(2026, 9, 16), CAL)
        bars = [((_dt.date(2026, 9, 16) - _dt.timedelta(days=9 - i)
                  ).isoformat(), 100.0 + i) for i in range(10)]
        exact = bc.completeness(bars, observed_at=close, symbol="AMD.US",
                                interval="1d", calendar=CAL)
        results["P5 a bar closing AT the moment is withheld (R-TB-3 cl.2)"] = {
            "clause2_holds": exact.trusted_bars == len(bars)}
    finally:
        bc.completeness = original_c
    return results


# ───────────────────────────────────────────────────── the policy arm

def _sharpe(xs) -> float:
    if len(xs) < 2:
        return 0.0
    sd = statistics.pstdev(xs)
    return 0.0 if sd == 0 else (statistics.fmean(xs) / sd) * math.sqrt(252)


def policy_arm(seed: int, worlds: int) -> dict:
    """What is the open bar worth to a strategy with NO edge?

    Each world is a driftless random walk sampled at minute resolution and
    aggregated to daily bars. The decision is taken intraday at a uniformly
    random moment of the final day.

    * **today** — the strategy reads 'today's close' and receives the price
      AT THE DECISION MOMENT, then is scored as if it had traded at that
      same price. That is the repainting race: the signal and the fill are
      the same number.
    * **drop** — the open bar does not exist; the decision uses yesterday's
      close and is scored on the real next close.
    * **declare** — the open bar is available and MARKED; the decision may
      use it as information, but is scored on the real next close.

    The measured quantity is the annualised Sharpe of a no-edge rule. Any
    Sharpe materially above zero is manufactured by the data path.
    """
    rng = random.Random(seed)
    rets = {"today": [], "drop": [], "declare": []}
    for _ in range(worlds):
        minutes = 390
        path = [100.0]
        for _m in range(minutes):
            path.append(path[-1] * (1.0 + rng.gauss(0.0, 0.0008)))
        prev_close = path[0]
        decision_at = rng.randrange(30, minutes)
        price_now = path[decision_at]
        true_close = path[-1]
        signal_today = 1 if price_now > prev_close else -1
        signal_prior = 1 if prev_close > path[0] * (
            1.0 + rng.gauss(0.0, 0.0008)) else -1
        # today: entry AND exit at the same repainted "close"
        rets["today"].append(signal_today * (price_now - prev_close)
                             / prev_close)
        # drop: no view of today at all; scored on the real close
        rets["drop"].append(signal_prior * (true_close - prev_close)
                            / prev_close)
        # declare: today's partial is information; scored on the real close
        rets["declare"].append(signal_today * (true_close - price_now)
                               / price_now)
    return {k: {"sharpe_annualised": round(_sharpe(v), 3),
                "mean_bp": round(statistics.fmean(v) * 1e4, 3),
                "n": len(v)} for k, v in rets.items()}


def main() -> int:
    world = world_check()      # read before any plant mutates the module
    breaks = break_tests()
    inv = {}
    for name, fn in INVARIANTS.items():
        failures = []
        for seed in SEEDS:
            rng = random.Random(seed)
            for w in range(200):
                try:
                    ok = fn(rng)
                except Exception as exc:        # a raise is a failure
                    ok = False
                    failures.append(f"seed {seed} world {w}: {exc!r}")
                    break
                if not ok:
                    failures.append(f"seed {seed} world {w}: returned False")
                    break
        inv[name] = {"pass": not failures, "failures": failures[:3]}

    plants = run_plants()
    plant_red = {}
    for name, checks in plants.items():
        # A plant is RED when at least one invariant it should trip is False.
        plant_red[name] = {"invariants": checks,
                           "RED": any(v is False for v in checks.values())}

    policy = {str(s): policy_arm(s, WORLDS) for s in SEEDS}

    all_inv = all(v["pass"] for v in inv.values())
    all_red = all(v["RED"] for v in plant_red.values())
    breaks_ok = all("do not trust" not in str(b.get("verdict", ""))
                    and "is wrong" not in str(b.get("verdict", ""))
                    and "off by one" not in str(b.get("verdict", ""))
                    and "does not hold" not in str(b.get("verdict", ""))
                    for b in breaks)
    verdict = "GREEN" if (all_inv and all_red and breaks_ok) else "RED"

    out = {"measured_on": _dt.date.today().isoformat(),
           "worlds_per_seed": WORLDS, "seeds": list(SEEDS),
           "break_tests_run_first": breaks,
           "invariants": inv, "plants": plant_red,
           "policy_arm_no_edge_sharpe": policy,
           "verdict": verdict,
           "world_check": world}
    art = REPO / "artifacts" / "mc_barclose.json"
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in
                      ("verdict", "invariants", "plants",
                       "policy_arm_no_edge_sharpe")}, indent=2))
    print(f"\nWORLD CHECK (CL-957, reported, not in the verdict): "
          f"{world['reading']}"
          + (f" {world['registered_in_table']}"
             if world["registered_in_table"] else ""))
    print("\nBREAK TESTS (run before the plants):")
    for b in breaks:
        print(" -", b["attack"], "->", b["verdict"])
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
