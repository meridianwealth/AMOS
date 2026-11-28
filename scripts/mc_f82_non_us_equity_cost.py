r"""MC gate for F82 `NON-US-EQUITY-COST`, row CL-282 (research note
`research/R-F82-non-us-equity-cost.md`).

WHAT IT CHECKS
==============
J1 FLOOR_IS_A_BOUND       in every planted world the derivation's floor is at
                          or below the world's true round trip (commission at
                          the TRUE exchange rate, every-trade levies, the
                          conditional taxes that apply in that world, an
                          unknown non-negative exchange fee, the true spread).
J2 RULE_MC                the pre-registered Monte Carlo below ADOPTS the rule.
J3 TAXES_INCLUDED         on every exchange the fee table carries, the charge
                          exceeds the floor by at least the exchange's
                          conditional taxes (both legs where they fall on both).
J4 MINIMUM_ARITHMETIC     at USD 200, where every minimum binds, the charged
                          commission equals the minimum converted at the
                          derivation's own exchange rate, recomputed here.
J5 CAUSAL                 closes dated on or after the cell's day move nothing:
                          a planted heavy bounce after the day leaves the
                          charge unchanged.
J6 LIVE_AT_OR_ABOVE_FLOOR on every non-US equity in the creation universe the
                          loop's call (`kind_interim` with both opt-ins) charges
                          at or above the derivation's floor; the before (the
                          constant) is recorded per name with the count that
                          sat BELOW its floor.
J7 OPT_IN                 the default contract and `derive_us` alone keep the
                          declared constant for a non-US name; both opt-ins
                          derive it; the creation loop passes `derive_non_us`
                          at both of its `kind_interim` calls.
J8 BOUND_CHARGED          on a planted 80 bps bounce the charge is the fees plus
                          Roll's one-sided 99% UPPER bound, recomputed from the
                          estimator itself, never the point.

THE GATE'S OWN CHECKS, CORRECTED BY RUNNING THEM (2026-10-19, before landing):
the first all-plants run missed two plants. J3 read its expected taxes from
the table the taxes-dropped plant had emptied (the check moved with the
defect), so the expectation now comes from a snapshot taken before any plant;
and no invariant could see the point-not-bound plant once design 2 floored
THIN_ROLL at the constant, so J8 was added. The future-read plant first moved
the window's START as well and so read nothing at all; it now drops only the
END.

THE MONTE CARLO, AND ITS RULE, FIXED BEFORE IT WAS RUN
======================================================
Worlds: per exchange in HK / TO / TSE / KO / LSE / PA / AU (one of each fee
shape: levies, per-share, rate-only, sell tax, buy tax, buy tax on a large
cap, a binding-prone minimum), a planted 15-minute mid (Gaussian steps,
per-bar vol 0.10% / 0.30% / 0.80%) observed with a half-spread bounce of
random sign, true spread s in 2 / 5 / 15 / 40 / 100 bps, n in 600 / 2,500 /
6,500 bars, price 50 in the listing currency; the TRUE exchange rate is the
derivation's own times U(0.85, 1.15); each conditional tax APPLIES with
probability 1/2; an unknown exchange fee U(0, 2) bps a side. The constant is
11.02 bps. RULE (CL-224's, unchanged): adopt iff (a) pooled over the THIN
worlds (s >= 15) the derivation is permissive (charge < truth) on FEWER cells
than the constant, and (b) in EVERY world the derivation is never more
permissive than the constant by more than 2 percentage points.

DESIGNS, COUNTED: design 1 charged THIN_ROLL as fees + the 99% bound alone
(CL-224's US form) and the rule REJECTED it: clause (a) held (thin permissive
1,171 derived against 4,536 constant) and clause (b) failed on 4 of 945 worlds,
all Canada at s = 5 bps and per-bar vol 0.10% (worst excess 0.625) - the
per-share fee is ~3 bps a round trip, so an identified small spread left the
charge under the world's unmodelled exchange fee where the constant was not.
Design 2 floors THIN_ROLL at the declared constant. Its confirmation runs on
a FRESH seed (`CONFIRM_SEED`) the redesign never saw.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import hashlib
import json
import math
import os
import random
import re
import sys
import tempfile
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution import cost_registry as cr  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import cell_cost as cl  # noqa: E402

#: The as-built derivation, held before any plant: J6 reads each name's FLOOR
#: from it, so a plant on the loop's call cannot also hide the floor.
_DERIVE = cl.derive_non_us_equity

#: The fee table as built, snapshotted before any plant: J3 and J4 read their
#: EXPECTED taxes from here, never from the table a plant may have changed (a
#: check that reads its expectation from the thing under test moves with it).
_TABLE = dict(cr.NON_US_EQUITY_TIERED)
#: The window reader as built: J8 recomputes the bound from the SAME bytes the
#: derivation reads (the CSV at eight decimals), never from the raw floats.
_READ = cl._read_window

R24 = {
    "red": ["--plant-floor-with-conditional: the floor carries the conditional taxes -> J1",
            "--plant-taxes-dropped: every conditional tax is left out of the charge -> J3, J2",
            "--plant-point-not-bound: Roll's point is charged, not its 99% upper bound -> J8",
            "--plant-future-read: the window reads closes on and after the cell's day -> J5",
            "--plant-constant: the loop's call keeps the declared constant -> J6, J7"],
    "green": ["the as-built code over the same caches and worlds: 8 of 8 invariants hold"],
    "same_path": "each plant changes the SAME module state the healthy run reads, on the same inputs",
    "seeds": {"fixed": [20261019, 7, 11], "confirm": 4242, "fresh": "--seed <the run day>"},
}

CRITERION = (
    "adopt iff (a) pooled over thin worlds (s>=15) the derivation is permissive on "
    "fewer cells than the 11.02 constant AND (b) in every world it is never more "
    "permissive than the constant by more than 2 percentage points")
AS_OF = date(2026, 10, 19)
SEEDS = (20261019, 7, 11)
#: Design 2's confirmation seed: fresh, and not date-spelled, so it cannot
#: collide with a run day's `--seed`.
CONFIRM_SEED = 4242
EXCHANGES = ("HK", "TO", "TSE", "KO", "LSE", "PA", "AU")
SPREADS = (2.0, 5.0, 15.0, 40.0, 100.0)
SIGMAS = (0.001, 0.003, 0.008)
NS = (600, 2500, 6500)
REPS = 8
PRICE = 50.0
CONSTANT_RT = 2 * 5.51 / 1e4
NOTIONAL = cl.CREATION_NOTIONAL_USD
ARTIFACT = os.path.join("artifacts", "f82_non_us_equity_cost_2026-10-19", "gate_result.json")
PLANTS = ("floor-with-conditional", "taxes-dropped", "point-not-bound", "future-read", "constant")


@contextlib.contextmanager
def planted(name):
    """Apply one plant to the module state the healthy run reads."""
    saved = (dict(cr.NON_US_EQUITY_TIERED), cl.ROLL_UPPER_Z, cl._read_window,
             cl.derive_non_us_equity)
    orig_derive = cl.derive_non_us_equity
    try:
        if name == "taxes-dropped":
            for k, f in list(cr.NON_US_EQUITY_TIERED.items()):
                cr.NON_US_EQUITY_TIERED[k] = dataclasses.replace(f, conditional=())
        elif name == "point-not-bound":
            cl.ROLL_UPPER_Z = 0.0
        elif name == "future-read":
            import csv as _csv

            def read_all(path, day, column):
                # the window's START kept, its END (the cell's day) dropped
                if not os.path.exists(path):
                    return []
                lo = (day - timedelta(days=cl.DERIVE_WINDOW_DAYS)).isoformat()
                out = []
                with open(path, encoding="utf-8") as fh:
                    for r in _csv.DictReader(fh):
                        if str(r.get("date") or "")[:10] >= lo:
                            try:
                                out.append(float(r[column]))
                            except (KeyError, TypeError, ValueError):
                                continue
                return out
            cl._read_window = read_all
        elif name == "constant":
            cl.derive_non_us_equity = lambda *a, **k: None
        elif name == "floor-with-conditional":
            def with_cond(symbol, **kw):
                d = orig_derive(symbol, **kw)
                if d is None:
                    return d
                f = cr.NON_US_EQUITY_TIERED[cl.non_us_exchange(symbol)]
                cond = sum((2.0 if side == "BOTH" else 1.0) * bps
                           for _n, bps, side, _c in f.conditional)
                return dataclasses.replace(d, floor=d.floor + cond / 1e4)
            cl.derive_non_us_equity = with_cond
        yield
    finally:
        cr.NON_US_EQUITY_TIERED.clear()
        cr.NON_US_EQUITY_TIERED.update(saved[0])
        cl.ROLL_UPPER_Z, cl._read_window, cl.derive_non_us_equity = saved[1:]


def _write_series(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v:.8f}\n")


def _bars(rng, n, sigma, s_bps, end):
    """n 15-minute observations ending the day before `end`: a Gaussian-step
    mid observed with a half-spread bounce of random sign (Roll's model)."""
    t0 = end - timedelta(minutes=15 * (n + 1))
    m, out = PRICE, []
    for i in range(n):
        m *= math.exp(rng.gauss(0.0, sigma))
        q = 1.0 if rng.random() < 0.5 else -1.0
        out.append(((t0 + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"),
                    m * (1.0 + q * s_bps / 2e4)))
    return out


def _seed_fx(tmp):
    """The derivation's own exchange rates, copied from the live cache as one
    row dated the day before AS_OF, so a planted world reads the same rate."""
    day = AS_OF - timedelta(days=1)
    for ccy, (sym, _inv) in cl._FX_PER_USD_SERIES.items():
        xs = cl._read_window(cl._cache_file(sym, "daily"), AS_OF, "value")
        if xs:
            _write_series(cl._cache_file(sym, "daily", tmp), [(day.isoformat(), xs[-1])])


def _truth(f, rng, s_bps, per_usd):
    fx_true = per_usd * rng.uniform(0.85, 1.15) if per_usd else None
    comm = float(f.rate_bps)
    if f.per_share_local:
        ps = f.per_share_local / PRICE * 1e4
        comm = max(comm, min(ps, f.max_frac * 1e4) if f.max_frac else ps)
    if f.min_local and fx_true:
        comm = max(comm, f.min_local / (NOTIONAL * fx_true) * 1e4)
    cond = sum((2.0 if side == "BOTH" else 1.0) * bps
               for _n, bps, side, _c in f.conditional if rng.random() < 0.5)
    e = rng.uniform(0.0, 2.0)
    return 2.0 * comm + 2.0 * f.levies_bps_side + cond + 2.0 * e + s_bps


def monte_carlo(seeds):
    worlds, floor_breaks = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        _seed_fx(tmp)
        for seed in seeds:
            for ex in EXCHANGES:
                f = cr.NON_US_EQUITY_TIERED[ex]
                per_usd, _b = cl._local_per_usd(f.currency, AS_OF, tmp)
                sym = f"PLNT{ex}.{ex}"
                for s in SPREADS:
                    for sg in SIGMAS:
                        for n in NS:
                            rng = random.Random(f"{seed}|{ex}|{s}|{sg}|{n}")
                            perm_d = perm_c = 0
                            for _r in range(REPS):
                                _write_series(cl._cache_file(sym, "15m", tmp),
                                              _bars(rng, n, sg, s, AS_OF))
                                d = cl.derive_non_us_equity(
                                    sym, as_of=AS_OF, equity_rt=CONSTANT_RT,
                                    share_price_local=PRICE, cache_dir=tmp)
                                truth = _truth(f, rng, s, per_usd)
                                # no derivation (the constant plant): the loop
                                # charges the constant, and there is no floor
                                charge = CONSTANT_RT if d is None else d.round_trip
                                if d is not None:
                                    floor_breaks += d.floor * 1e4 > truth + 1e-9
                                perm_d += charge * 1e4 < truth
                                perm_c += CONSTANT_RT * 1e4 < truth
                            worlds.append({"seed": seed, "exchange": ex, "s": s, "sigma": sg,
                                           "n": n, "permissive_derived": perm_d,
                                           "permissive_constant": perm_c, "reps": REPS})
    thin = [w for w in worlds if w["s"] >= 15]
    a_d = sum(w["permissive_derived"] for w in thin)
    a_c = sum(w["permissive_constant"] for w in thin)
    worst = max((w["permissive_derived"] - w["permissive_constant"]) / w["reps"]
                for w in worlds)
    return {"worlds": worlds, "floor_breaks": floor_breaks,
            "thin_permissive_derived": a_d, "thin_permissive_constant": a_c,
            "worst_excess_share": round(worst, 6),
            "adopt": a_d < a_c and worst <= 0.02}


def inv_taxes():
    bad = []
    for ex, f in cr.NON_US_EQUITY_TIERED.items():
        d = cl.derive_non_us_equity(f"NOCACHE.{ex}", as_of=AS_OF, equity_rt=0.0,
                                    share_price_local=PRICE)
        need = sum((2.0 if side == "BOTH" else 1.0) * bps
                   for _n, bps, side, _c in _TABLE[ex].conditional)
        if d is None or (d.round_trip - d.floor) * 1e4 < need - 1e-9:
            bad.append(ex)
    return not bad, f"charge - floor >= conditional taxes on {len(cr.NON_US_EQUITY_TIERED) - len(bad)} of {len(cr.NON_US_EQUITY_TIERED)} exchanges; short: {bad}"


def inv_minimum():
    bad = []
    for ex, f in cr.NON_US_EQUITY_TIERED.items():
        if f.per_share_local or not f.min_local:
            continue
        per_usd, _b = cl._local_per_usd(f.currency, AS_OF)
        if per_usd is None:
            bad.append(f"{ex}: no rate")
            continue
        d = cl.derive_non_us_equity(f"NOCACHE.{ex}", as_of=AS_OF, equity_rt=0.0,
                                    share_price_local=PRICE, notional_usd=200.0)
        if d is None:
            bad.append(f"{ex}: not derived")
            continue
        mb = f.min_local / (200.0 * per_usd) * 1e4
        cond = sum((2.0 if side == "BOTH" else 1.0) * bps
                   for _n, bps, side, _c in _TABLE[ex].conditional)
        want = 2.0 * max(f.rate_bps, mb) + 2.0 * f.levies_bps_side + cond
        # F93 / CL-330 (2026-10-26): `CHARGE_FX_CONVERSION` is retired; the
        # derivation is a FEE figure and never adds the conversion, which is
        # charged once per cell by `cell_cost.conversion_for_cell`.
        if abs(d.round_trip * 1e4 - max(want, 0.0)) > 1e-6:
            bad.append(f"{ex}: {d.round_trip * 1e4:.4f} vs {want:.4f}")
    return not bad, f"the minimum's arithmetic at USD 200 reproduces on every rate exchange; off: {bad}"


def inv_causal(seed):
    rng = random.Random(f"{seed}|causal")
    with tempfile.TemporaryDirectory() as tmp:
        _seed_fx(tmp)
        sym = "PLNTC.HK"
        past = _bars(rng, 3000, 0.001, 0.5, AS_OF)
        _write_series(cl._cache_file(sym, "15m", tmp), past)
        a = cl.derive_non_us_equity(sym, as_of=AS_OF, equity_rt=CONSTANT_RT, cache_dir=tmp)
        fut = [((AS_OF + timedelta(minutes=15 * i)).strftime("%Y-%m-%d %H:%M"),
                PRICE * (1.0 + (0.01 if i % 2 else -0.01))) for i in range(3000)]
        _write_series(cl._cache_file(sym, "15m", tmp), past + fut)
        b = cl.derive_non_us_equity(sym, as_of=AS_OF, equity_rt=CONSTANT_RT, cache_dir=tmp)
    if a is None or b is None:
        return False, "not derived (no derivation to compare)"
    ok = abs(a.round_trip - b.round_trip) < 1e-12 and a.case == b.case
    return ok, f"a planted 200 bps bounce after the day: {a.case} {a.round_trip * 1e4:.2f} -> {b.case} {b.round_trip * 1e4:.2f}"


def inv_bound(seed):
    """On a planted 80 bps bounce (HK, vol 0.10%, 3,000 bars) Roll is identified
    and the charge is the fees plus the one-sided 99% UPPER bound, recomputed
    here from `roll_identification` itself - never the point."""
    from adaptive_apex.execution.spread_estimate import roll_identification
    rng = random.Random(f"{seed}|bound")
    with tempfile.TemporaryDirectory() as tmp:
        _seed_fx(tmp)
        sym = "PLNTB.HK"
        rows = _bars(rng, 3000, 0.001, 80.0, AS_OF)
        _write_series(cl._cache_file(sym, "15m", tmp), rows)
        d = cl.derive_non_us_equity(sym, as_of=AS_OF, equity_rt=CONSTANT_RT, cache_dir=tmp)
        nb = _DERIVE("NOCACHE.HK", as_of=AS_OF, equity_rt=0.0, cache_dir=tmp)
        closes = _READ(cl._cache_file(sym, "15m", tmp), AS_OF, "value")
    ident = roll_identification(closes)
    if d is None or not ident.identified:
        return False, "not derived or not identified on the planted bounce"
    hi = float(ident.spread_bps) + 2.326 * float(ident.spread_se_bps or 0.0)
    want = max(nb.round_trip * 1e4 + hi, CONSTANT_RT * 1e4)
    ok = d.case == "THIN_ROLL" and abs(d.round_trip * 1e4 - want) < 1e-6
    return ok, (f"{d.case}: charged {d.round_trip * 1e4:.4f} bps; fees {nb.round_trip * 1e4:.2f} "
                f"+ bound {hi:.4f} (point {ident.spread_bps:.4f}) = {want:.4f}")


def live_rows():
    from adaptive_apex.prospecting.universe_files import load_universe
    uni = load_universe(".")
    syms = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                if isinstance(v, str):
                    syms.add(v)
                elif isinstance(v, dict) and isinstance(v.get("symbol"), str):
                    syms.add(v["symbol"])
                else:
                    walk(v)
    walk(uni)
    rows = []
    if True:
        for sym in sorted(syms):
            if cl.non_us_exchange(sym) is None or cl.cost_kind(sym) not in ("equity", "unknown"):
                continue
            daily = cl._read_window(cl._cache_file(sym, "daily"), AS_OF, "value")
            px = daily[-1] if daily else None
            kw = dict(symbol=sym, as_of=AS_OF, crypto_rt=0.016, equity_rt=CONSTANT_RT,
                      share_price_usd=px, derive_us=True)
            before = cl.kind_interim(cl.cost_kind(sym), **kw)
            after = cl.kind_interim(cl.cost_kind(sym), **kw, derive_non_us=True)
            cr_d = _DERIVE(sym, as_of=AS_OF, equity_rt=CONSTANT_RT, share_price_local=px)
            rows.append({"symbol": sym, "before_bps": round(before.round_trip * 1e4, 4),
                         "after_bps": round(after.round_trip * 1e4, 4),
                         "floor_bps": None if cr_d is None else round(cr_d.floor * 1e4, 4),
                         "case": None if cr_d is None else cr_d.case})
    return rows


def inv_live(rows):
    bad = [r["symbol"] for r in rows if r["floor_bps"] is not None
           and r["after_bps"] < r["floor_bps"] - 1e-9]
    below_before = sum(1 for r in rows if r["floor_bps"] is not None
                       and r["before_bps"] < r["floor_bps"] - 1e-9)
    ok = bool(rows) and not bad
    return ok, (f"{len(rows)} non-US universe names; charged below the floor after: "
                f"{len(bad)} {bad[:5]}; below it BEFORE (the constant): {below_before}")


def inv_opt_in():
    kw = dict(symbol="0005.HK", as_of=AS_OF, crypto_rt=0.016, equity_rt=CONSTANT_RT)
    a = cl.kind_interim("equity", **kw).round_trip
    b = cl.kind_interim("equity", **kw, derive_us=True).round_trip
    c = cl.kind_interim("equity", **kw, derive_us=True, derive_non_us=True).round_trip
    src = open(os.path.join(REPO, "scripts", "loop_background.py"), encoding="utf-8").read()
    calls = len(re.findall(r"derive_non_us=True", src))
    ok = a == CONSTANT_RT and b == CONSTANT_RT and c > CONSTANT_RT and calls >= 2
    return ok, (f"default {a * 1e4:.2f}, derive_us alone {b * 1e4:.2f}, both {c * 1e4:.2f} bps; "
                f"the loop passes derive_non_us=True {calls} time(s)")


def run(plant, seeds):
    with planted(plant):
        mc = monte_carlo(seeds)
        rows = live_rows()
        res = {
            "J1_floor_is_a_bound": (mc["floor_breaks"] == 0,
                                    f"{mc['floor_breaks']} world draws with the floor above the truth"),
            "J2_rule_mc": (mc["adopt"],
                           f"thin permissive {mc['thin_permissive_derived']} (derived) vs "
                           f"{mc['thin_permissive_constant']} (constant); worst excess share "
                           f"{mc['worst_excess_share']} (<= 0.02)"),
            "J3_taxes_included": inv_taxes(),
            "J4_minimum_arithmetic": inv_minimum(),
            "J5_causal": inv_causal(seeds[0]),
            "J6_live_at_or_above_floor": inv_live(rows),
            "J7_opt_in": inv_opt_in(),
            "J8_bound_charged": inv_bound(seeds[0]),
        }
    return res, mc, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--record", default=None)
    args = ap.parse_args()
    seeds = SEEDS + (CONFIRM_SEED,) + ((args.seed,) if args.seed is not None else ())
    print(f"criterion sha1 {hashlib.sha1(CRITERION.encode()).hexdigest()[:12]} (fixed before any world)")
    chosen = [p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))]
    if chosen:
        res, _mc, _r = run(chosen[0], seeds)
        red = [k for k, (ok, _w) in res.items() if not ok]
        print(f"PLANT {chosen[0]}: " + ("RED (plant seen) " + str(red) if red
                                        else "GREEN - PLANT MISSED"))
        return 1 if red else 0
    res, mc, rows = run(None, seeds)
    plants = {}
    if args.all_plants:
        for p in PLANTS:
            pr, _m, _r = run(p, seeds)
            plants[p] = sorted(k for k, (ok, _w) in pr.items() if not ok)
    green = all(ok for ok, _w in res.values())
    plants_ok = all(plants.values()) if plants else True
    record = {"gate": "mc_f82_non_us_equity_cost", "as_of": AS_OF.isoformat(),
              "seeds": list(seeds), "criterion": CRITERION,
              "invariants": {k: {"holds": ok, "what": w} for k, (ok, w) in sorted(res.items())},
              "mc": {k: v for k, v in mc.items() if k != "worlds"},
              "worlds": mc["worlds"], "live_before_after": rows, "plants": plants}
    text = json.dumps(record, indent=1, sort_keys=True, default=str)
    digest = hashlib.sha1(text.encode()).hexdigest()[:12]
    for k, (ok, w) in sorted(res.items()):
        print(f"  {'OK  ' if ok else 'FAIL'} {k}: {w}")
    for p, red in plants.items():
        print(f"  PLANT {p:20s} {'RED (plant seen) ' + str(red) if red else 'GREEN - PLANT MISSED'}")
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
