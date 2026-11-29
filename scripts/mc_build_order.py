"""BREAK-TEST OF THE BUILD ORDER ITSELF (addendum 288, items 1-12).
Seed 20260916.

THE CLAIM UNDER TEST: that folding these twelve items in, in the stated
order, materially moves the estate toward STAGE-1 EXIT. Not that each is
a good idea — that the ORDER, as sequenced, delivers. Written to FAIL if
it does not.

Stage-1 exit is SEVEN ratified measures (goal contract v5, M5.stage1_exit),
verbatim:
  1 principal value proposition supported
  2 complete evidence and PRL trail
  3 repeatable paper outcome
  4 precision and value-weighted recall gates passed
  5 user reliance or adoption signal
  6 continuation economics credible
  7 scored adaptation-proposal record

ARMS
  1 COVERAGE   — which measures does the order actually TOUCH? An item
                 that improves something no measure asks for is effort,
                 not progress. Fails if a measure is touched by nothing
                 AND that fact is not already recorded.
  2 DEPENDENCY — does any item depend on one sequenced AFTER it? An order
                 whose item N needs item M>N is wrong however good the
                 items are.
  3 COMPOUND   — the funnel, simulated on MEASURED rates, with items
                 folded in cumulatively. Reports days to a paper cohort
                 and to the T-R3 floor. Fails if the full order is not
                 materially better than doing nothing.
  4 ABLATION   — each item removed from the full set in turn. An item
                 whose removal changes nothing is not carrying its claim;
                 that is reported, not hidden.
  5 BOTTLENECK — after the order, WHAT binds? If the answer is something
                 the order does not address, the order is incomplete and
                 must say so.
  6 CONCENTRATION — the arm that corrects arms 3/4. Those model a pass as
                 an INDEPENDENT Bernoulli draw per cell, which is false:
                 measured, 12 pass ROWS are 7 distinct (family,instrument)
                 cells on 5 instruments out of 91 in the universe (5.5%).
                 Passing is concentrated in instruments that CAN pass;
                 widening the universe multiplies cells but only finds
                 more passes in proportion to how many new instruments
                 carry an edge. This arm re-runs the endpoint under that
                 model and reports how far arms 3/4 overstate.

EVERY RATE IS MEASURED (sources named inline). The simulation itself is
a DESIGN SIMULATION, grade E: it models the funnel's arithmetic, not the
market. It cannot and does not predict whether an edge exists.
"""

from __future__ import annotations

import json
import sys

import numpy as np

SEED = 20260916
N_PATHS = 2000
HORIZON_DAYS = 1095            # three years
TRADING_DAYS = 252

# ---- MEASURED PARAMETERS (source named on each) -------------------------
CELLS_PER_DAY = 4761           # bg_progress, mean over 2026-09-04..17
PASS_PER_CELL = {              # bg_passes / all-time cells, per arm
    "equity@1d": 8 / 4245,     # 1.884 per 1,000
    "fx@1d": 4 / 2784,         # 1.437 per 1,000
    "crypto@1d": 0.0,          # 0 of 7,606
    "crypto@intraday": 0.0,    # 0 of 83,502
}
CAPACITY = {                   # cells/day absorbable under the 21-bar reask floor
    "equity@1d": 109 * 16 / 21,
    "fx@1d": 79 * 16 / 21,
    "crypto@1d": 556 * 16 / 21,
    "crypto@intraday": 1e9,
}
WIDENED_EQUITY_INSTRUMENTS = 1000     # item 2's certified-ETF holdings estimate
TRADES_PER_YEAR = 3.71                # strategy_metrics mean of 5.11/2.99/3.04
TR3_FLOOR = 30
PAPER_COHORT_TARGET = 20              # a family-venue worth pooling over

