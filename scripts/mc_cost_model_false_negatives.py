"""100 STRATEGIES THAT ARE ALL GENUINELY PASS-WORTHY: how many does our
COST MODELLING fail? — 2026-09-23.

Hussain, 2026-09-23, correcting my previous run: "What i'm tryng to
establish is how many pass worthy strategies get failed by our cost
modelling." The earlier script
(`scripts/mc_tiered_cost_pass_rate.py`, addendum 361) drew captures from
the estate's real distribution and measured a PASS RATE. That answers
"what does the population look like", not "what does the model get wrong".
This answers the question actually asked.

THE CONSTRUCTION. All 100 strategies are ELIGIBLE BY CONSTRUCTION: each is
planted on a qualified instrument, at the correct size, with a gross
capture per trip that EXCEEDS THE TRUE COST of trading it. So the right
answer for every one of them is PASS, and **every failure counted below is
a FALSE NEGATIVE — a pass-worthy strategy killed by cost modelling.**

WHAT "TRUE COST" IS, because the whole measurement hangs on it and it is a
choice. Truth = **the cheapest cost the venue would actually charge this
account today.** If the venue would let us trade a strategy profitably,
that strategy is eligible, and a model that says otherwise is wrong.
  * CRYPTO: Kraken MAKER at the current rung, 40 bps a side = 80 bps
    round trip. MEASURED live from TradeVolume on 2026-09-23 (addendum
    360). The venue offers this rate to this account today with no volume
    to earn. Taker at 160 is a ROUTING CHOICE, not the cost of the
    instrument.
  * EQUITY AND FOREX: the registry's own `price()` for that instrument at
    that size, both legs, every component it models. MEASURED / DERIVED.
  A SENSITIVITY ARM runs truth at taker instead, because whether maker is
  reachable is exactly the open ruling, and the false-negative count must
  be reported under both readings rather than under the one that flatters
  the argument.

THE MODELS UNDER TEST, each what the estate actually does somewhere:
  A. THE CREATION JUDGE TODAY — one flat constant per class: 160 bps round
     trip crypto, 4.0 forex, 11.02 everything else. PRIMARY SOURCE
     `scripts/loop_background.py` CLASS_COST / DEFAULT_COST.
  B. THE PAPER ENGINE TODAY — 5.51 bps a side equity, 80 crypto, flat.
     PRIMARY SOURCE `adaptive_apex/testing/t1_paper.py` SIDE_COST.
  C. THE REGISTRY AS REGISTERED — per instrument, per size, but Kraken's
     only schedule is TAKER, so crypto resolves to 160.
  D. THE REGISTRY PLUS A MAKER SCHEDULE — the build addendum 360 proposes.
  E. D PLUS FABRIC'S ESTIMATION ERROR — the spread leg carries the
     measured 1.87x median multiplicative error (addendum 333, arm D), so
     this is what the proposed design would REALLY do, not its ideal.

PRE-REGISTERED READING, fixed before the numbers: the false-negative count
is the answer. A model that fails none is correct on this population; a
model that fails many is destroying strategies that the venue would have
let us trade. No model can score below zero, and D cannot beat truth by
construction, so the interesting comparison is A and B against D and E.
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    build_default_registry)

OUT = REPO / "artifacts" / "mc_cost_model_false_negatives.json"

N_STRATEGIES = 100
SEED = 20260923
TOLL_MULTIPLE = 1.0                      # config/hunt_config.yaml
AS_OF = "2026-09-23"

#: Kraken, MEASURED live 2026-09-23 (addendum 360), bps per side.
KRAKEN_MAKER_NOW = 40.0
KRAKEN_TAKER_NOW = 80.0

#: The creation judge's flat constants, round trip. PRIMARY SOURCE
#: scripts/loop_background.py.
JUDGE_FLAT_RT = {"crypto": 160.0, "forex": 4.0, "equity": 11.02}

#: The paper engine's flat constants, per side. PRIMARY SOURCE
#: adaptive_apex/testing/t1_paper.py SIDE_COST.
PAPER_SIDE = {"equity": 5.51, "crypto": 80.0, "forex": 5.51}

#: Fabric's spread-estimate error. DERIVED FROM DATA (addendum 333, arm D):
#: lognormal sigma solved so the median multiplicative error is 1.87x.
EST_LOGNORMAL_SIGMA = 0.928

#: The nine priceable instruments, with the size to trade and the share
#: price a per-share schedule needs. Equity sizes are the measured cost
#: minima (addendum 332, arm 4). ISUS and the fx crosses carry no impact
#: term, so their curve has no interior minimum (addendum 361) — a mid-grid
#: size is used and the limitation is restated in the output.
QUALIFIED = (
    ("BTC-USD",      "crypto",  1_000.0, None),
    ("AMD.US",       "equity", 12_171.0, 459.61),
    ("CHRW.US",      "equity",  4_947.0, 152.84),
    ("AIQUY.US",     "equity",  2_011.0,  16.39),
    ("ATEYY.US",     "equity",  1_489.0,  20.05),
    ("ISUS",         "equity",  5_000.0, None),
    ("CHFSGD.FOREX", "forex",   5_000.0, None),
    ("CHFZAR.FOREX", "forex",   5_000.0, None),
    ("MXNZAR.FOREX", "forex",   5_000.0, None),
)

#: How far above true cost a planted strategy's capture sits. CHOSEN A
#: PRIORI, UNRULED: lognormal with a median of +30%, so the population
#: spans strategies that barely clear their true cost and strategies that
#: clear it several times over. A margin distribution that started high
#: would hide every false negative by construction, which is the failure
#: mode this constant is chosen to avoid.
MARGIN_MEDIAN = 0.30
MARGIN_SIGMA = 0.90


def schedule_for(reg, inst: str):
    for s in reg._schedules:
        if s.instrument_id == inst:
            return s
    return None


def registry_rt_bps(reg, inst: str, size: float, price: float | None,
                    *, spread_override: float | None = None,
                    commission_override_bps: float | None = None) -> float | None:
    """Round-trip cost from the registry's OWN price(), both legs. Optional
    overrides replace the spread leg (fabric's estimate) or the commission
    leg (a maker rate) without touching anything else."""
    s = schedule_for(reg, inst)
    if s is None:
        return None
    total = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        try:
            p = s.price(side, size, price)
        except Exception:
            return None
        for name, amt in p.items():
            if name == "spread_cost" and spread_override is not None:
                total += spread_override
            elif name == "commission" and commission_override_bps is not None:
                total += commission_override_bps
            else:
                total += amt.bps
    return total


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    reg = build_default_registry()

    # ---- the truth table: cheapest cost the venue would really charge ----
    truth: dict[str, dict] = {}
    for inst, cls, size, price in QUALIFIED:
        if cls == "crypto":
            best = 2 * KRAKEN_MAKER_NOW
            taker = 2 * KRAKEN_TAKER_NOW
            registered = taker
        else:
            best = registry_rt_bps(reg, inst, size, price)
            taker = best
            registered = best
        if best is None:
            continue
        truth[inst] = {"class": cls, "size_usd": size, "share_price": price,
                       "true_rt_bps": best, "taker_rt_bps": taker,
                       "registered_rt_bps": registered}

    insts = list(truth)

    # ---- plant 100 strategies, ALL eligible by construction ----
    strategies = []
    for i in range(N_STRATEGIES):
        inst = insts[i % len(insts)]
        t = truth[inst]
        margin = MARGIN_MEDIAN * math.exp(rng.gauss(0.0, MARGIN_SIGMA))
        capture = t["true_rt_bps"] * (1.0 + margin)
        est_spread_mult = math.exp(rng.gauss(0.0, EST_LOGNORMAL_SIGMA))
        strategies.append({
            "instrument": inst, "class": t["class"],
            "size_usd": t["size_usd"], "share_price": t["share_price"],
            "true_rt_bps": t["true_rt_bps"],
            "capture_bps_per_trip": capture,
            "margin_over_true_cost": margin,
            "est_spread_multiplier": est_spread_mult,
        })

    # sanity: every planted strategy must be eligible against truth
    assert all(s["capture_bps_per_trip"] > TOLL_MULTIPLE * s["true_rt_bps"]
               for s in strategies), "a planted strategy is not eligible"

    # ---- the models ----
    def model_a(s):                       # creation judge today
        return JUDGE_FLAT_RT[s["class"]]

    def model_b(s):                       # paper engine today
        return 2 * PAPER_SIDE[s["class"]]

    def model_c(s):                       # registry as registered (taker)
        if s["class"] == "crypto":
            return 2 * KRAKEN_TAKER_NOW
        return registry_rt_bps(reg, s["instrument"], s["size_usd"],
                               s["share_price"])

    def model_d(s):                       # registry + a maker schedule
        if s["class"] == "crypto":
            return 2 * KRAKEN_MAKER_NOW
        return registry_rt_bps(reg, s["instrument"], s["size_usd"],
                               s["share_price"])

    def model_e(s):                       # D + fabric's estimation error
        if s["class"] == "crypto":
            return 2 * KRAKEN_MAKER_NOW
        sch = schedule_for(reg, s["instrument"])
        est = sch.spread_bps * s["est_spread_multiplier"]
        return registry_rt_bps(reg, s["instrument"], s["size_usd"],
                               s["share_price"], spread_override=est)

    MODELS = (
        ("A_creation_judge_flat_today", model_a,
         "one flat constant per class (loop_background CLASS_COST)"),
        ("B_paper_engine_flat_today", model_b,
         "5.51 bps/side equity, 80 crypto (asset_access SIDE_COST_BY_CLASS; t1_paper SIDE_COST deleted by G13)"),
        ("C_registry_as_registered_taker", model_c,
         "per instrument and size; Kraken's only schedule is TAKER"),
        ("D_registry_plus_maker_schedule", model_d,
         "as C but crypto at the MEASURED maker rate (the proposed build)"),
        ("E_D_plus_fabric_estimation_error", model_e,
         "as D with the spread leg carrying the measured 1.87x error"),
    )

    results: dict = {}
    for name, fn, basis in MODELS:
        failed = [s for s in strategies
                  if not (s["capture_bps_per_trip"] > TOLL_MULTIPLE * fn(s))]
        by_cls = collections.Counter(s["class"] for s in failed)
        by_inst = collections.Counter(s["instrument"] for s in failed)
        results[name] = {
            "false_negatives": len(failed),
            "false_negative_pct": 100.0 * len(failed) / N_STRATEGIES,
            "passed": N_STRATEGIES - len(failed),
            "by_class": dict(by_cls), "by_instrument": dict(by_inst),
            "basis": basis,
        }

    # ---- sensitivity: truth at TAKER instead of maker ----
    taker_truth = []
    for s in strategies:
        t = truth[s["instrument"]]
        if s["class"] != "crypto":
            taker_truth.append(s)
            continue
        if s["capture_bps_per_trip"] > TOLL_MULTIPLE * t["taker_rt_bps"]:
            taker_truth.append(s)          # still eligible under taker truth
    sens: dict = {}
    for name, fn, _ in MODELS:
        failed = [s for s in taker_truth
                  if not (s["capture_bps_per_trip"] > TOLL_MULTIPLE * fn(s))]
        sens[name] = {"eligible_population": len(taker_truth),
                      "false_negatives": len(failed),
                      "false_negative_pct":
                          100.0 * len(failed) / max(len(taker_truth), 1)}

    out = {
        "question": "of 100 strategies that ARE pass-worthy, how many does "
                    "our cost modelling fail?",
        "n_strategies": N_STRATEGIES, "seed": SEED, "as_of": AS_OF,
        "toll_multiple": TOLL_MULTIPLE,
        "truth_definition": "the cheapest cost the venue would actually "
                            "charge this account today: Kraken MAKER at the "
                            "current rung for crypto (measured), the "
                            "registry's own price() elsewhere",
        "truth_table": truth, "results": results,
        "sensitivity_truth_at_taker": sens,
        "strategies": strategies,
    }
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(out, indent=1), OUT)

    # ------------------------------------------------------------- words
    print("100 STRATEGIES THAT ARE ALL PASS-WORTHY BY CONSTRUCTION")
    print("  every planted strategy's capture EXCEEDS the true cost of")
    print("  trading it, so every FAILURE below is a FALSE NEGATIVE.")
    print()
    print("  TRUTH = the cheapest cost the venue would really charge today:")
    for inst, t in truth.items():
        extra = (f"   (taker would be {t['taker_rt_bps']:.2f})"
                 if t["class"] == "crypto" else "")
        print(f"    {inst:<14} {t['class']:<7} USD {t['size_usd']:>8,.0f}"
              f"   {t['true_rt_bps']:>7.2f} bps RT{extra}")
    print()
    print(f"  {'model':<36} {'FAILED':>7} {'of 100':>8}   where")
    for name, _, basis in MODELS:
        r = results[name]
        where = ", ".join(f"{k} {v}" for k, v in sorted(r["by_class"].items())) or "none"
        print(f"  {name:<36} {r['false_negatives']:>7} "
              f"{r['false_negative_pct']:>7.0f}%   {where}")
    print()
    print("  PASS-WORTHY STRATEGIES KILLED, by instrument, under today's")
    print("  creation judge:")
    for k, v in sorted(results["A_creation_judge_flat_today"]
                       ["by_instrument"].items(), key=lambda x: -x[1]):
        print(f"    {k:<14} {v}")
    print()
    print("  SENSITIVITY — if maker is NOT reachable and truth is TAKER:")
    for name, _, _ in MODELS:
        s = sens[name]
        print(f"    {name:<36} {s['false_negatives']:>3} of "
              f"{s['eligible_population']:>3} eligible "
              f"({s['false_negative_pct']:>5.1f}%)")
    print()
    print("  NOTE: ISUS and the three fx crosses carry no impact term, so")
    print("  their cost curve has no interior minimum (addendum 361). A")
    print("  mid-grid size is used; their true cost is not a curve bottom.")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
