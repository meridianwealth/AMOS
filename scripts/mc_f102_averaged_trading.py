"""The F102 gate: the forward stage trades the averaged position (CL-348).

Pre-registration: `research/R-F102-forward-averaged-trading.md` §0, committed
(9141f0d) before this gate first ran. Experiments E1-E5 and invariants I1-I8
are read from there; the plants are §0.4's.

    py -3.14 scripts/mc_f102_averaged_trading.py --run-on 2026-10-22            # gate
    py -3.14 scripts/mc_f102_averaged_trading.py --run-on 2026-10-22 --twice    # I8
    py -3.14 scripts/mc_f102_averaged_trading.py --run-on 2026-10-22 --all-plants

The real cells are F12's (`scripts/mc_f12_station.real_cells`): the 22 `EFFECTS`
families on CL-18's five cached series. Each cell's station comes from its
shipped owner (`station_doors.build`), its forward spec from
`averaged_position.station_spec` on the station's own record, and the engine
under test is `t1_paper.step_paper_averaged`, run on scratch files.

**Scheme (b) is recomputed INDEPENDENTLY here** (`_scheme`), from the
pre-registered formula and not through `averaged_position.rebalance`, so a
plant inside the shared kernel cannot move both sides of the comparison.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
import tempfile
from typing import Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_fit_arms as mfa                                # noqa: E402
import scripts.mc_f12_station as f12                             # noqa: E402
import scripts.run_specifications as rs                          # noqa: E402
from adaptive_apex.research import held_book as hb               # noqa: E402
from adaptive_apex.research import station_doors as sd           # noqa: E402
from adaptive_apex.strategy_testing import kill_criteria as kc   # noqa: E402
from adaptive_apex.testing import averaged_position as ap        # noqa: E402
from adaptive_apex.testing import forward_holds as fh            # noqa: E402
from adaptive_apex.testing import framework_deployment as fd     # noqa: E402
from adaptive_apex.testing import t0_parity as t0                # noqa: E402
from adaptive_apex.testing import t1_paper as t1                 # noqa: E402

R24 = {
    "red": [
        "--plant-entry-charge-form: the kernel charges a buy's cost on the "
        "pre-cost gap. I1 RED: the averaged engine leaves step_paper on a 0/1 "
        "path; I2 RED: it leaves the independent scheme (b).",
        "--plant-optimistic-fill: the kernel charges half the declared side "
        "cost. I2 RED: the engine's equity leaves the independent scheme (b) "
        "at the declared cost.",
        "--plant-t0-rounds: the station's path is rounded to the nearest "
        "half. I3 RED: T0's signal is not the judged station's p-bar.",
        "--plant-freeze-family-only: the T0 freeze compares the family alone. "
        "I4 RED: a drifted member set is not refused.",
        "--plant-restate-deployed-bps: the partial-order flat excess reads "
        "zero. I5 RED: a 0.2 order is restated as if it were full.",
        "--plant-forward-params-point: forward_params ignores the judged "
        "object. I6 RED: a station pass would trade its cited point.",
        "--plant-held-book-point: held_book replays a station as its point. "
        "I7 RED: the replay does not read p-bar.",
    ],
    "green": ["the same cells, the same seed, no flag: I1-I7 OK, exit 0."],
    "same_path": (
        "`averaged_position.rebalance`, `averaged_position.station_positions`, "
        "`t0_parity.freeze_params`, `framework_deployment.partial_flat_excess_bps`, "
        "`averaged_position.forward_params` and `held_book.replay_daily_returns` "
        "are the shipped owners; each plant rebinds ONE of them at module level "
        "and restores it in a finally block, and plant and twin read the "
        "identical real cells at the identical seed."
    ),
    "seeds": {"fixed": [20261022], "fresh": "--seed, run on the day"},
}

#: E1 and E3's flat per-order fee: IBKR's USD 2.00 minimum (the registry's fx
#: tier, `cost_registry`) at the USD 5,000 creation notional
#: (`cell_cost.CREATION_NOTIONAL_USD`) — pre-registered in §0.3.
FLAT_USD, UNIT_USD = 2.0, 5_000.0
FLAT_VENUES = ("ibkr",)
TOL = 1e-12

_ORIG = {"rebalance": ap.rebalance, "station_positions": ap.station_positions,
         "freeze": t0.freeze_params, "excess": fd.partial_flat_excess_bps,
         "forward_params": ap.forward_params, "replay": hb.replay_daily_returns}


# --------------------------------------------------------------- the plants
def _plant_entry_charge(equity, holding, target, cost_side):
    gap = target * equity - holding
    if gap > 0:
        w = holding / equity
        v = gap / (1.0 + target * cost_side)
        eq = equity - cost_side * gap
        return eq, (eq if target == 1.0 else holding + v), "buy", v, round(abs(target - w), 12)
    return _ORIG["rebalance"](equity, holding, target, cost_side)


def _plant_optimistic(equity, holding, target, cost_side):
    return _ORIG["rebalance"](equity, holding, target, cost_side / 2.0)


def _plant_rounds(family, spec, series):
    return {d: round(p * 2) / 2 for d, p in
            _ORIG["station_positions"](family, spec, series).items()}


def _plant_freeze_family(frozen_path, strategy_id, family, instrument, params,
                         spec_hash):
    for row in t0._read_jsonl(frozen_path):
        if row["strategy_id"] == strategy_id:
            return row
    return _ORIG["freeze"](frozen_path, strategy_id, family, instrument,
                           params, spec_hash)


def _plant_restate(flat_side_bps, qty):
    return 0.0


def _plant_forward_params(strategy):
    return _ORIG["forward_params"]({k: v for k, v in strategy.items()
                                    if k != "judged_object"})


def _plant_held_book(family, params, series, cost_side):
    if ap.is_station(params):
        return _ORIG["replay"](family, rs.GRIDS[family][1], series, cost_side)
    return _ORIG["replay"](family, params, series, cost_side)


PLANTS = {
    "--plant-entry-charge-form": (ap, "rebalance", _plant_entry_charge),
    "--plant-optimistic-fill": (ap, "rebalance", _plant_optimistic),
    "--plant-t0-rounds": (ap, "station_positions", _plant_rounds),
    "--plant-freeze-family-only": (t0, "freeze_params", _plant_freeze_family),
    "--plant-restate-deployed-bps": (fd, "partial_flat_excess_bps", _plant_restate),
    "--plant-forward-params-point": (ap, "forward_params", _plant_forward_params),
    "--plant-held-book-point": (hb, "replay_daily_returns", _plant_held_book),
}
_RESTORE = {"rebalance": "rebalance", "station_positions": "station_positions",
            "freeze_params": "freeze", "partial_flat_excess_bps": "excess",
            "forward_params": "forward_params",
            "replay_daily_returns": "replay"}


# -------------------------------------------------- the independent schemes
def _scheme(kind: str, targets: List[float], closes: List[float], c: float,
            flat: float, delay: int = 1):
    """Equity per bar and orders, for scheme (a), (b) or (c), from the
    pre-registered formulas — not through the shipped kernel.

    targets[i] is decided at close i; it is traded at close i + 1.
    `flat` is the per-order fee as a fraction of the CURRENT equity's unit."""
    E, H, booked = 1.0, 0.0, 0.0
    pending = None
    out, orders = [E], 0

    def trade(E, H, p):
        g = p * E - H
        if abs(g) <= 1e-15 * E:
            return E, H, False
        if g > 0:
            v = g / (1 + p * c)
            E2 = E - c * v
            return E2, (E2 if p == 1.0 else H + v), True
        v = -g / (1 - p * c)
        v = H if p == 0.0 else min(v, H)
        return E - c * v, H - v, True

    for i in range(1, len(closes)):
        if H > 0:
            cash = E - H
            H *= closes[i] / closes[i - 1]
            E = cash + H
        if kind == "a":
            tgt = pending if pending is not None else booked
            E, H, did = trade(E, H, tgt)
            booked = tgt
        elif pending is not None:
            if kind == "b" or pending in (0.0, 1.0):
                E, H, did = trade(E, H, pending)
            else:                                   # (c) the increment only
                step = (pending - booked) * E
                if step > 0:
                    v = step / (1 + c)
                    E, H, did = E - c * v, H + v, True
                else:
                    v = min(-step, H)
                    E, H, did = E - c * v, H - v, True
            booked = pending
        else:
            did = False
        if did and flat:
            E -= flat * E
            H = min(H, E)
        orders += int(did)
        pending = None
        # decided at close i, traded at close i + 1 (T-R1's one bar); the
        # reference is delayed by the same bar, so `delay` is fixed at 1
        if i < len(targets) and targets[i] != booked:
            pending = targets[i]
        out.append(E)
    return out, orders