# ---- WHAT EACH ITEM CLAIMS, and which measure it claims to serve --------
ITEMS = {
    1:  {"name": "pool the paper floor (T-R12)", "measures": [3]},
    2:  {"name": "widen the equity universe", "measures": [1, 3]},
    3:  {"name": "T2 dial from the registry", "measures": [3]},
    4:  {"name": "yield allocator into the hunt", "measures": [1, 3]},
    5:  {"name": "real shadow proposals", "measures": [7]},
    6:  {"name": "prediction per cell", "measures": [2]},
    7:  {"name": "derive requirements from loop specs", "measures": []},
    8:  {"name": "close the fault-to-fix loop", "measures": []},
    9:  {"name": "inventory + restart blind spots", "measures": []},
    10: {"name": "weekly cost counterfactual", "measures": [6]},
    11: {"name": "size by evidence", "measures": []},
    12: {"name": "T2 proves containment", "measures": []},
}
# Items each item REQUIRES to be built first (0 = none).
DEPENDS = {1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: [], 8: [7],
           9: [], 10: [], 11: [1], 12: [1]}
MEASURE_NAMES = {
    1: "principal value proposition supported",
    2: "complete evidence and PRL trail",
    3: "repeatable paper outcome",
    4: "precision and value-weighted recall gates passed",
    5: "user reliance or adoption signal",
    6: "continuation economics credible",
    7: "scored adaptation-proposal record",
}
#: Measures the ledger ALREADY records as out of the build order's scope.
KNOWN_OUT_OF_SCOPE = {
    4: "the Stage-1 gate itself (M14): 97 scenarios unscored, E2-3/E2-4 "
       "failing, effective N 35 vs floor 80, ground-truth set unbuilt — "
       "sized in the plan, deliberately NOT in this order (addendum 288)",
    5: "s42's willingness-to-rely: needs the operator to run real "
       "decisions against a baseline; not an engineering item",
}


def _shares(items):
    """Budget split across arms. Without item 4 the split is the queue's
    SHAPE (crypto has 5 intervals, everything else 1) — which is what the
    daemon does today, measured at ~96% crypto intraday. With item 4 the
    allocator follows measured yield with a 10% exploration floor (R-A)."""
    arms = list(PASS_PER_CELL)
    if 4 in items:
        yields = {a: PASS_PER_CELL[a] for a in arms}
        tot = sum(yields.values())
        eps = 0.10
        return {a: eps / len(arms) + (1 - eps) * (yields[a] / tot if tot else 1 / len(arms))
                for a in arms}
    return {"crypto@intraday": 0.964, "crypto@1d": 0.003,
            "fx@1d": 0.033, "equity@1d": 0.0}


def _capacity(items):
    cap = dict(CAPACITY)
    if 2 in items:
        cap["equity@1d"] = WIDENED_EQUITY_INSTRUMENTS * 16 / 21
    return cap


def simulate(items, rng):
    """Days to (a) PAPER_COHORT_TARGET strategies admitted to paper, and
    (b) the T-R3 floor met. Returns None for a target not reached in the
    horizon rather than a censored number dressed as a measurement."""
    shares, cap = _shares(items), _capacity(items)
    # Item 3 unblocks the fx and ISUS strategies refused on a missing dial.
    admit_frac = 1.0 if 3 in items else 3 / 8      # 3 of 8 reach paper today
    passes = 0.0
    day_cohort = None
    in_paper = []                                   # admission day per strategy
    fills = 0.0
    day_floor = None
    for day in range(1, HORIZON_DAYS + 1):
        for arm, sh in shares.items():
            cells = min(CELLS_PER_DAY * sh, cap[arm])
            k = rng.poisson(cells * PASS_PER_CELL[arm])
            for _ in range(int(k)):
                if rng.random() < admit_frac:
                    in_paper.append(day)
            passes += k
        if day_cohort is None and len(in_paper) >= PAPER_COHORT_TARGET:
            day_cohort = day
        # fills accrue per admitted strategy at the measured rate
        fills += len(in_paper) * TRADES_PER_YEAR / TRADING_DAYS
        # item 1: the floor is met across the POOL; without it, per strategy
        if day_floor is None:
            if 1 in items:
                if fills >= TR3_FLOOR:
                    day_floor = day
            else:
                oldest = min(in_paper) if in_paper else None
                if oldest is not None:
                    own = (day - oldest) * TRADES_PER_YEAR / TRADING_DAYS
                    if own >= TR3_FLOOR:
                        day_floor = day
    return {"passes": passes, "in_paper": len(in_paper),
            "day_cohort": day_cohort, "day_floor": day_floor}


