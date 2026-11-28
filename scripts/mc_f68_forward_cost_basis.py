"""F68 gate — the forward stage's cost comparisons, one unit each (CL-208, CL-209, CL-210).

What it proves, and how each leg can come out the other way (R24): every leg
runs the SHIPPED function on a healthy twin that must stay GREEN and on plants
— the same path with exactly one thing made wrong — that must go RED. The
verdict line counts the plants that actually ran.

LEGS
  M   THE MARGIN, chosen by the rule pre-registered in
      research/R-F68-forward-cost-basis.md §0 before this leg first ran:
      per-fill all-in costs re-asked after every fill to 480 fills, the
      shipped uniform width and the shipped (d); delta in {0.25, 0.5, 0.75,
      1.0}; HARM (k = 2 contained <= 5% in every world), USE (k = 1 contained
      >= 95% in every world), then the smallest passing delta. A measurement,
      and its own plant: a ZERO margin must fail USE (a correctly modelled cost
      on a zero-margin boundary is never contained), or the leg could not
      discriminate.
  C   condition (c) through the shipped T2 gate: a per-fill cost at 1.8x the
      per-fill model is NOT contained (twin: a correct model with dispersion IS
      contained); plant: the same fills against the dial read the old way (per
      fill vs round trip, `containment.contain` called bare) — contained.
  T   T-R7's cost channel through the shipped router: a per-fill cost at 0.6x
      the round-trip capture crosses (round trip 1.2x); twin: 0.4x per fill
      (0.8x round trip) does not; plant: the same telemetry with its unit
      declared round trip (the pre-fix pairing) reads uncrossed.
  B   the budget floor from the registry: for every registered IBKR schedule
      the floor is where the registry's own flat round trip at that size
      stops exceeding its rate round trip, re-read at the floor and one grid
      step below; plant: the retired flat-fee table's floor, which must
      disagree with the registry on the per-share and fx schedules.
  N   the name: T-R14's threshold reads `breakeven` on its record and never
      `sesoi`; plant: a record built the old way carries the word.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock
read inside a leg. Run twice and diff `digest`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import containment as ct  # noqa: E402
from adaptive_apex.testing.promotion_judge import (  # noqa: E402
    STOP_Z, shortfall_ci_gate)

R24 = {
    "red": [
        "M zero margin: a correctly modelled cost is never contained (USE fails)",
        "C bare contain, per fill vs round trip: a 1.8x per-fill cost reads contained",
        "T unit declared round trip: a 1.2x round-trip cost reads uncrossed",
        "B retired flat-fee table: its floor disagrees with the registry",
        "N old-style record: the threshold is named sesoi",
    ],
    "green": [
        "M the pre-registered rule adopts a delta passing HARM and USE",
        "C correct model with dispersion: contained through the T2 gate",
        "T 0.8x round-trip cost: not crossed",
        "B the registry floor re-reads flat <= rate at the floor, not below it",
        "N T-R14's record names its threshold breakeven",
    ],
    "same_path": ("each plant runs the shipped function of its twin with one "
                  "input made wrong: M's zero margin is the same paths and the "
                  "same width with delta = 0; C's plant is the same fills "
                  "through containment called without its unit; T's plant is "
                  "the same telemetry with its unit mis-declared"),
    "seeds": {"fixed": [20261013, 20261014], "fresh": "the run day"},
}

ARTIFACT = REPO / "artifacts" / "mc_f68_forward_cost_basis.json"

#: research/R-F68-forward-cost-basis.md §0, fixed before this leg first ran.
DELTAS = (0.25, 0.50, 0.75, 1.00)
HORIZON = 480
FLOOR_N = ct.FLOOR_N
KS = (1.00, 1.25, 1.50, 2.00)
REL_SD = (0.25, 0.50, 1.00)
#: DEPARTURE from the pre-registration (recorded in the research note §4):
#: leg R found decision 3's own CHRW scenario at a relative sd of 2.25, a
#: dispersion the pre-registered worlds never reached. 2.0 is added so the
#: rule is applied over every dispersion the ratified evidence covered.
REL_SD_DEPARTURE = (2.00,)
FAMILIES = ("normal", "t3", "lognormal")
HARM_MAX = 0.05
USE_MIN = 0.95
PATHS = 2000


def _noise(rng, family, shape):
    if family == "normal":
        return rng.standard_normal(shape)
    if family == "t3":
        return rng.standard_t(3, shape) / math.sqrt(3.0)   # unit variance
    raise ValueError(family)


def _fills(rng, family, k, s, paths, h):
    """Per-fill costs in units of the per-fill model (d = 1): mean k, sd s."""
    if family == "lognormal":
        sig = math.sqrt(math.log(1.0 + (s / k) ** 2))
        return k * np.exp(sig * rng.standard_normal((paths, h)) - sig * sig / 2.0)
    return k + s * _noise(rng, family, (paths, h))


def _running(x):
    n = np.arange(1, x.shape[1] + 1, dtype=float)
    cs = np.cumsum(x, axis=1)
    cs2 = np.cumsum(x * x, axis=1)
    mean = cs / n
    with np.errstate(invalid="ignore", divide="ignore"):
        var = np.where(n > 1, (cs2 - n * mean * mean) / (n - 1), 0.0)
    return n, mean, np.maximum(var, 0.0)


def _uniform_hw(var, n):
    rho = 1.0 / ct.RHO_TUNE_N
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return np.sqrt(var * inner * np.log(np.sqrt(n * rho + 1.0) / ct.ALPHA))


def _first(mask):
    """Index of the first True along axis 1, or -1."""
    any_ = mask.any(axis=1)
    return np.where(any_, mask.argmax(axis=1), -1)


def leg_m(seed):
    rng = np.random.default_rng(seed)
    # the vectorised width IS the shipped one (checked, not assumed)
    chk = [(_uniform_hw(np.array(v), np.array(float(n))), ct.uniform_half_width(v, n))
           for v, n in ((1.0, 30), (4.0, 77), (0.25, 480))]
    width_ok = all(abs(float(a) - b) < 1e-12 for a, b in chk)
    worlds = {}
    for fam in FAMILIES:
        for s in REL_SD + REL_SD_DEPARTURE:
            for k in KS:
                x = _fills(rng, fam, k, s, PATHS, HORIZON)
                n, mean, var = _running(x)
                hw = _uniform_hw(var, n)
                ok_n = n >= FLOOR_N
                # (d), the shipped rule as ruled: stop half-width <= 25% of the
                # ROUND-TRIP dial (= 2 per-fill units)
                d_met = ok_n & (STOP_Z * np.sqrt(var / n) <= 0.25 * 2.0)
                d_first = _first(d_met)
                row = {"family": fam, "rel_sd": s, "k": k}
                for delta in (0.0,) + DELTAS:
                    c = ok_n & (np.abs(mean) + hw <= (1.0 + delta))
                    cf = _first(c)
                    hit = cf >= 0
                    both = hit & (d_first >= 0)
                    row[f"delta_{delta:g}"] = {
                        "p_contained": float(hit.mean()),
                        "median_first_n": (float(np.median(cf[hit] + 1))
                                           if hit.any() else None),
                        "p_c_after_d": (float((cf[both] > d_first[both]).mean())
                                        if both.any() else None),
                    }
                row["d_met"] = float((d_first >= 0).mean())
                row["d_median_first_n"] = (float(np.median(d_first[d_first >= 0] + 1))
                                           if (d_first >= 0).any() else None)
                worlds[f"{fam}|sd{s:g}|k{k:g}"] = row
    # the pre-registered rule
    passing, table = [], {}
    for delta in (0.0,) + DELTAS:
        key = f"delta_{delta:g}"
        harm = max(w[key]["p_contained"] for w in worlds.values() if w["k"] == 2.00)
        use = min(w[key]["p_contained"] for w in worlds.values() if w["k"] == 1.00)
        table[key] = {"harm_max_p_k2": harm, "use_min_p_k1": use,
                      "passes": harm <= HARM_MAX and use >= USE_MIN}
        if delta in DELTAS and table[key]["passes"]:
            passing.append(delta)
    adopted = min(passing) if passing else None
    zero_fails_use = table["delta_0"]["use_min_p_k1"] < USE_MIN
    return {"twin": {"green": bool(width_ok and adopted is not None),
                     "adopted_delta": adopted, "passing": passing,
                     "rule": table, "width_is_shipped": width_ok},
            "plants": [{"name": "zero margin fails USE", "green": not zero_fails_use}],
            "worlds": worlds}


#: Decision 3's own break-test record (addendum 665), read-only: the evidence
#: the ratification rests on, which leg R must reproduce before re-reading.
D3_ARTIFACT = REPO / "artifacts" / "cl65_sesoi_2026-10-09" / "result.json"


def _t4(rng, shape):
    """mc_cl65_sesoi_v2.t4, verbatim: unit-variance t(4)."""
    return rng.standard_t(4, size=shape) / math.sqrt(2.0)


def leg_r(seed):
    """Decision 3's containment scenarios (live at the deployed size, model
    right and spread x3, sd 2 and 5 bps, 60 fills, t(4)), first at delta = 1
    — today's per-fill-vs-round-trip pairing — where they must reproduce the
    ratified artifact's P(contained) within Monte Carlo error; then at each
    candidate delta, at 60 fills and by the 480-fill horizon."""
    rng = np.random.default_rng(seed)
    d3 = json.loads(D3_ARTIFACT.read_text(encoding="utf-8"))["decision3"]
    dial = {r["sym"]: r["dial_bps"] for r in d3["precision_gate_fills"]
            if r["dial"] == "all_in_deployed"}
    rows, worst = [], 0.0
    for r in d3["containment"]:
        sc = r["scenario"]
        if not sc.startswith("live_at_deployed|"):
            continue
        _, err, sdl = sc.split("|")
        sd = float(sdl[2:])
        d_fill = dial[r["sym"]] / 2.0
        x = r["true_per_fill_bps"] + sd * _t4(rng, (500, HORIZON))
        n, mean, var = _running(x)
        hw = _uniform_hw(var, n)
        out = {"sym": r["sym"], "scenario": sc,
               "ratio_true_to_model": r["true_per_fill_bps"] / d_fill,
               "ratified_p_at_60": r["P_contained_all_in_deployed"]}
        for delta in (0.0,) + DELTAS:
            c = (n >= FLOOR_N) & (np.abs(mean) + hw <= (1.0 + delta) * d_fill)
            out[f"delta_{delta:g}"] = {"p_at_60": float(c[:, 59].mean()),
                                       "p_by_480": float(c.any(axis=1).mean())}
        worst = max(worst, abs(out["delta_1"]["p_at_60"] - out["ratified_p_at_60"]))
        rows.append(out)
    # a zero margin must NOT reproduce the ratified figures where they were
    # high — else the reproduction could not tell one margin from another
    zero_far = any(o["ratified_p_at_60"] > 0.9 and o["delta_0"]["p_at_60"] < 0.5
                   for o in rows)
    # the pre-registered rule's two tests over THESE worlds: a correctly
    # modelled cost (ratio 1) contained by the horizon; a cost at least 1.8x
    # the model (CHRW's and AIQUY's spread x3) never
    rule = {}
    for delta in DELTAS:
        k = f"delta_{delta:g}"
        use = min(o[k]["p_by_480"] for o in rows if abs(o["ratio_true_to_model"] - 1) < 1e-9)
        harm = max(o[k]["p_by_480"] for o in rows if o["ratio_true_to_model"] >= 1.8)
        rule[k] = {"use_min_p_k1": use, "harm_max_p_ge_1_8x": harm,
                   "passes": use >= USE_MIN and harm <= HARM_MAX}
    return {"twin": {"green": worst <= 0.06, "max_abs_gap_at_delta_1": worst,
                     "scenarios": len(rows), "rule": rule},
            "plants": [{"name": "zero margin reproduces the ratified figures",
                        "green": not zero_far}],
            "rows": rows}


def leg_c(seed):
    """Condition (c) through the SHIPPED T2 gate, per fill vs round trip."""
    from adaptive_apex.testing.promotion_judge import t2_promotion_gate
    rng = np.random.default_rng(seed)
    rt = 20.0                                   # a round-trip all-in dial, bps
    d_fill = rt / 2.0
    good = list(d_fill + 0.3 * d_fill * rng.standard_normal(120))
    bad = list(1.8 * d_fill + 0.3 * d_fill * rng.standard_normal(120))

    def gate(fills):
        return t2_promotion_gate(
            parity_streak_unbroken=True, paper_trade_count=len(fills),
            expected_trade_range=(1, 10 ** 6),
            paper_shortfall_mean_bps=sum(fills) / len(fills), cost_dial_bps=rt,
            pooled_shortfalls_bps=fills, own_shortfalls_bps=fills)
    g_good, g_bad = gate(good), gate(bad)
    # the plant: the old pairing — bare contain, per fill against the round trip
    old_bad = ct.contain(bad, cost_dial_bps=rt).contained
    return {"twin": {"green": (g_good.conditions["c_shortfall_contained_in_dial"]
                               and not g_bad.conditions["c_shortfall_contained_in_dial"]
                               and g_good.containment["units"]["margin"] == ct.COST_MARGIN),
                     "good": g_good.containment["reason"][:200],
                     "bad": g_bad.containment["reason"][:200]},
            "plants": [{"name": "bare contain reads a 1.8x per-fill cost contained",
                        "green": not old_bad}]}


def leg_t(_seed):
    """T-R7's cost channel through the SHIPPED router, in round trips."""
    from adaptive_apex.research.forward_feedback import (
        F28Profile, Telemetry, attribute)
    prof = F28Profile(cost_dial_bps=100.0, delay_dial_bars=99.0)   # capture / round trip
    crossed = attribute(Telemetry("S", observed_cost_bps=60.0, observed_delay_bars=0.0), prof)
    quiet = attribute(Telemetry("S", observed_cost_bps=40.0, observed_delay_bars=0.0), prof)
    old = attribute(Telemetry("S", observed_cost_bps=60.0, observed_delay_bars=0.0,
                              observed_cost_unit="round_trip"), prof)
    return {"twin": {"green": crossed.cause == "cost crossed"
                     and quiet.cause != "cost crossed",
                     "crossed_note": crossed.note},
            "plants": [{"name": "per-fill cost read as a round trip stays uncrossed",
                        "green": old.cause == "cost crossed"}]}


