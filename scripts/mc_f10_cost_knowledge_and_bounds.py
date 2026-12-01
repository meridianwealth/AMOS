r"""MC gate for F10 `LOOP-COST-INPUT`'s last four rows (CL-222, CL-223, CL-224,
CL-229; fold of 2026-10-16; research note
`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md`).

WHAT IT CHECKS
==============
I1 EDGE_KNOWS_CORRECTION  `price_window(known_by=D)` prices every bar inside a
                          restated range at the corrected figure once D has
                          reached the restatement, and counts it (CL-222).
I2 POINT_IN_TIME_KEPT     `price_window()` with no `known_by` equals the
                          registry's own `known_by == as_of` lookup on every
                          bar, and COUNTS the refuted bars rather than hiding
                          them.
I3 CALLERS_PASS_KNOWLEDGE every `price_window(` call in `scripts/` passes a
                          `known_by` (source scan; a new caller without one is
                          RED).
I4 NO_UNSTRUCK_CONTRADICTION  `cost_registry.py` states "true of its own
                          period" only inside a struck span (CL-229).
I5 EQUITY_CALIBRATED      on the four registered US names the derivation
                          assigns the registry's own case: at the registry's
                          v1 window (2026-09-22, no quote known yet) it
                          reproduces ATEYY within 0.01 bps and lands AMD and
                          CHRW on the fallback; at v2's effective date
                          (2026-10-16) it reads the quote record and
                          reproduces AMD 9.14 and CHRW 16.11 bps and the
                          registry's ALL-IN round trip within 1e-6 bps
                          (CL-224, amended by CL-284 — addendum 765).
                          ~~AMD 0.16 / CHRW 0.65 one tick~~ struck 2026-10-17.
                          F10 / CL-1006 (2026-12-01, PROVISIONAL on
                          R-CL1006-1 C+S): the v1 legs read through
                          `adaptive_apex/research/calibration_pins.py`; a
                          vintage moved reads STATE (never a hold), a rule
                          move on pinned bytes reads FAIL.
I6 FLOOR_IS_A_BOUND       on every US name the estate caches, the charge is at
                          or above the floor, and on the registered names the
                          floor is at or below the registry's own all-in.
I7 EQUITY_RULE_MC         the pre-registered Monte Carlo below ADOPTS the rule.
I8 KAPPA_RECOVERED        on planted books with a known hidden fraction, the
                          kappa estimator recovers the planted kappa (median
                          within 0.1) and reads 1.0 with no hidden size.
I9 KAPPA_DECISION         the live kappa store's clean-subset lower 95% bound
                          IS computed (the subset is `kappa_estimate.clean_subset`,
                          the one owner since CL-306, and reaches MIN_INFORMATIVE)
                          and the charge rule R-CL216-3 stands on it: P2 (charge
                          the walk) needs a floor >= 0.5, the break world it
                          failed; below that the touch stays. A subset too small
                          to bound reads UNMEASURED and FAILS this invariant —
                          never a vacuous pass (CL-306: the gate's own restated
                          filter `r.get(k) or 9` dropped every exact-touch row
                          and read n = 4, no bound, OK; corrected 2026-10-17).
                          RE-POINTED 2026-10-28 by R-F118-2's route (addendum
                          936) to the ruling that made "the touch stays" stale:
                          ledger addendum 965 and its dated note of 2026-10-28
                          (CL-433, "yes") decide the walk PER INSTRUMENT at its
                          own clean bound. I9 now holds when the pooled clean
                          bound is computed AND every declared pair's own bound
                          is computed AND the code charges each pair its ruled
                          design (`kappa_estimate.walk_decision`); the rule's
                          reading at each floor is mc_cl216's I6, not this.
I10 LIQUID_TICK_RETIRED   (CL-284, added 2026-10-17) on every cached US name
                          NO derivation reads LIQUID_TICK; every name the old
                          liquid branch would have taken (known ADV >= 1M) is
                          charged at or above its floor by QUOTE_<STAT>,
                          THIN_ROLL or FLOOR_OR_CONSTANT, and the before
                          (the floor the old case charged) / after charge is
                          recorded per name; the quote record is CAUSAL (a run
                          dated on or after the cell's day is never read) and
                          below MIN_QUOTE_SAMPLES counted samples reads ABSENT.

THE EQUITY MONTE CARLO, AND ITS RULE, FIXED BEFORE IT WAS RUN
============================================================
Worlds: a planted 15-minute mid (Gaussian steps, per-bar vol sigma in 0.10% /
0.30% / 0.80%) observed with a half-spread bounce of random sign (Roll's own
model), true spread s in 2 / 5 / 15 / 40 / 100 bps, n in 600 / 2,500 / 6,500
bars, share price USD 50, ADV UNKNOWN (the case for 347 of 425 cached US
names). Truth = the registry builder's commission at USD 5,000 + s. The
constant is 11.02 bps. RULE: adopt iff (a) pooled over the THIN worlds
(s >= 15) the derivation is permissive (charge < truth) on FEWER cells than
the constant, and (b) in EVERY world the derivation is never more permissive
than the constant by more than 2 percentage points. Reported, not gated: the
median ratio of identified Roll to truth (the selection bias the research leg
predicted), and the median |log error| of each.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import glob
import hashlib
import json
import math
import os
import random
import re
import statistics
import sys
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution import cost_registry as cr  # noqa: E402
from adaptive_apex.execution import kappa_estimate as ke  # noqa: E402
from adaptive_apex.execution.spread_estimate import roll_identification  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import backtest_costs as bc  # noqa: E402
from adaptive_apex.research import cell_cost as cl  # noqa: E402
from adaptive_apex.research import calibration_pins as pins  # noqa: E402

R24 = {
    "red": ["--plant-known-by-ignored: price_window drops known_by -> I1",
            "--plant-floor-dropped: the derivation charges the constant below the floor -> I6",
            "--plant-case-collapsed: every US name charged the constant -> I5",
            "--plant-kappa-vs-mid: the estimator measures against the mid, not the touch -> I8",
            "--plant-quote-ignored: the derivation never reads the quote record -> I5 (v2 half), I10",
            "--plant-future-quote: a quote run dated on the cell's day is counted -> I10",
            "--plant-clean-emptied: the clean filter restated with `or 9` (CL-306's own bug) -> I9"],
    "green": ["the as-built code over the same caches, store and worlds: 10 of 10 invariants hold"],
    "same_path": "each plant wraps the SAME functions the healthy run calls, on the same inputs",
    "seeds": {"fixed": [20261016, 7, 11], "fresh": "--seed <the run day>"},
}

CRITERION = (
    "adopt iff (a) pooled over thin worlds (s>=15) the derivation is permissive on "
    "fewer cells than the 11.02 constant AND (b) in every world it is never more "
    "permissive than the constant by more than 2 percentage points")
AS_OF = date(2026, 10, 14)
SEEDS = (20261016, 7, 11)
SPREADS = (2.0, 5.0, 15.0, 40.0, 100.0)
SIGMAS = (0.001, 0.003, 0.008)
NS = (600, 2500, 6500)
REPS = 40
CONSTANT_RT = 2 * 5.51 / 1e4
#: ~~f10_cost_knowledge_and_bounds_2026-10-16~~ — that record stands as the
#: fold's own (addendum 753) and is never overwritten; the CL-284 re-run
#: (addendum 765's build) is its own dated record.
#: ~~f10_cost_knowledge_and_bounds_2026-10-17~~ — the CL-284 build's record
#: (addendum 774), kept; the CL-306 repair's re-run is its own record.
#: ~~f10_cost_knowledge_and_bounds_2026-10-17_cl306~~ — the first CL-306 re-run,
#: RED: plant `clean-emptied` MISSED because `run()` reused the cached live
#: reading under a plant; kept as that finding. The corrected run is _cl306b.
#: ~~_cl306b~~ — the CL-306 repair's record, kept; the CL-311 run (I9 now
#: states the date its bound is as of) is its own record.
ARTIFACT = os.path.join("artifacts", "f10_cost_knowledge_and_bounds_2026-10-17_cl311",
                        "result.json")
PLANTS = ("known-by-ignored", "floor-dropped", "case-collapsed", "kappa-vs-mid",
          "quote-ignored", "future-quote", "clean-emptied")
#: The quote record every derivation in this gate reads: the COMMITTED
#: 2026-09-30 slice of the account's own ledger, so the record is a pure
#: function of tracked bytes (the live E-class ledger holds the same rows).
QUOTE_FIXTURE = os.path.join(REPO, "tests", "fixtures",
                             "ibkr_quote_spreads_us_2026-09-30.jsonl")
cl.QUOTE_LEDGER = QUOTE_FIXTURE
#: (symbol, case, spread) at the registry's v1 window, 2026-09-22 — no quote
#: is known yet, so the two liquid names land on the fallback (Roll is
#: unidentified on both: a sub-bps bounce is below its resolution).
#: ~~("AMD.US", "LIQUID_TICK", 0.16), ("CHRW.US", "LIQUID_TICK", 0.65)~~ struck
#: 2026-10-17 by CL-284 (addendum 765): the one-tick case is removed.
REGISTERED_US = (("AMD.US", "FLOOR_OR_CONSTANT", None), ("CHRW.US", "FLOOR_OR_CONSTANT", None),
                 ("ATEYY.US", "THIN_ROLL", 56.00), ("AIQUY.US", "FLOOR_OR_CONSTANT", None))
#: (symbol, case, spread) at v2's effective date: the quote record is read
#: and the registry's own figures come back, exactly.
REGISTERED_US_V2 = (("AMD.US", "QUOTE_P90", 9.14), ("CHRW.US", "QUOTE_P90", 16.11))


@contextlib.contextmanager
def planted(name):
    saved = (bc.price_window, cl.derive_us_equity, ke.kappa_for_run, cl.quote_record,
             ke.clean_subset)
    try:
        if name == "clean-emptied":
            # CL-306's own defect, replanted: `or 9` reads an exact-touch 0.0 as 9 bps
            ke.clean_subset = lambda rows, **kw: [
                r for r in rows if r.get("informative")
                and abs(float(r.get("first_fill_vs_touch_bps") or 9)) < 0.05
                and float(r.get("snapshot_age_s") or 99) < 2.0]
        elif name == "quote-ignored":
            cl.quote_record = lambda *a, **k: None
        elif name == "future-quote":
            orig_q = saved[3]
            def q(held, day, quote_ledger=None, **kw):
                # the record read with its window closed one day LATER: a run
                # dated on the cell's day is counted
                return orig_q(held, day + timedelta(days=1), quote_ledger, **kw)
            cl.quote_record = q
        if name == "known-by-ignored":
            orig = saved[0]
            def pw(**kw):
                kw.pop("known_by", None)
                return orig(**kw)
            bc.price_window = pw
        elif name == "floor-dropped":
            orig = saved[1]
            def d(symbol, **kw):
                r = orig(symbol, **kw)
                if r is None or r.case != "FLOOR_OR_CONSTANT":
                    return r
                return cl.EquityDerivation(kw["equity_rt"], r.floor, r.case, r.basis,
                                           r.held, r.share_price, r.spread_bps, r.adv_shares)
            cl.derive_us_equity = d
        elif name == "case-collapsed":
            orig = saved[1]
            def d(symbol, **kw):
                r = orig(symbol, **kw)
                if r is None:
                    return r
                rt = max(r.floor, kw["equity_rt"])
                return cl.EquityDerivation(rt, r.floor, "FLOOR_OR_CONSTANT", r.basis,
                                           r.held, r.share_price, None, r.adv_shares)
            cl.derive_us_equity = d
        elif name == "kappa-vs-mid":
            orig = saved[2]
            def k(run, snap, **kw):
                rec = orig(run, snap, **kw)
                if rec.get("informative"):
                    lv = snap["asks"] if run.side == "b" else snap["bids"]
                    ob = snap["bids"] if run.side == "b" else snap["asks"]
                    mid = (float(lv[0][0]) + float(ob[0][0])) / 2
                    vs_mid = abs(run.vwap / mid - 1) * 1e4
                    rec["kappa"] = vs_mid / rec["predicted_beyond_touch_bps"]
                return rec
            ke.kappa_for_run = k
        yield
    finally:
        (bc.price_window, cl.derive_us_equity, ke.kappa_for_run, cl.quote_record,
         ke.clean_subset) = saved


# ───────────────────────────────────────────────────────────── CL-222 / CL-229

def inv_corrections():
    # F118 / CL-421 (sec 46.3 REPAIR, R-F118-1, ledger addendum 939): the world
    # is the registry as KNOWN on its own knowledge date. db4617f9 (F82) put
    # into it the fx crosses' v3 correction, recorded 2026-10-19, after the
    # 2026-10-15 the world asks about, so its restated bars could never read
    # corrected. Only schedules recorded on or before that date enter.
    full, reg = cr.build_default_registry(), cr.CostRegistry()
    for s in full._rows():
        if s.recorded_at <= date(2026, 10, 15):
            reg.register(s)
    days = [date(2026, 9, 1) + timedelta(days=i) for i in range(45)]
    bad, counted, pit_bad, refuted = [], 0, [], 0
    for inst in ("ISUS", "CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX"):
        edge = bc.price_window(instrument_id=inst, venue_id="ibkr",
                               account_class="retail_spot", dates=days,
                               size_usd=10_000.0, registry=reg,
                               known_by=date(2026, 10, 15))
        pit = bc.price_window(instrument_id=inst, venue_id="ibkr",
                              account_class="retail_spot", dates=days,
                              size_usd=10_000.0, registry=reg,
                              known_by=None)          # POINT-IN-TIME, declared
        counted += edge.corrected_bars
        refuted += pit.restated_bars - pit.corrected_bars
        if edge.corrected_bars != edge.restated_bars or edge.restated_bars == 0:
            bad.append((inst, edge.restated_bars, edge.corrected_bars))
        for d, v in edge.per_side_bps_by_date.items():
            want = reg.resolve(instrument_id=inst, venue_id="ibkr",
                               account_class="retail_spot", side="BUY",
                               size_usd=10_000.0, as_of_timestamp=date.fromisoformat(d),
                               known_by=date(2026, 10, 15)).total_bps
            if abs(v - want) > 1e-9:
                bad.append((inst, d, v, want))
        for d, v in pit.per_side_bps_by_date.items():
            dd = date.fromisoformat(d)
            want = reg.resolve(instrument_id=inst, venue_id="ibkr",
                               account_class="retail_spot", side="BUY",
                               size_usd=10_000.0, as_of_timestamp=dd,
                               known_by=dd).total_bps
            if abs(v - want) > 1e-12:
                pit_bad.append((inst, d))
    i1 = (not bad and counted > 0,
          f"{counted} restated bars priced at the corrected figure under known_by "
          f"2026-10-15; mismatches {bad[:3]}")
    i2 = (not pit_bad and refuted > 0,
          f"point-in-time equals known_by == as_of on every bar ({len(pit_bad)} "
          f"differ); {refuted} refuted bars COUNTED on the basis")
    return i1, i2


def _docstring_end(src):
    """Offset just past the module docstring, or 0 where there is none."""
    head = src.lstrip()
    lead = len(src) - len(head)
    for opener in ("r" + Q3, Q3):
        if head.startswith(opener):
            close = src.find(Q3, lead + len(opener))
            return close + 3 if close >= 0 else 0
    return 0


Q3 = '"' * 3


def inv_callers():
    missing = []
    for p in glob.glob(os.path.join(REPO, "scripts", "*.py")):
        src = open(p, encoding="utf-8").read()
        body = _docstring_end(src)
        for m in re.finditer(r"price_window\(", src):
            if m.start() < body:
                continue
            if src[m.start() - 4:m.start()] == "def ":
                continue
            depth, j = 0, m.end() - 1
            while j < len(src):
                depth += {"(": 1, ")": -1}.get(src[j], 0)
                if depth == 0:
                    break
                j += 1
            if "known_by" not in src[m.start():j]:
                missing.append(f"{os.path.basename(p)}:{src[:m.start()].count(chr(10)) + 1}")
    return (not missing, f"every price_window( call in scripts/ passes known_by; "
                         f"missing {missing}")


def inv_strike():
    src = open(os.path.join(REPO, "adaptive_apex", "execution", "cost_registry.py"),
               encoding="utf-8").read()
    unstruck = []
    for m in re.finditer(r"true of its own period", src):
        before = src[:m.start()]
        if before.count("~~") % 2 == 0:
            unstruck.append(before.count("\n") + 1)
    return (not unstruck, f"'true of its own period' outside a struck span at lines "
                          f"{unstruck}")


# ───────────────────────────────────────────────────────────── CL-224

def _unmeasured(sym):
    """CL-1005 (F10, A3, 2026-11-30): a registered name whose 15-minute series
    cannot be read is UNMEASURED, with the file named. Until then the
    invariants read `d.case` / `d.share_price` before any None guard and died
    with an AttributeError. It never reads as a hold."""
    return f"UNMEASURED (no readable 15-minute series, data/cache/{sym.replace('.', '_')}_15m.csv)"


def inv_calibration():
    """I5. The v1 legs read through `calibration_pins` (F10 / CL-1006, R-CL1006-1
    part (C+S), PROVISIONAL): each registered v1 figure AND each observed
    vintage of the same window, so a moved vintage reads STATE with its
    digests or its recorded move named, while the rule stays under test on
    the observed bytes (a rule move there reads FAIL). Until 2026-12-01 a
    moved vintage read FAIL, the same verdict as a rule move. STATE is never
    a hold: the invariant reads False with its what beginning "STATE"."""
    out, ok = [], True
    reg = cr.build_default_registry()
    words = []
    for p in pins.PINS:
        if (p.symbol, p.case, p.spread) not in REGISTERED_US and p.source == "registry v1":
            ok = False                     # the record and the gate's own table disagree
            out.append(f"{p.symbol}@v1 pin {(p.case, p.spread)} is not in REGISTERED_US")
        d = cl.derive_us_equity(p.symbol, as_of=p.as_of, equity_rt=CONSTANT_RT)
        word, what = pins.read_leg(p, d, pins.window_fingerprint(p.symbol, p.as_of))
        words.append(word)
        out.append(what)
    pinned = {(p.symbol, p.case, p.spread) for p in pins.PINS if p.source == "registry v1"}
    for row in REGISTERED_US:
        if row not in pinned:      # a registered figure with no pin is read by nothing
            ok = False
            out.append(f"{row[0]}@v1 {row[1:]} has no pin in calibration_pins.REGISTERED_V1")
    v1 = pins.verdict(words)
    ok &= v1 == pins.PASS
    v2_day = cr.US_EQUITY_QUOTE_EFFECTIVE
    for sym, case, spread in REGISTERED_US_V2:
        d = cl.derive_us_equity(sym, as_of=v2_day, equity_rt=CONSTANT_RT)
        if d is None:
            ok = False
            out.append(f"{sym}@v2 {_unmeasured(sym)}")
            continue
        got = (d.case, round(d.spread_bps, 2) if d and d.spread_bps is not None else None)
        hit = d is not None and d.case == case and abs(d.spread_bps - spread) <= 0.01
        if hit:
            allin = sum(reg.resolve(instrument_id=sym, venue_id="ibkr",
                                    account_class="retail_spot", side=s,
                                    size_usd=cl.CREATION_NOTIONAL_USD,
                                    as_of_timestamp=v2_day, share_price_usd=d.share_price
                                    ).total_bps for s in ("BUY", "SELL_TO_CLOSE"))
            hit = abs(d.round_trip * 1e4 - allin) <= 1e-6
            got = got + (round(d.round_trip * 1e4, 4), round(allin, 4))
        ok &= hit
        out.append(f"{sym}@v2 {got}{'' if hit else ' MISS want ' + case + str(spread)}")
    # STATE only where v1 alone is STATE and everything else holds; any FAIL reads plainly
    lead = "STATE (a calibration vintage moved; not a rule failure): " if (
        v1 == pins.STATE and all("MISS" not in o and "UNMEASURED" not in o and "no pin" not in o
                                  and "not in REGISTERED_US" not in o for o in out)) else ""
    return ok, lead + "; ".join(out)


def inv_liquid_retired(cache):
    """I10 (CL-284). The before/after table is cached so the record carries
    it once; the causal and minimum-sample halves use planted ledgers."""
    import tempfile
    table, bad_case, below = [], [], []
    for p in sorted(glob.glob(os.path.join(REPO, "data", "cache", "*_US_15m.csv"))):
        sym = os.path.basename(p)[:-len("_15m.csv")].replace("_", ".")
        d = cl.derive_us_equity(sym, as_of=AS_OF, equity_rt=CONSTANT_RT)
        if d is None:
            continue
        if d.case == "LIQUID_TICK" or d.case not in (
                f"QUOTE_{cr.US_EQUITY_QUOTE_STATISTIC.upper()}", "THIN_ROLL",
                "FLOOR_OR_CONSTANT"):
            bad_case.append((sym, d.case))
        if d.adv_shares is not None and d.adv_shares >= cl.LIQUID_ADV_SHARES:
            if d.round_trip < d.floor - 1e-12:
                below.append(sym)
            table.append({"symbol": sym, "adv_shares": d.adv_shares,
                          "before_liquid_tick_bps": round(d.floor * 1e4, 3),
                          "after_bps": round(d.round_trip * 1e4, 3), "after_case": d.case,
                          "quote_n": d.quote_n})
    cache.setdefault("liquid_before_after", table)
    # causal: a ledger whose only run is dated ON the cell's day is not read;
    # one dated the day before, with MIN_QUOTE_SAMPLES samples, is
    rows = [json.loads(l) for l in open(QUOTE_FIXTURE, encoding="utf-8") if l.strip()]
    amd = [r for r in rows if r.get("symbol") == "AMD.US"]
    def ledger(run_on, keep_series=None):
        f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
        for r in amd:
            r2 = dict(r, run_on=run_on, symbol="PLANT.US")
            if keep_series is not None:
                r2["series"] = r2.get("series", [])[:keep_series]
            f.write(json.dumps(r2) + "\n")
        f.close()
        return f.name
    same_day = cl.quote_record("PLANT.US", AS_OF, ledger(AS_OF.isoformat()))
    day_before = cl.quote_record("PLANT.US", AS_OF, ledger((AS_OF - timedelta(days=1)).isoformat()))
    few = cl.quote_record("PLANT.US", AS_OF,
                          ledger((AS_OF - timedelta(days=1)).isoformat(), keep_series=1))
    causal = same_day is None and day_before is not None and day_before.n == 17
    min_n = few is None
    ok = not bad_case and not below and len(table) > 0 and causal and min_n
    moved = sum(1 for t in table if abs(t["after_bps"] - t["before_liquid_tick_bps"]) > 1e-9)
    cases = {}
    for t in table:
        cases[t["after_case"]] = cases.get(t["after_case"], 0) + 1
    return ok, (f"{len(table)} cached US names with ADV >= 1M (the old liquid branch): "
                f"{moved} charged differently now, cases {cases}; LIQUID_TICK or unknown case on "
                f"{bad_case[:5]}; below floor on {below[:5]}; causal {causal} "
                f"(same-day run read: {same_day is not None}; day-before n = "
                f"{day_before.n if day_before else None}); min-sample refusal {min_n}")


def inv_floor():
    reg = cr.build_default_registry()
    below, n = [], 0
    for p in sorted(glob.glob(os.path.join(REPO, "data", "cache", "*_US_15m.csv"))):
        sym = os.path.basename(p)[:-len("_15m.csv")].replace("_", ".")
        d = cl.derive_us_equity(sym, as_of=AS_OF, equity_rt=CONSTANT_RT)
        if d is None:
            continue
        n += 1
        if d.round_trip < d.floor - 1e-12:
            below.append(sym)
    over, unmeasured = [], []
    reg_day = cr.US_EQUITY_TIERED_RECORDED          # the registry's own derivation day
    for sym, _c, _s in REGISTERED_US:
        d = cl.derive_us_equity(sym, as_of=reg_day, equity_rt=CONSTANT_RT)
        if d is None:                               # CL-1005: named, never an AttributeError
            unmeasured.append(f"{sym} {_unmeasured(sym)}")
            continue
        allin = sum(reg.resolve(instrument_id=sym, venue_id="ibkr",
                                account_class="retail_spot", side=s,
                                size_usd=cl.CREATION_NOTIONAL_USD, as_of_timestamp=reg_day,
                                share_price_usd=d.share_price).total_bps
                    for s in ("BUY", "SELL_TO_CLOSE"))
        # The registry WRITES its one-tick spreads to two decimals (AMD 0.01 /
        # 615.52 = 0.1625 written 0.16), so an exact one-tick floor can sit up
        # to 0.01 bps above it. Corrected 2026-10-16 after the first run read
        # 0.003 / 0.005 bps over: the invariant compared an exact bound with a
        # rounded figure. The tolerance is the registry's stated precision.
        if d.floor * 1e4 > allin + 0.01:
            over.append((sym, round(d.floor * 1e4, 3), round(allin, 3)))
    return (not below and not over and not unmeasured and n > 0,
            f"{n} US names: charge below floor on {below[:5]}; floor above the "
            f"registry's all-in on {over}" + (f"; {'; '.join(unmeasured)}" if unmeasured else ""))


def _planted_closes(rng, s_bps, sigma, n, px=50.0):
    mid, out = px, []
    for _ in range(n):
        mid *= math.exp(rng.gauss(0.0, sigma))
        out.append(mid * (1 + (s_bps / 2e4) * (1 if rng.random() < 0.5 else -1)))
    return out


def equity_mc(seeds):
    day = AS_OF
    comm = cl._us_tiered_round_trip_bps("PLANT.US", day, cl.CREATION_NOTIONAL_USD,
                                        50.0, 0.0)
    tick = cl.us_tick_usd(50.0) / 50.0 * 1e4
    floor = cl._us_tiered_round_trip_bps("PLANT.US", day, cl.CREATION_NOTIONAL_USD,
                                         50.0, tick)
    worlds, ratios = [], []
    nocover = [0, 0]
    for s in SPREADS:
        for sg in SIGMAS:
            for n in NS:
                perm_r = perm_c = perm_d1 = 0
                err_r, err_c = [], []
                cells = 0
                for sd in seeds:
                    rng = random.Random(sd * 1_000_003 + int(s * 10) * 7919
                                        + int(sg * 1e5) * 104729 + n)
                    for _ in range(REPS):
                        cls = _planted_closes(rng, s, sg, n)
                        ident = roll_identification(cls)
                        if ident.identified:
                            hi = (float(ident.spread_bps)
                                  + cl.ROLL_UPPER_Z * float(ident.spread_se_bps or 0.0))
                            rt = max(cl._us_tiered_round_trip_bps(
                                "PLANT.US", day, cl.CREATION_NOTIONAL_USD, 50.0,
                                hi), floor)
                            rt1 = max(cl._us_tiered_round_trip_bps(
                                "PLANT.US", day, cl.CREATION_NOTIONAL_USD, 50.0,
                                float(ident.spread_bps)), floor)
                            ratios.append(ident.spread_bps / s)
                            if ident.se_covers is False:
                                nocover[0] += 1
                                nocover[1] += hi < s
                        else:
                            rt = rt1 = max(floor, CONSTANT_RT * 1e4)
                        truth = comm + s
                        cells += 1
                        perm_d1 += rt1 < truth - 1e-9
                        perm_r += rt < truth - 1e-9
                        perm_c += CONSTANT_RT * 1e4 < truth - 1e-9
                        err_r.append(abs(math.log(rt / truth)))
                        err_c.append(abs(math.log(CONSTANT_RT * 1e4 / truth)))
                worlds.append({"s": s, "sigma": sg, "n": n, "cells": cells,
                               "permissive_rule": perm_r / cells,
                               "permissive_design1_point": perm_d1 / cells,
                               "permissive_constant": perm_c / cells,
                               "abslog_rule": statistics.median(err_r),
                               "abslog_constant": statistics.median(err_c)})
    thin = [w for w in worlds if w["s"] >= 15]
    pr = sum(w["permissive_rule"] * w["cells"] for w in thin) / sum(w["cells"] for w in thin)
    pc = sum(w["permissive_constant"] * w["cells"] for w in thin) / sum(w["cells"] for w in thin)
    worst = max(w["permissive_rule"] - w["permissive_constant"] for w in worlds)
    worst1 = max(w["permissive_design1_point"] - w["permissive_constant"] for w in worlds)
    adopt = pr < pc and worst <= 0.02
    return {"criterion": CRITERION,
            "criterion_sha1": hashlib.sha1(CRITERION.encode()).hexdigest()[:12],
            "thin_permissive_rule": round(pr, 4), "thin_permissive_constant": round(pc, 4),
            "worst_excess_permissive": round(worst, 4),
            "identified_roll_over_truth_median": (round(statistics.median(ratios), 3)
                                                  if ratios else None),
            "identified_cells": len(ratios),
            "design1_point_worst_excess": round(worst1, 4),
            "design1_point_decision": "REJECT" if worst1 > 0.02 else "ADOPT",
            "designs_tried": 2,
            "se_not_covering_cells": nocover[0],
            "se_not_covering_bound_below_truth": nocover[1],
            "decision": "ADOPT" if adopt else "REJECT", "worlds": worlds}


# ───────────────────────────────────────────────────────────── CL-223

def _planted_kappa(rng, hidden):
    """A book with levels of known displayed size; a taker sweep whose fills
    find `hidden` extra size per level (icebergs). The realised walk is then
    smaller than the visible walk by construction."""
    rows = []
    for k in range(60):
        touch = 100.0
        asks = [(touch + 0.01 * i, 1.0) for i in range(30)]
        bids = [(touch - 0.01 - 0.01 * i, 1.0) for i in range(30)]
        snap = {"asks": asks, "bids": bids, "ts_venue": 1000.0 + k}
        want = rng.uniform(2.5, 8.0)            # units: walks 2-8 visible levels
        fills, left, tid = [], want, 10 * k
        for px, sz in asks:
            avail = sz * (1.0 + hidden / (1.0 - hidden)) if hidden < 1 else 1e9
            take = min(avail, left)
            fills.append(ke.Fill(px, take, 1000.5 + k, "b", "m", tid))
            tid += 1
            left -= take
            if left <= 1e-12:
                break
        run = ke.group_runs(fills)[0]
        rows.append(ke.kappa_for_run(run, snap))
    ks = [r["kappa"] for r in rows if r.get("informative")]
    return statistics.median(ks) if ks else None


def inv_kappa_recovered(seed):
    rng = random.Random(seed)
    got = {h: _planted_kappa(rng, h) for h in (0.0, 0.3, 0.6)}
    # With hidden fraction h, each level holds 1/(1-h) units, so the same
    # order walks (1-h) as many levels: kappa ~ (1-h) at the walk's scale.
    ok = all(v is not None for v in got.values()) and abs(got[0.0] - 1.0) <= 0.1 \
        and got[0.3] < got[0.0] and got[0.6] < got[0.3] \
        and abs(got[0.6] - 0.4) <= 0.15
    return ok, "planted hidden 0 / 0.3 / 0.6 -> kappa median " + " / ".join(
        f"{got[h]:.3f}" if got[h] is not None else "None" for h in (0.0, 0.3, 0.6))


def kappa_live(seed):
    rows = ke.read_store(os.path.join(REPO, ke.KAPPA_STORE))
    # ~~abs(float(r.get("first_fill_vs_touch_bps") or 9)) < 0.05~~ struck
    # 2026-10-17 (CL-306): `or 9` turned an exact-touch 0.0 into 9 bps. The
    # subset is the estimator's own, never restated here.
    clean = ke.clean_subset(rows)
    s_all = ke.summarise(rows, seed=seed) if rows else None
    s_clean = ke.summarise(clean, seed=seed) if clean else None
    return {"store_rows": len(rows), "clean_rows": len(clean),
            "pooled": s_all and s_all["__pooled__"],
            "clean": s_clean and s_clean["__pooled__"],
            "newest_run_on": ke.newest_run_on(rows),        # CL-311: the figure's date
            "pairs": ke.pair_floors(rows, seed=seed),       # CL-433: per pair
            "hidden_evidence_runs": sum(1 for r in rows if r.get("hidden_evidence"))}


def inv_kappa_decision(live):
    c = live.get("clean") or {}
    lo = c.get("kappa_lower95")
    n = c.get("informative") or 0
    if lo is None:
        # CL-306: a subset too small to bound is UNMEASURED, and an invariant
        # that reads "the rule stands on the bound" cannot hold on no bound.
        return (False,
                f"UNMEASURED: clean subset n {n} < {ke.MIN_INFORMATIVE}, no bound - "
                f"the touch charge stands only by R-CL216-3's DEFAULT, not on a "
                f"measurement (clean rule: |first fill - touch| < "
                f"{ke.CLEAN_TOUCH_TOL_BPS} bps, snapshot < {ke.CLEAN_MAX_AGE_S} s)")
    # RE-POINTED 2026-10-28 (R-F118-2's route, addendum 936) to ledger
    # addendum 965 and its dated note of 2026-10-28: per instrument.
    ruled = {"BTC-USD": "P3", "ETH-USD": "P3", "SOL-USD": "P1"}
    pairs = live.get("pairs") or {}
    unbounded = sorted(k for k in ruled if (pairs.get(k) or {}).get("lower95") is None)
    wrong = sorted(k for k, d in ruled.items()
                   if ke.walk_decision(k)["design"] != d)
    return (live["store_rows"] > 0 and n >= ke.MIN_INFORMATIVE
            and not unbounded and not wrong,
            f"clean-subset kappa (|first fill - touch| < {ke.CLEAN_TOUCH_TOL_BPS} bps, "
            f"snapshot < {ke.CLEAN_MAX_AGE_S} s): pooled n {n}, median "
            f"{round(float(c.get('kappa_median')), 4)}, lower95 {round(float(lo), 4)}; "
            "per pair (addendum 965): " + "; ".join(
                f"{k} lower95 {round(float(pairs[k]['lower95']), 4)} n {pairs[k]['n']} "
                f"-> charged {ke.walk_decision(k)['design']} (ruled {d})"
                for k, d in sorted(ruled.items()) if k not in unbounded)
            + (f"; NO BOUND for {unbounded}" if unbounded else "")
            + (f"; CHARGED OTHER THAN RULED: {wrong}" if wrong else "")
            + f". AS OF run day {live.get('newest_run_on')} (the standing loop "
            f"`kappa_collector` appends a run a day since CL-311). Store "
            f"informative n {(live.get('pooled') or {}).get('informative')}; "
            f"hidden-size runs {live['hidden_evidence_runs']}")


def run(plant, seeds, cache):
    with planted(plant):
        i1, i2 = inv_corrections()
        res = {"I1_edge_knows_correction": i1, "I2_point_in_time_kept": i2,
               "I3_callers_pass_knowledge": inv_callers(),
               "I4_no_unstruck_contradiction": inv_strike(),
               "I5_equity_calibrated": inv_calibration(),
               "I6_floor_is_a_bound": inv_floor(),
               "I8_kappa_recovered": inv_kappa_recovered(seeds[0]),
               "I10_liquid_tick_retired": inv_liquid_retired(
                   cache if plant is None else {})}
        # Under a plant the live reading is RE-READ, INSIDE the plant: the
        # first CL-306 re-run read it outside this block (plant restored) and
        # from a cache shared across plants, and read `clean-emptied` as
        # MISSED - the harness, not the invariant (record _cl306, kept).
        live = (kappa_live(seeds[0]) if plant
                else cache.setdefault("kappa", kappa_live(seeds[0])))
    mc = cache.setdefault("mc", equity_mc(seeds))
    res["I7_equity_rule_mc"] = (mc["decision"] == "ADOPT",
                                f"thin permissive {mc['thin_permissive_rule']} vs constant "
                                f"{mc['thin_permissive_constant']}; worst excess "
                                f"{mc['worst_excess_permissive']}; -> {mc['decision']}")
    res["I9_kappa_decision"] = inv_kappa_decision(live)
    return res, mc, live


def main():
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--record", default=None)
    args = ap.parse_args()
    seeds = SEEDS + ((args.seed,) if args.seed is not None else ())
    print(f"criterion sha1 {hashlib.sha1(CRITERION.encode()).hexdigest()[:12]} (fixed before any world)")
    cache = {}
    chosen = [p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))]
    if chosen:
        res, _mc, _l = run(chosen[0], seeds, cache)
        red = [k for k, (ok, _w) in res.items() if not ok]
        print(f"PLANT {chosen[0]}: " + ("RED (plant seen) " + str(red) if red
                                        else "GREEN — PLANT MISSED"))
        return 1 if red else 0
    res, mc, live = run(None, seeds, cache)
    plants = {}
    if args.all_plants:
        for p in PLANTS:
            pr, _m, _l = run(p, seeds, cache)
            plants[p] = sorted(k for k, (ok, _w) in pr.items() if not ok)
    green = all(ok for ok, _w in res.values())
    plants_ok = all(plants.values()) if plants else True
    record = {"gate": "mc_f10_cost_knowledge_and_bounds", "as_of": AS_OF.isoformat(),
              "seeds": list(seeds),
              "invariants": {k: {"holds": ok, "what": w} for k, (ok, w) in sorted(res.items())},
              "equity_mc": {k: v for k, v in mc.items() if k != "worlds"},
              "equity_worlds": mc["worlds"], "kappa_live": live, "plants": plants,
              "liquid_before_after": cache.get("liquid_before_after", []),
              "quote_record": os.path.relpath(QUOTE_FIXTURE, REPO).replace(os.sep, "/")}
    text = json.dumps(record, indent=1, sort_keys=True, default=str)
    digest = hashlib.sha1(text.encode()).hexdigest()[:12]
    for k, (ok, w) in sorted(res.items()):
        print(f"  {'OK  ' if ok else 'FAIL'} {k}: {w}")
    print("  equity MC:", json.dumps({k: v for k, v in mc.items() if k != "worlds"}))
    for p, red in plants.items():
        print(f"  PLANT {p:18s} {'RED (plant seen) ' + str(red) if red else 'GREEN — PLANT MISSED'}")
    out = gate_report.write_record(text, args.record or ARTIFACT) if (
        args.seed is None and args.all_plants) else None
    held = sum(ok for ok, _w in res.values())
    verdict = "GREEN" if green and plants_ok else "RED"
    print(f"{verdict}: {held} of {len(res)} invariants hold; "
          + (f"{sum(bool(v) for v in plants.values())} of {len(plants)} plants RED "
             f"with {len(plants)} of {len(PLANTS)} plants actually RUN"
             if plants else "plants not run (use --all-plants)")
          + f"; sha1 {digest}" + (f"; record {out}" if out else ""))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