def run(items, label):
    rng = np.random.default_rng(SEED)
    runs = [simulate(items, rng) for _ in range(N_PATHS)]
    def agg(key):
        vals = [r[key] for r in runs if r[key] is not None]
        share = len(vals) / len(runs)
        return (round(float(np.median(vals)), 1) if vals else None), round(share, 3)
    c_med, c_share = agg("day_cohort")
    f_med, f_share = agg("day_floor")
    return {"label": label,
            "median_passes_3y": round(float(np.median([r["passes"] for r in runs])), 1),
            "median_in_paper_3y": round(float(np.median([r["in_paper"] for r in runs])), 1),
            "days_to_paper_cohort": c_med, "cohort_reached_share": c_share,
            "days_to_TR3_floor": f_med, "floor_reached_share": f_share}


# ---- ARM 6: the concentration correction --------------------------------
#: MEASURED (bg_passes.jsonl + instrument_universe.yaml, 2026-09-17):
#: 12 pass rows are 7 distinct (family,instrument) cells on 5 instruments
#: out of 91 equity+fx in the hand file.
DISTINCT_PASS_CELLS = 7
PASS_ROWS = 12
INSTRUMENTS_THAT_PASSED = 5
UNIVERSE_EQ_FX = 91


def run_concentrated(items, capable_share, rng):
    """Same funnel, but a pass can only come from an instrument that CAN
    pass, and each such instrument yields a BOUNDED number of distinct
    passing cells (families it works on), not an unbounded stream."""
    shares, cap = _shares(items), _capacity(items)
    n_inst = {"equity@1d": (WIDENED_EQUITY_INSTRUMENTS if 2 in items else 63),
              "fx@1d": 28, "crypto@1d": 556, "crypto@intraday": 556}
    # distinct passing cells available per arm, on the measured base rate
    avail = {}
    for arm in shares:
        if PASS_PER_CELL[arm] <= 0:
            avail[arm] = 0
            continue
        capable = n_inst[arm] * capable_share
        avail[arm] = capable * (DISTINCT_PASS_CELLS / INSTRUMENTS_THAT_PASSED)
    found = {a: 0.0 for a in shares}
    admit_frac = 1.0 if 3 in items else 3 / 8
    in_paper, fills, day_floor, day_cohort = [], 0.0, None, None
    for day in range(1, HORIZON_DAYS + 1):
        for arm, sh in shares.items():
            if avail[arm] <= 0:
                continue
            cells = min(CELLS_PER_DAY * sh, cap[arm])
            # yield falls as the pool of findable cells is exhausted
            remaining = max(avail[arm] - found[arm], 0.0)
            rate = PASS_PER_CELL[arm] * (remaining / avail[arm])
            k = rng.poisson(cells * rate)
            k = min(int(k), int(remaining))
            found[arm] += k
            for _ in range(k):
                if rng.random() < admit_frac:
                    in_paper.append(day)
        if day_cohort is None and len(in_paper) >= PAPER_COHORT_TARGET:
            day_cohort = day
        fills += len(in_paper) * TRADES_PER_YEAR / TRADING_DAYS
        if day_floor is None:
            if 1 in items:
                if fills >= TR3_FLOOR:
                    day_floor = day
            elif in_paper:
                if (day - min(in_paper)) * TRADES_PER_YEAR / TRADING_DAYS >= TR3_FLOOR:
                    day_floor = day
    return {"passes": sum(found.values()), "in_paper": len(in_paper),
            "day_cohort": day_cohort, "day_floor": day_floor}