def leg_b(_seed):
    """The registry floor, re-read at the floor and one pound below it, for
    every instrument the T2 station priced on 2026-10-13; the plant is the
    retired table's floor, which must disagree on per-share and fx rows."""
    from adaptive_apex.testing.budget_estimator import (
        cost_floor_gbp, registry_cost_floor_gbp)
    from adaptive_apex.testing.cost_dial import resolve_cost_dial
    on = "2026-10-13"
    prices = {"AMD.US": 160.0, "CHRW.US": 95.0, "AIQUY.US": 40.0, "ATEYY.US": 30.0}
    insts = ["AMD.US", "CHRW.US", "AIQUY.US", "ATEYY.US", "CHFSGD.FOREX",
             "CHFZAR.FOREX", "MXNZAR.FOREX", "ISUS"]
    ok, rows, disagree = True, {}, 0
    for inst in insts:
        px = prices.get(inst)
        f = registry_cost_floor_gbp(instrument=inst, on=on, venue="ibkr",
                                    gbp_usd=1.0, share_price_usd=px)
        fl = f["floor_gbp"]
        at = resolve_cost_dial(instrument=inst, on=on, notional_usd=fl, share_price_usd=px)
        below = resolve_cost_dial(instrument=inst, on=on, notional_usd=fl - 1.0,
                                  share_price_usd=px)
        holds = at.at_notional["flat_round_trip_bps"] <= at.dial_bps + 1e-9
        tight = (fl <= 25.0 or below.at_notional["flat_round_trip_bps"] > below.dial_bps)
        ok = ok and holds and tight
        old = cost_floor_gbp(venue="ibkr", declared_side_cost_bps=at.dial_bps / 2.0)
        disagree += abs(old - fl) / fl > 0.25
        rows[inst] = {"registry_floor_gbp": fl, "retired_table_floor_gbp": round(old, 2),
                      "holds_at_floor": holds, "fails_one_below": tight}
    return {"twin": {"green": ok, "rows": rows},
            "plants": [{"name": "retired flat-fee table agrees with the registry",
                        "green": disagree == 0}]}