def _ann(xs, per):
    if len(xs) < 3:
        return 0.0, 0.0
    m = sum(xs) / len(xs)
    s = statistics.pstdev(xs)
    return m * per, s * math.sqrt(per)


# --------------------------------------------------------------- the cells
def _cells(run_on, cache_dir):
    cells, skipped = f12.real_cells(run_on, cache_dir)
    reg = mfa.registered_round_trip(run_on)
    return cells, skipped, reg


def _build(cell):
    label, rule, series, labels, cost, grid, candidate = cell
    b = sd.build(series, rs.SINGLE[rule], grid, cost=cost, labels=labels,
                 warmup=rs.WARMUP, registered=rs.GRIDS[rule][0])  # F147 / CL-584
    spec = ap.station_spec(rule, b.station.record())
    return b, spec


def invariants(run_on: str, cache_dir: str, seed: int) -> dict:
    """I1-I7 over the real cells. F22 / CL-700: run under
    `t0_parity.hermetic_aux`. The judged station (`_build`) registers no aux
    input, so I2's and I3's forward legs must read none either; without the
    seam they read the live panel of whatever tree the gate sits in, and an
    aux-fed cell (vrp_timing) went RED in every close's estate copy while
    reading GREEN in a bare worktree."""
    with t0.hermetic_aux():
        return _invariants(run_on, cache_dir, seed)