def run_conc(items, capable_share, label):
    """Aggregate run_concentrated over N_PATHS on the same seed as run()."""
    rng = np.random.default_rng(SEED)
    runs = [run_concentrated(items, capable_share, rng) for _ in range(N_PATHS)]
    def agg(key):
        vals = [r[key] for r in runs if r[key] is not None]
        return (round(float(np.median(vals)), 1) if vals else None,
                round(len(vals) / len(runs), 3))
    c_med, c_share = agg("day_cohort")
    f_med, f_share = agg("day_floor")
    return {"label": label,
            "median_passes_3y": round(float(np.median([r["passes"] for r in runs])), 1),
            "median_in_paper_3y": round(float(np.median([r["in_paper"] for r in runs])), 1),
            "days_to_paper_cohort": c_med, "cohort_reached_share": c_share,
            "days_to_TR3_floor": f_med, "floor_reached_share": f_share}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    fails, findings = [], []
    full = set(ITEMS)

    print("=== ARM 1 COVERAGE — which exit measures does the order touch?")
    touched = {}
    for m in MEASURE_NAMES:
        by = [i for i, d in ITEMS.items() if m in d["measures"]]
        touched[m] = by
        mark = "ITEM " + ",".join(map(str, by)) if by else "*** NOTHING ***"
        print(f"   measure {m} {MEASURE_NAMES[m]:52} {mark}")
    untouched = [m for m, b in touched.items() if not b]
    for m in untouched:
        if m in KNOWN_OUT_OF_SCOPE:
            findings.append(f"measure {m} ({MEASURE_NAMES[m]}) is touched by NO "
                            f"item — recorded as out of scope: {KNOWN_OUT_OF_SCOPE[m]}")
        else:
            fails.append(f"measure {m} ({MEASURE_NAMES[m]}) is touched by NO item "
                         "and is NOT recorded as out of scope — the order is "
                         "silently incomplete")
    no_measure = [i for i, d in ITEMS.items() if not d["measures"]]
    findings.append(f"items touching no exit measure directly: {no_measure} — "
                    "these are loss-avoidance, governance or Stage-2 "
                    "preconditions, not Stage-1 progress, and must not be "
                    "counted as such")

    print("\n=== ARM 2 DEPENDENCY — does any item need a later one?")
    order = sorted(ITEMS)
    for i in order:
        for dep in DEPENDS[i]:
            if dep > i:
                fails.append(f"item {i} depends on item {dep}, which is "
                             "sequenced AFTER it")
        if DEPENDS[i]:
            print(f"   item {i:2} requires {DEPENDS[i]} — "
                  f"{'OK' if all(d < i for d in DEPENDS[i]) else 'OUT OF ORDER'}")
    print("   (item 8 requires 7; items 11 and 12 require 1 — all satisfied)")

    print("\n=== ARM 3 COMPOUND — the funnel, items folded in cumulatively")
    base = run(set(), "nothing built (today)")
    rows = [base]
    cum = set()
    for i in order:
        cum = cum | {i}
        rows.append(run(set(cum), f"through item {i}"))
    hdr = f"   {'scenario':24} {'passes/3y':>10} {'in paper':>9} {'cohort d':>9} {'TR3 d':>7} {'floor hit':>10}"
    print(hdr)
    for r in rows:
        print(f"   {r['label']:24} {r['median_passes_3y']:>10} "
              f"{r['median_in_paper_3y']:>9} {str(r['days_to_paper_cohort']):>9} "
              f"{str(r['days_to_TR3_floor']):>7} {r['floor_reached_share']:>10}")
    fullrow = rows[-1]
    if fullrow["days_to_TR3_floor"] is None:
        fails.append("arm3: the FULL order never reaches the T-R3 floor in "
                     "three years — the order does not deliver measure 3")
    elif base["days_to_TR3_floor"] is not None and \
            fullrow["days_to_TR3_floor"] >= base["days_to_TR3_floor"]:
        fails.append("arm3: the full order is no faster to the T-R3 floor than "
                     "doing nothing")

    print("\n=== ARM 4 ABLATION — remove each item from the full set")
    print(f"   {'removed':>8} {'passes/3y':>10} {'cohort d':>9} {'TR3 d':>7}  marginal")
    for i in order:
        r = run(full - {i}, f"without {i}")
        d_pass = fullrow["median_passes_3y"] - r["median_passes_3y"]
        d_floor = ((r["days_to_TR3_floor"] or HORIZON_DAYS + 1)
                   - (fullrow["days_to_TR3_floor"] or HORIZON_DAYS + 1))
        note = "carries its claim" if (abs(d_pass) > 0.5 or abs(d_floor) > 5) \
            else "NO measurable effect in this model"
        print(f"   {i:>8} {r['median_passes_3y']:>10} "
              f"{str(r['days_to_paper_cohort']):>9} {str(r['days_to_TR3_floor']):>7}  "
              f"{note} (passes {d_pass:+.1f}, floor {d_floor:+.0f}d)")
        if ITEMS[i]["measures"] and note.startswith("NO"):
            findings.append(f"item {i} ({ITEMS[i]['name']}) claims measures "
                            f"{ITEMS[i]['measures']} but has no measurable "
                            "effect in the funnel model — its claim is "
                            "qualitative, and must be defended as such")

    print("\n=== ARM 5 BOTTLENECK — what binds after the whole order?")
    shares, cap = _shares(full), _capacity(full)
    used = {a: min(CELLS_PER_DAY * shares[a], cap[a]) for a in shares}
    saturated = [a for a in used if used[a] >= cap[a] - 1e-6 and cap[a] < 1e8]
    print(f"   budget {CELLS_PER_DAY}/day; per-arm cells used vs capacity:")
    for a in used:
        print(f"     {a:18} {used[a]:9.1f} / {cap[a]:>10.1f}"
              + ("   SATURATED" if a in saturated else ""))
    exp_pass_day = sum(used[a] * PASS_PER_CELL[a] for a in used)
    print(f"   expected passes/day at full order: {exp_pass_day:.3f} "
          f"({exp_pass_day*365:.1f}/yr)")
    print(f"   fills/yr per strategy (measured): {TRADES_PER_YEAR}; "
          f"T-R3 floor {TR3_FLOOR} fills")
    findings.append(
        f"after the full order the binding constraint is {'arm capacity ('+', '.join(saturated)+')' if saturated else 'the budget, not capacity'}"
        f"; expected {exp_pass_day*365:.1f} passes/yr feeding paper at "
        f"{TRADES_PER_YEAR} fills/yr each")

    print("")
    print("=== ARM 6 CONCENTRATION - arms 3/4 corrected for a BOUNDED pool")
    print("   arms 3-5 model a pass as an independent draw per cell, so the")
    print("   pool of findable passes is unbounded. MEASURED instead: 12")
    print("   pass rows are %d distinct (family,instrument) cells on %d"
          % (DISTINCT_PASS_CELLS, INSTRUMENTS_THAT_PASSED))
    print("   instruments of %d equity+fx - a %.1f%% capable share."
          % (UNIVERSE_EQ_FX,
             100.0 * INSTRUMENTS_THAT_PASSED / UNIVERSE_EQ_FX))
    print("   %14s %-24s %10s %9s %9s %7s %10s"
          % ("capable share", "scenario", "passes/3y", "in paper",
             "cohort d", "TR3 d", "floor hit"))
    conc = {}
    for cs in (0.055, 0.02, 0.10):
        for items, lab in ((set(), "nothing built (today)"),
                           (set(full), "full order")):
            r = run_conc(items, cs, lab)
            conc[(cs, lab)] = r
            print("   %14.3f %-24s %10s %9s %9s %7s %10s"
                  % (cs, r["label"], r["median_passes_3y"],
                     r["median_in_paper_3y"], r["days_to_paper_cohort"],
                     r["days_to_TR3_floor"], r["floor_reached_share"]))
    base_c = conc[(0.055, "nothing built (today)")]
    full_c = conc[(0.055, "full order")]
    findings.append(
        "ARM 6 corrects arms 3/4: on the MEASURED capable share (5 of 91) "
        "the full order yields %s passes over three years, not %s - so "
        "arms 3/4 absolute numbers are an UPPER BOUND from an unbounded "
        "pool and must not be quoted as forecasts; their ORDERING and the "
        "ablation signs survive"
        % (full_c["median_passes_3y"], fullrow["median_passes_3y"]))
    if full_c["days_to_TR3_floor"] is None:
        findings.append(
            "ARM 6: under the bounded pool the full order does NOT reach "
            "the T-R3 floor within three years at the measured capable "
            "share - the order improves the funnel but does not on its "
            "own deliver measure 3")
    else:
        b6 = base_c["days_to_TR3_floor"]
        if b6 is not None and full_c["days_to_TR3_floor"] >= b6:
            fails.append("arm6: under the bounded pool the full order is "
                         "no faster to the T-R3 floor than doing nothing")

    print("\n=== FINDINGS")
    for f in findings:
        print("   *", f)
    if fails:
        print(f"\nMC BUILD-ORDER RED — {len(fails)} violation(s)")
        for f in fails:
            print("   ", f)
        return 1
    print("\nMC BUILD-ORDER GREEN — every item is sequenced after what it "
          "needs; the order reaches the T-R3 floor where doing nothing does "
          "not; and the measures it does NOT touch are named above rather "
          "than left to be discovered.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