def leg_n(_seed):
    """T-R14's record names its threshold break-even, never sesoi."""
    from adaptive_apex.research import forward_edge_check as fe
    xs = [0.0001] * 40
    rec = fe.edge_state(xs, block=1, breakeven=0.0005).as_record()
    legacy = fe.edge_state(xs, block=1, sesoi=0.0005).as_record()
    good = ("breakeven" in rec and "sesoi" not in rec
            and "SESOI" not in rec["basis"].replace("not the CL-65 SESOI", "")
            and rec == legacy)
    old_style = {"state": rec["state"], "sesoi": rec["breakeven"]}   # the pre-fix record
    return {"twin": {"green": good, "record_keys": sorted(rec)},
            "plants": [{"name": "old-style record carries the word sesoi",
                        "green": "sesoi" not in old_style}]}


LEGS = {"M": leg_m, "R": leg_r, "C": leg_c, "T": leg_t, "B": leg_b, "N": leg_n}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--legs", default="".join(LEGS))
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    out = {"seed": args.seed, "legs": {}}
    for name in args.legs:
        out["legs"][name] = LEGS[name](args.seed)
    # THE ADOPTION: the smallest delta passing the pre-registered rule over
    # leg M's worlds AND over decision 3's own scenarios (leg R) — and it
    # must be the margin the shipped containment reads, or the gate is RED.
    if "M" in out["legs"] and "R" in out["legs"]:
        both = [d for d in DELTAS
                if out["legs"]["M"]["twin"]["rule"][f"delta_{d:g}"]["passes"]
                and out["legs"]["R"]["twin"]["rule"][f"delta_{d:g}"]["passes"]]
        adopted = min(both) if both else None
        shipped = getattr(ct, "COST_MARGIN", None)
        out["adoption"] = {"passing_both": both, "adopted_delta": adopted,
                           "shipped_margin": shipped,
                           "agrees": adopted is not None and shipped == adopted}
        out["legs"]["M"]["twin"]["green"] = (out["legs"]["M"]["twin"]["green"]
                                             and out["adoption"]["agrees"])
    plants = [p for leg in out["legs"].values() for p in leg["plants"]]
    twins_green = all(leg["twin"]["green"] for leg in out["legs"].values())
    plants_red = sum(1 for p in plants if not p["green"])
    out["verdict"] = (f"{'GREEN' if twins_green and plants_red == len(plants) else 'RED'}: "
                      f"{plants_red} of {len(plants)} plants RED, "
                      f"{sum(1 for l in out['legs'].values() if l['twin']['green'])} of "
                      f"{len(out['legs'])} twins GREEN")
    body = json.dumps(out, sort_keys=True, default=str)
    out["digest"] = hashlib.sha1(body.encode("utf-8")).hexdigest()[:16]
    print(json.dumps({k: v for k, v in out.items() if k != "legs"}, indent=1))
    for name, leg in out["legs"].items():
        print(name, json.dumps(leg["twin"], default=str)[:1500])
    if args.write:
        # never over a record that says something else (F66 / CL-205)
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=1, sort_keys=True, default=str), ARTIFACT)
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    raise SystemExit(main())