def _invariants(run_on: str, cache_dir: str, seed: int) -> dict:
    cells, skipped, reg = _cells(run_on, cache_dir)
    rng = random.Random(seed)
    rec = {"cells": len(cells), "skipped": skipped, "failed": [], "notes": {}}
    bad = {k: 0 for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7")}
    worst = {"I1_rel": 0.0, "I2_rel": 0.0}
    e1 = {k: {"pass": 0, "te": [], "short": [], "orders": []} for k in "abc"}
    e2_biased, e2_rows = 0, []
    e3 = []
    e4 = {"orders": [], "rt_equiv": [], "episodes": []}
    e5 = {"netting_saving_share": [], "opposite_turn_bars": 0}
    tmp = tempfile.mkdtemp(prefix="f102_")
    for n_cell, cell in enumerate(cells):
        label, rule, series, labels, cost, grid, candidate = cell
        r = reg[label]
        side = r["round_trip"] / 2.0
        flat_venue = r.get("venue_id") in FLAT_VENUES
        per = 365 if r.get("venue_id") == "kraken" else 252
        b, spec = _build(cell)
        st = b.station
        dates = list(st.dates)
        closes = [p for _, p in series[rs.WARMUP:]]
        pbar = list(st.positions)

        # I3 — T0's station signal IS the judged p-bar
        t0p = os.path.join(tmp, f"par{n_cell}.jsonl")
        t0f = os.path.join(tmp, f"frz{n_cell}.jsonl")
        sig = ap.station_positions(rule, spec, series)
        res = t0.run_parity(t0p, t0f, strategy_id="S", family=rule,
                            instrument=label, params=spec, spec_hash="h",
                            series=series)
        if [sig.get(d) for d in dates] != pbar or res["signal"] != pbar[-1]:
            bad["I3"] += 1

        # I1 — the 0/1 twin, on the cited point
        start = series[rs.WARMUP + 1][0]
        a1 = t1.step_paper(os.path.join(tmp, f"s1_{n_cell}"), os.path.join(tmp, f"t1_{n_cell}"),
                           strategy_id="X", family=rule, instrument=label,
                           params=candidate, series=series, cost_side=side,
                           start_after=start)
        a2 = t1.step_paper_averaged(os.path.join(tmp, f"s2_{n_cell}"),
                                    os.path.join(tmp, f"t2_{n_cell}"),
                                    strategy_id="X", family=rule, instrument=label,
                                    params=candidate, series=series,
                                    cost_side=side, start_after=start)
        ea, eb = [e for _, e in a1["bar_equity"]], [e for _, e in a2["bar_equity"]]
        rel = max((abs(x - y) / abs(x) for x, y in zip(ea, eb)), default=0.0)
        worst["I1_rel"] = max(worst["I1_rel"], rel)
        if (len(ea) != len(eb) or rel > TOL
                or [t["date"] for t in a1["trades"]] != [t["date"] for t in a2["trades"]]
                or any(t["qty"] != 1.0 for t in a2["trades"])):
            bad["I1"] += 1

        # I2 — the station engine against the INDEPENDENT scheme (b), its
        # fills at the declared cost, and below the frictionless path
        eng = t1.step_paper_averaged(os.path.join(tmp, f"s3_{n_cell}"),
                                     os.path.join(tmp, f"t3_{n_cell}"),
                                     strategy_id="X", family=rule, instrument=label,
                                     params=spec, series=series, cost_side=side,
                                     start_after=series[rs.WARMUP][0])
        ind, _ = _scheme("b", pbar, closes, side, 0.0)
        free, _ = _scheme("b", pbar, closes, 1e-300, 0.0)
        ee = [e for _, e in eng["bar_equity"]]
        rel2 = max((abs(x - y) / abs(y) for x, y in zip(ee, ind[1:])), default=0.0)
        worst["I2_rel"] = max(worst["I2_rel"], rel2)
        px = dict(series)
        fills_ok = all(abs(t["fill"] - px[t["date"]] * (1 + side if t["side"] == "buy" else 1 - side))
                       <= 1e-12 * px[t["date"]] for t in eng["trades"])
        above = any(x > y * (1 + 1e-12) for x, y in zip(ee, free[1:]))
        if len(ee) != len(ind) - 1 or rel2 > TOL or not fills_ok or above:
            bad["I2"] += 1

        # I7 — the replays read p-bar, and _rule_signals refuses a station
        hr, _ = hb.replay_daily_returns(rule, spec, series, side)
        kr, _ = ap.replay_equity(ap.position_path(rule, spec, series), series, side)
        try:
            t0._rule_signals(rule, spec, series)
            refused = False
        except t0.ParityDefect:
            refused = True
        if hr != kr or not refused:
            bad["I7"] += 1

        # ---- E1: the three schemes against the delayed reference
        delayed = [0.0] + pbar[:-1]
        ref, _ = kc.build_exposure_curve(delayed, closes, 2 * side)
        flat = (FLAT_USD / UNIT_USD) if flat_venue else 0.0
        ref_lr = [math.log(ref[i] / ref[i - 1]) for i in range(1, len(ref) - 1)]
        ref_m, ref_s = _ann(ref_lr, per)
        for k in "abc":
            eqk, n_ord = _scheme(k, pbar, closes, side, flat)
            lr = [math.log(eqk[i] / eqk[i - 1]) for i in range(1, len(ref) - 1)]
            diff = [x - y for x, y in zip(lr, ref_lr)]
            sm, te = _ann(diff, per)
            years = len(diff) / per
            e1[k]["te"].append(te)
            e1[k]["short"].append(sm)
            e1[k]["orders"].append(n_ord / years)
            if abs(sm) <= max(0.10 * abs(ref_m), 0.0025) and te <= 0.25 * ref_s:
                e1[k]["pass"] += 1

        # ---- E2: the creation stream's bias against exact constant mix
        biases, gross = [], []
        for i in range(1, len(closes)):
            p = pbar[i - 1]
            r_s = closes[i] / closes[i - 1] - 1
            lg = math.log(closes[i] / closes[i - 1])
            biases.append(math.log(1 + p * r_s) - p * lg)
            gross.append(p * lg)
        mb, mg = sum(biases) / len(biases), sum(gross) / len(gross)
        if mg and abs(mb) > 0.05 * abs(mg):
            e2_biased += 1
        e2_rows.append({"cell": f"{label}/{rule}", "bias_bp_yr": round(mb * per * 1e4, 3),
                        "gross_bp_yr": round(mg * per * 1e4, 3)})

        # ---- E3: the flat-fee break-even notional (flat-fee venues only)
        if flat_venue:
            cand_pos = [float(bool(x)) for x in b.positions[sd.member_key(candidate)]]
            ref_p, _ = kc.build_exposure_curve([0.0] + cand_pos[:-1], closes, 2 * side)
            yrs = (len(closes) - 1) / per
            s_net = math.log(ref[-2] / ref[0]) / yrs
            p_net = math.log(ref_p[-2] / ref_p[0]) / yrs
            _, o_s = _scheme("b", pbar, closes, side, 0.0)
            _, o_p = _scheme("b", cand_pos, closes, side, 0.0)
            extra = (o_s - o_p) / yrs
            adv = s_net - p_net
            e3.append({"cell": f"{label}/{rule}", "advantage_yr": round(adv, 5),
                       "extra_orders_yr": round(extra, 2),
                       "break_even_usd": (round(FLAT_USD * extra / adv, 0)
                                          if adv > 0 and extra > 0 else None)})

        # ---- E4: zero-edge worlds, one year forward — orders vs RT-equivalents
        lrs = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))]
        rng.shuffle(lrs)
        px_w, prices = closes[0], [closes[0]]
        for x in lrs:
            px_w *= math.exp(x)
            prices.append(px_w)
        world = list(series[:rs.WARMUP]) + [(d, p) for d, p in zip(dates, prices)]
        wp = ap.station_positions(rule, spec, world)
        path = [wp[d] for d in dates][-per:]
        orders = sum(1 for i in range(1, len(path)) if path[i] != path[i - 1])
        rt = sum(abs(path[i] - path[i - 1]) for i in range(1, len(path))) / 2
        epis = sum(1 for i in range(1, len(path)) if path[i - 1] == 0 and path[i] > 0)
        e4["orders"].append(orders)
        e4["rt_equiv"].append(rt)
        e4["episodes"].append(epis)

        # ---- E5: netting
        n = len(st.members)
        member_turn = sum(sum(abs(float(bool(pos[i])) - float(bool(pos[i - 1])))
                              for i in range(1, len(pos)))
                          for pos in b.positions.values()) / n
        net_turn = sum(abs(pbar[i] - pbar[i - 1]) for i in range(1, len(pbar)))
        e5["netting_saving_share"].append(
            (member_turn - net_turn) / member_turn if member_turn else 0.0)
        for i in range(1, len(pbar)):
            ups = sum(1 for pos in b.positions.values() if pos[i] and not pos[i - 1])
            downs = sum(1 for pos in b.positions.values() if pos[i - 1] and not pos[i])
            if ups and downs:
                e5["opposite_turn_bars"] += 1

    # I4 — a drifted member set is refused, at the freeze and at intake
    cell = cells[0]
    b0, spec0 = _build(cell)
    fz = os.path.join(tmp, "frz_drift.jsonl")
    t0.freeze_params(fz, "D", cell[1], cell[0], spec0, "h")
    drifted = json.loads(json.dumps(spec0))
    drifted[ap.STATION_KEY]["member_params"][0] = {
        **drifted[ap.STATION_KEY]["member_params"][0], "_drift": 1}
    try:
        t0.freeze_params(fz, "D", cell[1], cell[0], drifted, "h")
        bad["I4"] += 1
    except t0.ParityDefect:
        pass
    obj = b0.station.record()
    short = {**obj, "members": obj["members"][1:]}
    why = fh.hold_reason({"strategy_id": "D", "family": cell[1],
                          "judged_object": short}, root=REPO, void=set())
    if not why or fh.AVERAGED_HOLD not in why:
        bad["I4"] += 1

    # I5 — the restatement of a partial order
    dial = {"dial_at_deployed": {"per_fill_restatement_bps": 3.0,
                                 "flat_round_trip_bps": 4.0,
                                 "impact_round_trip_bps": 2.0}}
    out = fd.restate([10.0, 10.0, 10.0], dial, [1.0, 0.2, 0.5])
    if out != [13.0, 13.0 + 2.0 * 4.0, 13.0 + 2.0 * 1.0] or \
            fd.restate([10.0], dial) != [13.0]:
        bad["I5"] += 1

    # I6 — a station pass trades its station; a point pass its point
    row = {"strategy_id": "P", "family": cell[1], "judged_object": obj}
    fp = ap.forward_params(row)
    if not ap.is_station(fp) or ap.forward_params(
            {"strategy_id": "Q", "family": cell[1]}) != rs.GRIDS[cell[1]][1]:
        bad["I6"] += 1

    for k, v in bad.items():
        rec["notes"][k] = v
        if v:
            rec["failed"].append(k)
    rec["worst"] = {k: float(f"{v:.3g}") for k, v in worst.items()}

    def med(xs):
        return round(statistics.median(xs), 5) if xs else None
    rec["E1"] = {k: {"cells_passing": e1[k]["pass"], "median_te": med(e1[k]["te"]),
                     "median_shortfall_yr": med(e1[k]["short"]),
                     "median_orders_yr": med(e1[k]["orders"])} for k in "abc"}
    best = max("abc", key=lambda k: (e1[k]["pass"], -statistics.median(e1[k]["te"])))
    ties = [k for k in "abc" if e1[best]["pass"] - e1[k]["pass"] <= 5]
    adopted = min(ties, key=lambda k: statistics.median(e1[k]["te"]))
    rec["E1"]["adopted_by_rule"] = (adopted if e1[adopted]["pass"] * 2 >= len(cells)
                                    else None)
    rec["E2"] = {"cells_biased_over_5pct": e2_biased, "of": len(cells),
                 "biased_by_rule": e2_biased * 4 > len(cells),
                 "median_bias_bp_yr": med([r["bias_bp_yr"] for r in e2_rows]),
                 "rows": e2_rows}
    be = [r["break_even_usd"] for r in e3 if r["break_even_usd"] is not None]
    rec["E3"] = {"flat_fee_cells": len(e3), "cells_with_positive_advantage_and_extra_orders": len(be),
                 "median_break_even_usd": med(be), "rows": e3}
    rec["E4"] = {"median_orders_1y": med(e4["orders"]),
                 "median_rt_equivalents_1y": med(e4["rt_equiv"]),
                 "median_episodes_1y": med(e4["episodes"]),
                 "share_orders_reach_30": round(sum(x >= 30 for x in e4["orders"]) / len(cells), 3),
                 "share_rt_equiv_reach_30": round(sum(x >= 30 for x in e4["rt_equiv"]) / len(cells), 3)}
    rec["E5"] = {"median_netting_saving_share": med(e5["netting_saving_share"]),
                 "opposite_turn_bars": e5["opposite_turn_bars"]}
    return rec


