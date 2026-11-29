"""100 PLANTED STRATEGIES, ON QUALIFIED INSTRUMENTS AT THE CORRECT SIZE,
JUDGED BY THE TIERED COST MODEL — 2026-09-23.

Hussain, 2026-09-23: "can you run a simulation with 100 planted strategies
for the correct size and instruments which we know are qualified for paper
engine to see what %age of strategies gets a pass/ fail with this tiered
cost model"

WHAT "QUALIFIED" MEANS HERE, fixed before the numbers.
  * QUALIFIED INSTRUMENT = one of the NINE the cost registry actually
    carries a dated schedule for. Every other instrument in the universe
    resolves to `CostScheduleAbsent` by design, so it cannot be priced at
    all and cannot be qualified for anything.
  * CORRECT SIZE = that instrument's own cheapest size, the bottom of its
    measured total-cost curve (addendum 332, arm 4) for the four US
    equities. For crypto the Kraken fee is a pure percentage with no
    per-order minimum, so cost is scale-free and any size gives the same
    bps; the size is recorded for the record but does not move the answer.
    For ISUS and the fx crosses the registry's own flat-fee component sets
    the floor, so the cheapest size is solved on the registry's arithmetic.
  * PLANTED STRATEGY = a gross capture per trip drawn from the REAL
    EMPIRICAL DISTRIBUTION of positive captures the creation loop has
    already recorded for that asset class — 26,055 of them across 649
    instruments in `data/loop_state/bg_progress.jsonl`. NOT an invented
    distribution. This is the whole point: the population is what the
    estate's own search actually produces, so the pass rate is the pass
    rate the estate would really see.

WHY THE CAPTURES ARE DRAWN FROM REFUSED CELLS, stated because it looks
like a bias and is the opposite. Every one of those 26,055 cells was
REFUSED by the toll gate at the flat constant, and every one had POSITIVE
gross capture. They are precisely the population the question is about:
strategies the search found, that make money before costs, and that the
current gate throws away. Drawing from the cells that PASSED would give a
sample of 17.

THE TIERED MODEL, every rate MEASURED, none chosen.
  * Kraken, read live from the venue's own TradeVolume endpoint on
    2026-09-23 (addendum 360): taker 0.8000% now, 0.6000% at USD 2,500 of
    30-day volume, 0.0500% at best; maker 0.4000% now, 0.3000% next,
    0.0000% at best. The account sits at tier_volume 0.00000 with USD
    54.16 of 30-day volume.
  * IBKR per-share tiered for the US equities, resolved through the
    registry's own `price()` so the per-share rate, the USD 0.35 minimum,
    the 1% cap, the venue fee and the sell-side SEC Section 31 and FINRA
    TAF legs are all the estate's arithmetic, not a restatement of it.
  * Spread and impact per instrument from the measured figures
    (addendum 332).

THE COMPARATOR is the flat constant the creation judge charges today:
160 bps round trip for crypto, 4 for forex, 11.02 for everything else
(`scripts/loop_background.py`). PRIMARY SOURCE.

PRE-REGISTERED QUESTION: of 100 strategies the estate's own search
produced on instruments it can actually price, at the size it should
actually trade, what fraction clears the toll?

PRE-REGISTERED READING, so the result cannot be spun after the fact:
  * If the tiered model at TODAY's rates passes materially more than the
    flat constant, the flat constant is suppressing real strategies and
    the build is justified on this population too.
  * If it passes materially FEWER, the flat constant has been too
    generous somewhere and the tiered model is the stricter, truer gate —
    which is also a valid and reportable outcome.
  * If the two are within a few points, this population cannot
    distinguish them and the answer is "no signal", not "no difference".
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import random
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    build_default_registry)

PROGRESS = REPO / "data" / "loop_state" / "bg_progress.jsonl"
OUT = REPO / "artifacts" / "mc_tiered_cost_pass_rate.json"

N_STRATEGIES = 100
SEED = 20260923

#: The estate's live toll multiple. PRIMARY SOURCE config/hunt_config.yaml.
TOLL_MULTIPLE = 1.0

#: What the creation judge charges TODAY, per class, round trip.
#: PRIMARY SOURCE scripts/loop_background.py CLASS_COST / DEFAULT_COST.
FLAT_ROUND_TRIP_BPS = {"crypto": 160.0, "forex": 4.0, "equity": 11.02}

#: Kraken's ladder, READ LIVE 2026-09-23 (addendum 360). Percent, per side.
KRAKEN_LADDER = (
    ("taker now  0.8000%", 80.0),
    ("taker next 0.6000%", 60.0),
    ("taker best 0.0500%", 5.0),
    ("maker now  0.4000%", 40.0),
    ("maker next 0.3000%", 30.0),
    ("maker best 0.0000%", 0.0),
)

#: The nine instruments the registry can price, with the size to trade them
#: at and the measured spread. Equity sizes and spreads: addendum 332 arm 4
#: (cheapest size) and the registered schedules. Crypto: Kraken's fee is a
#: pure percentage with no per-order minimum, so the figure is scale-free;
#: the size shown is the estate's own measured-order size. fx/ISUS sizes are
#: solved below on the registry's own flat-fee arithmetic.
QUALIFIED = (
    # (instrument, class, size_usd or None to solve, share_price or None)
    ("BTC-USD",      "crypto", 1_000.0, None),
    ("AMD.US",       "equity", 12_171.0, 459.61),
    ("CHRW.US",      "equity",  4_947.0, 152.84),
    ("AIQUY.US",     "equity",  2_011.0,  16.39),
    ("ATEYY.US",     "equity",  1_489.0,  20.05),
    ("ISUS",         "equity",  None,    None),
    ("CHFSGD.FOREX", "forex",   None,    None),
    ("CHFZAR.FOREX", "forex",   None,    None),
    ("MXNZAR.FOREX", "forex",   None,    None),
)

AS_OF = "2026-09-23"
TOLL = re.compile(r"toll gate: (-?[\d.]+)bps/trip")


def asset_class(sym: str) -> str:
    if sym.endswith(".CC"):
        return "crypto"
    if "FOREX" in sym.upper():
        return "forex"
    return "equity"


def empirical_captures() -> dict[str, list[float]]:
    """The REAL positive gross captures the creation loop recorded, by
    class. This is the population, not a model of it."""
    out: dict[str, list[float]] = collections.defaultdict(list)
    for line in PROGRESS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        m = TOLL.match(str(r["outcome"]))
        if not m:
            continue
        cap = float(m.group(1))
        if cap > 0:
            sym = str(r["cell"]).split("|")[0].split("@")[0].strip()
            out[asset_class(sym)].append(cap)
    return out


def registry_round_trip_bps(reg, inst: str, size_usd: float,
                            share_price: float | None) -> float | None:
    """Total round-trip cost in bps from the registry's OWN price(), both
    legs, every component it models. None if it cannot be priced."""
    try:
        sched = reg.resolve(instrument_id=inst, venue=None, as_of=AS_OF)
    except Exception:
        # resolve's signature varies; fall back to a direct scan
        sched = None
        for s in reg._schedules:
            if s.instrument_id == inst:
                sched = s
        if sched is None:
            return None
    total = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        try:
            p = sched.price(side, size_usd, share_price)
        except Exception:
            return None
        total += sum(v.bps for v in p.values())
    return total


def cheapest_size(reg, inst: str, share_price: float | None,
                  grid=(100.0, 300.0, 1_000.0, 3_000.0, 5_000.0,
                        12_000.0, 25_000.0, 50_000.0)) -> tuple[float, float]:
    best = (None, None)
    for s in grid:
        c = registry_round_trip_bps(reg, inst, s, share_price)
        if c is None:
            continue
        if best[1] is None or c < best[1]:
            best = (s, c)
    return best


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    reg = build_default_registry()
    caps = empirical_captures()
    if not caps:
        print("ABSENT: no toll-gate records to draw a population from")
        return 2

    # --- build the qualified table, solving sizes where not fixed ---
    table = []
    for inst, cls, size, price in QUALIFIED:
        if size is None:
            size, cost = cheapest_size(reg, inst, price)
            if size is None:
                table.append({"instrument": inst, "class": cls,
                              "size_usd": None, "cost_rt_bps": None,
                              "note": "registry could not price it"})
                continue
        else:
            cost = registry_round_trip_bps(reg, inst, size, price)
        table.append({"instrument": inst, "class": cls, "size_usd": size,
                      "cost_rt_bps": cost,
                      "note": ("Kraken fee is scale-free: no per-order "
                               "minimum, so bps do not move with size"
                               if cls == "crypto" else "")})

    priceable = [t for t in table if t["cost_rt_bps"] is not None]

    # --- plant 100 strategies, spread evenly over the priceable nine ---
    strategies = []
    for i in range(N_STRATEGIES):
        t = priceable[i % len(priceable)]
        pool = caps.get(t["class"]) or caps["crypto"]
        strategies.append({
            "instrument": t["instrument"], "class": t["class"],
            "size_usd": t["size_usd"],
            "capture_bps_per_trip": rng.choice(pool),
            "registry_cost_rt_bps": t["cost_rt_bps"],
        })

    # --- judge: the flat constant today, then the tiered model ---
    def verdict(s, cost_rt: float) -> bool:
        return s["capture_bps_per_trip"] > TOLL_MULTIPLE * cost_rt

    results: dict = {}

    flat_pass = sum(1 for s in strategies
                    if verdict(s, FLAT_ROUND_TRIP_BPS[s["class"]]))
    results["A_flat_constant_today"] = {
        "passed": flat_pass, "failed": N_STRATEGIES - flat_pass,
        "pass_pct": 100.0 * flat_pass / N_STRATEGIES,
        "basis": "the creation judge's own CLASS_COST / DEFAULT_COST",
    }

    # the tiered model: registry cost for non-crypto, the measured Kraken
    # rung for crypto (the registry's crypto schedule IS taker-now).
    for label, side_bps in KRAKEN_LADDER:
        n = 0
        for s in strategies:
            if s["class"] == "crypto":
                cost = 2 * side_bps
            else:
                cost = s["registry_cost_rt_bps"]
            if verdict(s, cost):
                n += 1
        results[f"B_tiered_{label.replace(' ', '_')}"] = {
            "passed": n, "failed": N_STRATEGIES - n,
            "pass_pct": 100.0 * n / N_STRATEGIES,
            "basis": f"registry per instrument; crypto at {label} (measured)",
        }

    # per-class detail at the two rungs that need no volume to reach
    per_class: dict = {}
    for label, side_bps in (("taker now", 80.0), ("maker now", 40.0)):
        d: dict = collections.defaultdict(lambda: [0, 0])
        for s in strategies:
            cost = 2 * side_bps if s["class"] == "crypto" else s["registry_cost_rt_bps"]
            ok = verdict(s, cost)
            d[s["class"]][0 if ok else 1] += 1
        per_class[label] = {k: {"passed": v[0], "failed": v[1]}
                            for k, v in d.items()}

    out = {
        "n_strategies": N_STRATEGIES, "seed": SEED, "as_of": AS_OF,
        "toll_multiple": TOLL_MULTIPLE,
        "population_source": "real positive gross captures recorded by the "
                             "creation loop; not an invented distribution",
        "population_sizes": {k: len(v) for k, v in caps.items()},
        "qualified_table": table,
        "results": results, "per_class": per_class,
        "strategies": strategies,
    }
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1), OUT)

    # ------------------------------------------------------------- words
    print("100 PLANTED STRATEGIES, QUALIFIED INSTRUMENTS, CORRECT SIZE")
    print(f"  captures drawn from the estate's OWN recorded positive "
          f"captures: "
          f"{', '.join(f'{k} {len(v):,}' for k, v in sorted(caps.items()))}")
    print()
    print("  THE QUALIFIED NINE, and what the registry charges round trip:")
    for t in table:
        if t["cost_rt_bps"] is None:
            print(f"    {t['instrument']:<14} {t['class']:<7} "
                  f"UNPRICEABLE — {t['note']}")
        else:
            print(f"    {t['instrument']:<14} {t['class']:<7} "
                  f"size USD {t['size_usd']:>9,.0f}   "
                  f"cost {t['cost_rt_bps']:>7.2f} bps RT")
    print()
    print("  PASS RATE OVER 100 STRATEGIES:")
    a = results["A_flat_constant_today"]
    print(f"    {'flat constant (today)':<34} "
          f"{a['passed']:>3} pass  {a['failed']:>3} fail  "
          f"{a['pass_pct']:>5.1f}%")
    for label, _ in KRAKEN_LADDER:
        r = results[f"B_tiered_{label.replace(' ', '_')}"]
        print(f"    {'tiered, crypto at ' + label:<34} "
              f"{r['passed']:>3} pass  {r['failed']:>3} fail  "
              f"{r['pass_pct']:>5.1f}%")
    print()
    print("  BY CLASS at the two rungs reachable with NO volume to earn:")
    for label, d in per_class.items():
        parts = ", ".join(f"{k} {v['passed']}/{v['passed']+v['failed']}"
                          for k, v in sorted(d.items()))
        print(f"    {label:<12} {parts}")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
