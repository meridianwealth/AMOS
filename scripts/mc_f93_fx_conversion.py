"""MC gate for F93 `FX-CONVERSION-UNCHARGED`, row CL-330 (session prod-7a, 2026-10-26).

Pre-registered in `artifacts/mc_f93_fx_conversion/preregistration.md` (sha1 beside it),
written before any code changed. Two parts:

  1. THE DECISION: what to charge on a non-GBP buy. Four designs on seeded
     worlds over the T2 book's own sizes: D0 (no charge), D_EXPL, D_AUTO,
     D_MAX. The rule fixed beforehand: zero under-charge in scenario A, then the
     smallest p95 over-charge. Run twice (amendment 4): ROUTE-KNOWN, the route
     ruling 908 fixes (AutoFX on every buy AutoFX covers, explicit elsewhere),
     which GATES and must adopt the design the record's route builds; and
     ROUTE-UNKNOWN (drawn 50/50, R-F93-1's retired question), printed only.
  2. THE INVARIANTS I1-I10 on the built modules, each with a PLANT (a mutation
     of the real function) that must turn its invariant RED. I8 compares the
     built registry with the PRE-FOLD registry (commit `PRE_FOLD`) at every row.
     I11 (ruling 908) reads the record through the registry: AutoFX, 3 bps, no
     band; its plant is the one-word revert.

    py -3.14 scripts/mc_f93_fx_conversion.py [--seed N] [--worlds N] [--out PATH]

Records since ruling 928 (AutoFX on every non-GBP IBKR buy, crosses and gold
included) are `run_r928_seed<N>.json`; the `run_r920_seed<N>.json` records are
addendum 921's (ruling 920, Kraken charged); the
`run_r908_seed<N>.json` records are addendum 909's and the `run_seed<N>.json`
records addendum 887's (route UNSETTLED); none is ever overwritten.

The record goes through `gate_report.write_record`. No clock is read; every
draw is seeded.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import importlib.util
import json
import random
import statistics
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import account_conversion as ac  # noqa: E402
from adaptive_apex.execution import cost_registry as cr  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import cell_cost as cl  # noqa: E402
from adaptive_apex.testing import cost_dial as cd  # noqa: E402

OUT = REPO / "artifacts" / "mc_f93_fx_conversion"
PRE_FOLD = "63b86a8a"                 # the HEAD prod-e0's research measured
KNOWN = date(2026, 10, 26)
BEFORE = date(2026, 10, 25)
STRESS_HI = 20.8                      # Osler, Savaser & Nguyen (2010): mean non-negotiated margin
PRICE = {"AMD.US": 150.0, "CHRW.US": 90.0, "AIQUY.US": 20.0, "ATEYY.US": 15.0,
         "SPY.US": 600.0}
IBKR = ("ibkr", "retail_spot")


# ─────────────────────────────────────────────────────────── part 1: decision

#: The book the decision prices (F118 / CL-586, session A7, 2026-11-16): FROZEN from the gate's own GREEN
#: record of 2026-10-28, the book its oracle judged as of KNOWN. Before this the gate priced the LIVE T2
#: book as of KNOWN, and it crashed with CostScheduleAbsent once the book held 009150.KO, whose schedule
#: was registered effective 2026-11-04: a pinned date with a live input. The live book is LISTED against
#: this one by `live_book_since_pin`, never priced. Replacing the file is a re-point (R-F118-2's route).
BOOK_PIN = OUT / "book_r928.json"


def pinned_book():
    return json.load(open(BOOK_PIN, encoding="utf-8"))["strategies"]


def live_book_since_pin(root=None):
    """The live T2 book against the pinned one, LISTED and never priced (CL-586). Read through the one
    live-root resolver, so a worktree reads the live tree; an unreadable store is UNMEASURED, never a
    clean list."""
    from adaptive_apex.governance import live_root as LR
    try:
        live = {x["id"]: x for x in _book(Path(root) if root else LR.live_root(REPO))}
    except (OSError, ValueError, KeyError) as e:
        return {"unmeasured": f"{type(e).__name__}: {e}"}
    pin = {x["id"]: x for x in pinned_book()}
    keys = ("instrument", "ccy", "kind", "lo", "hi", "size_assumed")
    return {"new": sorted(set(live) - set(pin)), "gone": sorted(set(pin) - set(live)),
            "changed": sorted(i for i in set(pin) & set(live)
                              if any(live[i][k] != pin[i][k] for k in keys))}


def _book(root=None):
    """The live T2 book's non-GBP strategies, read from `root`'s stores (default this tree's)."""
    root = Path(root) if root else REPO
    t = json.load(open(root / "data/tester/t2_status.json", encoding="utf-8"))["status"]
    m = json.load(open(root / "data/tester/strategy_metrics.json", encoding="utf-8"))["metrics"]
    inst = {}
    for line in open(root / "data/tester/registry.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("strategy_id") in t:
            inst[r["strategy_id"]] = r.get("instrument")
    out = []
    for sid in sorted(t):
        i = inst.get(sid)
        if not i:
            continue
        ccy, _ = cl.listing_currency(i)
        if not ccy or ac.same_currency(ccy, "GBP"):
            continue
        b = t[sid].get("budget") or {}
        lo, hi = b.get("floor_gbp"), b.get("ceiling_gbp")
        assumed = hi is None
        if assumed:
            lo = hi = 1000.0
        else:
            lo = min(lo or hi, hi)
        mm = m.get(sid, {})
        tpy = (mm.get("trades") or 0) / ((mm.get("n_bars") or 1) / 252.0)
        out.append({"id": sid, "instrument": i, "ccy": ccy, "kind": cl.cost_kind(i),
                    "lo": lo, "hi": hi, "size_assumed": assumed, "trades_yr": tpy})
    return out


class Unmeasured(RuntimeError):
    """An input the gate cannot read: the run says UNMEASURED and exits 2, never GREEN or RED."""


def _gbpusd():
    # CL-586: cell_cost's cache dir is relative to the working directory, so a worktree found no closes
    # and the gate crashed choosing from an empty list. The cache is read through the live-root resolver.
    from adaptive_apex.governance import live_root as LR
    cache = str(Path(LR.live_root(REPO)) / cl.CACHE_DIR)
    xs = [x for x in cl._read_window(cl._cache_file("GBPUSD.FOREX", "daily", cache), KNOWN, "value")[-252:]
          if x > 0]
    if not xs:
        raise Unmeasured(f"no GBPUSD closes up to {KNOWN} under {cache}")
    return xs


def _charge(design, kind, usd):
    if design == "D0":
        return 0.0
    route = {"D_EXPL": ac.ROUTE_EXPLICIT, "D_AUTO": ac.ROUTE_AUTOFX,
             "D_MAX": ac.ROUTE_UNSETTLED}[design]
    acct = dataclasses.replace(ac.ACCOUNTS[IBKR], route=route)
    return ac.leg(venue="ibkr", account_class="retail_spot", listing_currency="USD",
                  asset_class=kind, side="BUY", size_usd=usd, known_by=KNOWN,
                  account=acct).bps


#: The design each record route builds (amendment 4).
DESIGN_OF = {ac.ROUTE_EXPLICIT: "D_EXPL", ac.ROUTE_AUTOFX: "D_AUTO",
             ac.ROUTE_UNSETTLED: "D_MAX"}


def decision(seed: int, worlds: int, route_known: bool = False, book=None):
    book, fx = (pinned_book() if book is None else book), _gbpusd()
    designs = ("D0", "D_EXPL", "D_AUTO", "D_MAX")
    res = {}
    for scen in ("A", "B"):
        rng = random.Random(f"{seed}-{scen}")
        acc = {d: {"under": 0, "n": 0, "over": [], "drag": []} for d in designs}
        for s in book:
            for _ in range(worlds):
                usd = rng.uniform(s["lo"], s["hi"]) * rng.choice(fx)
                auto_ok = s["kind"] in ac.ACCOUNTS[IBKR].autofx_classes
                # route known (908): AutoFX wherever it covers; else drawn 50/50.
                # The draw is consumed exactly as before (only where AutoFX covers),
                # in both modes, so the worlds match 887's record world for world.
                coin = auto_ok and rng.random() < 0.5
                via_auto = auto_ok and (True if route_known else coin)
                mark = ac.AUTOFX_MARKUP_BPS if scen == "A" else rng.uniform(
                    ac.AUTOFX_MARKUP_BPS, STRESS_HI)
                true = mark if via_auto else ac.explicit_order_bps(usd)
                for d in designs:
                    c = _charge(d, s["kind"], usd)
                    a = acc[d]
                    a["n"] += 1
                    if c < true - 1e-12:
                        a["under"] += 1
                    else:
                        a["over"].append(c - true)
                        a["drag"].append(s["trades_yr"] * (c - true) / 100.0)
        res[scen] = {}
        for d in designs:
            a = acc[d]
            ov = sorted(a["over"])
            res[scen][d] = {
                "under_share": a["under"] / a["n"],
                "over_median_bps": statistics.median(ov) if ov else None,
                "over_p95_bps": ov[int(0.95 * (len(ov) - 1))] if ov else None,
                "drag_p95_pct_yr": sorted(a["drag"])[int(0.95 * (len(a["drag"]) - 1))]
                if a["drag"] else None}
    zero = [d for d in designs if res["A"][d]["under_share"] == 0.0]
    adopt = (min(zero, key=lambda d: res["A"][d]["over_p95_bps"]) if zero else
             min(designs, key=lambda d: res["A"][d]["under_share"]))
    return {"strategies": [{k: s[k] for k in ("id", "instrument", "ccy", "kind",
                                               "lo", "hi", "size_assumed")}
                           for s in book],
            "gbpusd_closes": len(fx), "worlds_per_strategy": worlds,
            "route_known": route_known, "by_scenario": res, "adopted": adopt,
            "refuted_D_MAX": res["A"]["D_MAX"]["under_share"] > 0.0}


# ───────────────────────────────────────────────────────── part 2: invariants

def _r(reg, inst, side, size, known_by=KNOWN, **kw):
    venue = "kraken" if inst in ("BTC-USD", "XRP-USD") else "ibkr"
    return reg.resolve(instrument_id=inst, venue_id=venue, account_class="retail_spot",
                       side=side, size_usd=size, as_of_timestamp=known_by,
                       known_by=known_by, share_price_usd=PRICE.get(inst), **kw)


def _day(v):
    return v.date() if hasattr(v, "date") and callable(v.date) else v


def _known_at_pin(s) -> bool:
    """A schedule both in force and on the record at KNOWN, the gate's pin (bitemporal, as resolve reads)."""
    return _day(s.effective_from) <= KNOWN and (s.recorded_at is None or _day(s.recorded_at) <= KNOWN)


def _ibkr(reg):
    """The IBKR instruments the invariants price as of KNOWN.

    *Dated note, 2026-11-16 (F118 / CL-586, session A7):* ~~every IBKR instrument the registry holds~~.
    The registry grows, and an instrument registered after KNOWN has no schedule as of KNOWN, so I2 raised
    CostScheduleAbsent (009150.KO, effective 2026-11-04) and the gate gave no verdict. Only instruments with
    a schedule in force and recorded by KNOWN are priced; the rest are LISTED by `ibkr_after_pin`, never
    priced (the CL-460 pin). The register row placed the crash in the T2 book; the traceback places it here."""
    return sorted({s.instrument_id for s in reg.schedules if s.venue == "ibkr" and _known_at_pin(s)})


def ibkr_after_pin(reg=None):
    """IBKR instruments the registry gained after KNOWN: listed, never priced (CL-586)."""
    reg = reg or cr.build_default_registry()
    return sorted({s.instrument_id for s in reg.schedules if s.venue == "ibkr"} - set(_ibkr(reg)))


def _leg(**kw):
    base = dict(venue="ibkr", account_class="retail_spot", listing_currency="USD",
                asset_class="equity", side="BUY", size_usd=5000.0, known_by=KNOWN)
    base.update(kw)
    return ac.leg(**base)


def _acct(**ch):
    return dataclasses.replace(ac.ACCOUNTS[IBKR], **ch)


def i1():
    reg = cr.build_default_registry()
    return all(_r(reg, "ISUS", s, n).fx_conversion.bps == 0.0
               for s in ("BUY", "SELL_TO_CLOSE") for n in (100.0, 1331.0, 1e6))


def i2():
    reg = cr.build_default_registry()
    for inst in _ibkr(reg):
        e = _r(reg, inst, "BUY", 5000.0)
        ccy = cr.listing_currency_of(reg.row_for(e))
        if not ccy or (ccy != "GBP" and e.fx_conversion.bps <= 0.0):
            return False
    return True


def i3():
    """The explicit order's price at every size. Re-pointed 2026-10-28 (ruling
    928, superseding 914): a cross's default is now AutoFX, so the explicit
    price is read where it still applies - on the EXPLICIT route."""
    explicit = _acct(route=ac.ROUTE_EXPLICIT)
    return all(abs(_leg(size_usd=u, asset_class="fx", account=explicit).bps
                   - max(2.0 / u * 1e4, 0.20)) < 1e-9
               for u in (100.0, 1331.0, 5000.0, 9999.0, 13309.0, 1e5, 1e7))


def i4():
    reg = cr.build_default_registry()
    n = cl.CREATION_NOTIONAL_USD
    for inst in _ibkr(reg):
        r = sum(_r(reg, inst, s, n).fx_conversion.bps for s in ("BUY", "SELL_TO_CLOSE"))
        kind = reg.row_for(_r(reg, inst, "BUY", n)).asset_class
        c = cl.conversion_for_cell(inst, kind=kind, as_of=KNOWN, registry=reg)[0] * 1e4
        if abs(c - r) > 1e-9:
            return False
    return True


def i5():
    return all(abs(_leg(size_usd=u, account=_acct(route=ac.ROUTE_EXPLICIT)).bps
                   - ac.explicit_order_bps(u)) < 1e-12 for u in (1331.0, 13309.0, 1e6))


def i6():
    back = _acct(proceeds=ac.PROCEEDS_CONVERT_BACK)
    return (_leg(held_listing_usd=5000.0).bps == 0.0
            and _leg(side="SELL_TO_CLOSE").bps == 0.0
            and abs(_leg(side="SELL_TO_CLOSE", size_usd=1331.0, account=back).bps
                    - ac.explicit_order_bps(1331.0)) < 1e-12)


def i7():
    back = _acct(route=ac.ROUTE_AUTOFX, proceeds=ac.PROCEEDS_CONVERT_BACK)
    s = _leg(side="SELL_TO_CLOSE", size_usd=50000.0, account=back)
    return s.route == ac.ROUTE_EXPLICIT and abs(s.bps - ac.explicit_order_bps(50000.0)) < 1e-12


def _head_registry_module():
    code = subprocess.run(["git", "show", f"{PRE_FOLD}:adaptive_apex/execution/cost_registry.py"],
                          cwd=REPO, capture_output=True, check=True).stdout.decode("utf-8")
    spec = importlib.util.spec_from_loader("adaptive_apex.execution._f93_prefold_registry",
                                           loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "adaptive_apex.execution"
    sys.modules[spec.name] = mod
    exec(compile(code, "prefold_cost_registry.py", "exec"), mod.__dict__)
    return mod


_HEAD = None


def _joined(gaps):
    """`gaps` with every run of one-character entries re-joined into one string
    (the shape a parenthesised string takes through `tuple()`)."""
    out, run = [], []
    for g in gaps:
        if len(g) == 1:
            run.append(g)
            continue
        if run:
            out.append("".join(run))
            run = []
        out.append(g)
    if run:
        out.append("".join(run))
    return tuple(out)


def gap_text(gaps) -> str:
    """The gaps' TEXT: `_joined`'s sentences joined by one space.

    *Dated note, 2026-11-16 (F118 / CL-735, session A7; a self-resolved section 46.3 gate repair under
    R-F118-1, addendum 939, PROVISIONAL; prediction committed first, af1ff659):* ~~I8 compared the
    `_joined` tuples~~. Those matched only the 1,025-character shape. CL-399's fix (e57bf3be) split the
    same text into six sentences, and I8 read RED with no gap's content changed. Amendment 1's words:
    the leftover is read as the sentence it always was, and ANY other gap change still reads RED. The
    comparison stays exact on every character, so only a re-split at a space reads as equal."""
    return " ".join(_joined(gaps))


def i8():
    """Every row, both sides, four sizes, known by the day before the record:
    the built registry's total and gaps equal the pre-fold registry's. The one
    gaps are compared after re-joining a run of one-character entries: the ISUS
    measured gaps are ONE string split into 1,025 characters (a defect logged as
    its own fault, not fixed here - see amendment 3), so a later fix of that
    shape alone will not read as this build's change, and ANY other gap change
    still reads RED."""
    global _HEAD
    _HEAD = _HEAD or _head_registry_module()
    new, old = cr.build_default_registry(), _HEAD.build_default_registry()
    keys = sorted({(s.instrument_id, s.venue) for s in new._rows()})
    for inst, venue in keys:
        rows = [s for s in new._rows() if s.instrument_id == inst and s.venue == venue]
        for s in rows:
            day = max(s.effective_from, s.recorded_at)
            if day >= KNOWN:
                continue
            for side in ("BUY", "SELL_TO_CLOSE"):
                for n in (200.0, 1331.0, 13309.0, 250000.0):
                    kw = dict(instrument_id=inst, venue_id=venue, account_class=s.account_class,
                              side=side, size_usd=n, as_of_timestamp=day, known_by=BEFORE
                              if BEFORE >= day else day, share_price_usd=PRICE.get(inst))
                    try:
                        a, b = new.resolve(**kw), old.resolve(**kw)
                    except Exception as exc:          # both must refuse alike
                        try:
                            old.resolve(**kw)
                        except Exception as exc2:
                            if type(exc).__name__ == type(exc2).__name__:
                                continue
                        return False
                    if a.total_bps != b.total_bps:
                        return False
                    if gap_text(a.stated_gaps) != gap_text(b.stated_gaps):
                        return False
    return True


def i9():
    """T2's dial is "the quantity the paper twin charges" and paper charges no
    conversion: with the record known, the dial and every split term a reader
    takes (flat, impact) are EXACTLY what they were, at every size; the leg sits
    beside them and the all-in total carries it."""
    for inst in ("AMD.US", "CHFZAR.FOREX", "XAUUSD.FOREX", "ISUS"):
        dials = set()
        for n in (200.0, 1331.0, 5000.0, 13309.0, 250000.0):
            kw = dict(instrument=inst, on=BEFORE, notional_usd=n,
                      share_price_usd=PRICE.get(inst))
            now = cd.resolve_cost_dial(known_by=KNOWN, **kw)
            was = cd.resolve_cost_dial(known_by=BEFORE, **kw)
            if now.dial_bps != was.dial_bps:
                return False
            for k in ("flat_round_trip_bps", "impact_round_trip_bps"):
                if now.at_notional[k] != was.at_notional[k]:
                    return False
            conv = now.at_notional["conversion_round_trip_bps"]
            if abs(now.at_notional["total_round_trip_bps"]
                   - was.at_notional["total_round_trip_bps"] - conv) > 1e-9:
                return False
            dials.add(now.dial_bps)
        if len(dials) != 1:
            return False
    return True


def i10():
    """Ruling 920 (amendment 5): a BTC-USD BUY pays Kraken's FX-pair taker rate
    at every size, flat, with the floor gap stated; a close pays nothing."""
    reg = cr.build_default_registry()
    for u in (100.0, 5000.0, 13309.0, 1e6):
        e = _r(reg, "BTC-USD", "BUY", u)
        if abs(e.fx_conversion.bps - ac.KRAKEN_FX_PAIR_TAKER_BPS) > 1e-12:
            return False
        if not any("CONVERSION CHARGED AT A FLOOR" in g for g in e.stated_gaps):
            return False
    return _r(reg, "BTC-USD", "SELL_TO_CLOSE", 5000.0).fx_conversion.bps == 0.0


def i11():
    """Ruling 908, read through the REGISTRY so the real record is what is
    tested: the IBKR route is AUTOFX and an equity buy pays 3 bps with no band at
    every size. ~~an fx-cross buy still converts by an explicit order~~ -
    re-pointed 2026-10-28 by ruling 928 (superseding 914): an fx-cross and a
    spot-gold buy pay AutoFX's 3 bps with no band too."""
    reg = cr.build_default_registry()
    if ac.ACCOUNTS[IBKR].route != ac.ROUTE_AUTOFX:
        return False
    for inst in ("AMD.US", "CHFZAR.FOREX", "XAUUSD.FOREX"):
        for u in (1331.0, 5000.0, 13309.0, 1e6):
            f = _r(reg, inst, "BUY", u).fx_conversion
            if abs(f.bps - ac.AUTOFX_MARKUP_BPS) > 1e-12 or f.spread_bps != 0.0:
                return False
    return True


CHECKS = {"I1": i1, "I2": i2, "I3": i3, "I4": i4, "I5": i5, "I6": i6, "I7": i7,
          "I8": i8, "I9": i9, "I10": i10, "I11": i11}


@contextlib.contextmanager
def _patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


_REAL_LEG = ac.leg


def _wrap(f):
    def leg(**kw):
        return f(_REAL_LEG, **kw)
    return leg


def _p5(real, **kw):                       # AutoFX charged on an EXPLICIT account
    g = real(**kw)
    acct = kw.get("account") or ac.ACCOUNTS.get((kw["venue"], kw["account_class"]))
    if acct and acct.route == ac.ROUTE_EXPLICIT and kw["side"] == "BUY" and g.bps:
        return dataclasses.replace(g, bps=max(g.bps, ac.AUTOFX_MARKUP_BPS))
    return g


def _p6(real, **kw):                       # the held balance ignored
    kw["held_listing_usd"] = None
    return real(**kw)


def _p7(real, **kw):                       # AutoFX charged on a sell
    g = real(**kw)
    if kw["side"] != "BUY" and g.bps:
        return dataclasses.replace(g, bps=ac.AUTOFX_MARKUP_BPS, route=ac.ROUTE_AUTOFX)
    return g


def _p8(real, **kw):                       # valid time alone: the record date ignored
    kw["known_by"] = KNOWN
    return real(**kw)


_REAL_SPLIT = cd._rate_and_size_terms


def _p9_split(est, schedule, share_price_usd=None):   # the conversion left IN the dial
    r, f, i = _REAL_SPLIT(est, schedule, share_price_usd)
    return round(r + est.fx_conversion.bps, 9), f, i


def _p10(real, **kw):                      # the floor's stated gap dropped
    return dataclasses.replace(real(**kw), gap="")


PLANTS = {
    "I1": lambda: _patched(ac, "same_currency", lambda a, b: False),
    "I2": lambda: _patched(cr, "LISTING_CURRENCY",
                           {k: v for k, v in cr.LISTING_CURRENCY.items() if k != "AMD.US"}),
    "I3": lambda: _patched(ac, "explicit_order_bps", lambda usd, of_usd=None: 4.0),
    "I4": lambda: _patched(cl, "listing_currency", lambda *a, **k: ("GBP", "plant")),
    "I5": lambda: _patched(ac, "leg", _wrap(_p5)),
    "I6": lambda: _patched(ac, "leg", _wrap(_p6)),
    "I7": lambda: _patched(ac, "leg", _wrap(_p7)),
    "I8": lambda: _patched(ac, "leg", _wrap(_p8)),
    "I9": lambda: _patched(cd, "_rate_and_size_terms", _p9_split),
    "I10": lambda: _patched(ac, "leg", _wrap(_p10)),
    # the one-word revert: the record's route back to UNSETTLED
    "I11": lambda: _patched(ac, "ACCOUNTS", {**ac.ACCOUNTS, IBKR: dataclasses.replace(
        ac.ACCOUNTS[IBKR], route=ac.ROUTE_UNSETTLED)}),
}


def invariants():
    out = {}
    for k, f in CHECKS.items():
        green = bool(f())
        with PLANTS[k]():
            try:
                planted_green = bool(f())
            except Exception as exc:                 # a plant that crashes is RED
                planted_green = False
                out.setdefault("plant_errors", {})[k] = type(exc).__name__
        out[k] = {"green": green, "plant_red": not planted_green}
    return out


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=20261026)
    p.add_argument("--worlds", type=int, default=4000)
    p.add_argument("--out")
    a = p.parse_args(argv)
    try:
        dec = decision(a.seed, a.worlds, route_known=True)
        unknown = decision(a.seed, a.worlds, route_known=False)
    except Unmeasured as e:
        print(f"UNMEASURED: {e}")
        return 2
    built = DESIGN_OF[ac.ACCOUNTS[IBKR].route]
    inv = invariants()
    names = [k for k in CHECKS]
    green = sum(inv[k]["green"] for k in names)
    red = sum(inv[k]["plant_red"] for k in names)
    built_under = dec["by_scenario"]["A"][built]["under_share"]
    ok = (green == len(names) and red == len(names) and dec["adopted"] == built
          and built_under == 0.0)
    verdict = (f"{'GREEN' if ok else 'RED'}: invariants {green} of {len(names)} GREEN; "
               f"plants RAN {len(names)}, RED {red}; route-known decision adopts "
               f"{dec['adopted']}, the record builds {built}; route-unknown (reading "
               f"only) adopts {unknown['adopted']}; seed {a.seed}, "
               f"{a.worlds} worlds a strategy over {len(dec['strategies'])} non-GBP strategies")
    rec = {"gate": "mc_f93_fx_conversion", "seed": a.seed, "pre_fold": PRE_FOLD,
           "known_by": str(KNOWN), "verdict": verdict, "record_route":
           ac.ACCOUNTS[IBKR].route, "built_design": built, "decision": dec,
           "decision_route_unknown": unknown, "invariants": inv,
           "book_pin": str(BOOK_PIN.relative_to(REPO)).replace("\\", "/"),
           "live_book_since_pin": live_book_since_pin(), "ibkr_after_pin": ibkr_after_pin()}
    text = json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n"
    held = gate_report.write_record(text, Path(a.out) if a.out else OUT / f"run_r928_seed{a.seed}.json")
    print(verdict)
    print(f"record: {held}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