def main() -> int:
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--run-on", required=True)
    ap_.add_argument("--cache-dir", default=os.path.join(REPO, "data", "cache"))
    ap_.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap_.add_argument("--twice", action="store_true")
    ap_.add_argument("--all-plants", action="store_true")
    ap_.add_argument("--artifact", default=None)
    for flag in PLANTS:
        ap_.add_argument(flag, action="store_true")
    a = ap_.parse_args()

    if a.all_plants:
        import subprocess
        base = [sys.executable, os.path.abspath(__file__), "--run-on", a.run_on,
                "--seed", str(a.seed), "--cache-dir", a.cache_dir]
        results = {"clean": subprocess.run(base, cwd=REPO).returncode}
        for flag in PLANTS:
            results[flag] = subprocess.run(base + [flag], cwd=REPO).returncode
        bad = [k for k, v in results.items() if (v != 0 if k == "clean" else v == 0)]
        ran = len(results) - 1
        print(f"\nALL PLANTS ({ran} run) - " + "; ".join(f"{k} exit {v}" for k, v in results.items()))
        if bad:
            print(f"  NOT PROVED: {bad}")
            return 1
        print(f"  the clean run is GREEN and all {ran} plants are RED")
        return 0

    planted = [f for f in PLANTS if getattr(a, f.lstrip("-").replace("-", "_"))]
    try:
        for f in planted:
            mod, name, fn_ = PLANTS[f]
            setattr(mod, name, fn_)
        rec = invariants(a.run_on, a.cache_dir, a.seed)
        if a.twice:
            again = invariants(a.run_on, a.cache_dir, a.seed)
            rec["twice_identical"] = (json.dumps(again, sort_keys=True, default=str)
                                      == json.dumps(rec, sort_keys=True, default=str))
            if not rec["twice_identical"]:
                rec["failed"].append("I8")
    finally:
        for f in planted:
            mod, name, _ = PLANTS[f]
            setattr(mod, name, _ORIG[_RESTORE[name]])
    ok = not rec["failed"]
    payload = {"run_on": a.run_on, "seed": a.seed, "planted": planted,
               "invariants": rec, "R24": R24,
               "verdict": "GREEN" if ok else "RED"}
    print(f"cells {rec['cells']} (skipped {len(rec['skipped'])}); "
          + ", ".join(f"{k} {v}" for k, v in rec["notes"].items())
          + f"; worst {rec['worst']}")
    for k in ("E1", "E2", "E3", "E4", "E5"):
        print(k, json.dumps({x: y for x, y in rec[k].items() if x != "rows"}, default=str))
    print(f"\n{'GREEN' if ok else 'RED'}: {', '.join(rec['failed']) or 'I1-I7 OK'}"
          + (f"  [planted: {', '.join(planted)}]" if planted else ""))
    from adaptive_apex.governance import gate_report
    name = a.artifact or f"artifacts/mc_f102_averaged_trading_{a.run_on}.json"
    if planted:
        name = name.replace(".json", ".planted-" + "-".join(p.lstrip("-") for p in planted) + ".json")
    gate_report.write_record(json.dumps(payload, indent=1, sort_keys=True, default=str), name)
    print(f"record {name}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
