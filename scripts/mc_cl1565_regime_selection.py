r"""MC gate and measurement for CL-1565 simulation 3: does REGIME-CONDITIONED
SELECTION among the hunted families beat the best single family held
unconditionally? Pre-registered in `research/R-CL1565-3-regime-selection-prereg.md`,
committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_regime_selection.py                 # planted: K1-K5
    py -3.14 scripts/mc_cl1565_regime_selection.py --all-plants    # three plants, each RED
    py -3.14 scripts/mc_cl1565_regime_selection.py --real --run-on 2026-12-23 \
        --cache-dir <live data/cache> --reserve <live holdout_reservations.jsonl> --out <record>

RESEARCH ONLY. Labels are `runtime/regime_estimator.filtered_labels` at its
defaults (the ruled causal labeller, depth THRESHOLD_DEPTH_BARS); position t
reads the label of bar t-1. Reuses simulation 1's charge, spans and statistics.

ARMS: B (best FIT family, unconditional); RS (per lagged state, the best FIT
family over FIT bars in that state; < 60 FIT bars -> B's family); RSF (RS, flat
where that state's best FIT Sharpe <= 0). PLACEBO: RS on 20 circular shifts of
the label sequence, offsets in [n/10, 9n/10] - reported, not trials.

INVARIANTS (2.5 bps): K1 P-worlds RS not < B by >= 2 se; K2 S-worlds RS > B
with t >= 2; K3 null SPA rejection <= 0.05 + 3 se; K4 RS positions through t0
unmoved by returns after t0; K5 charge identity.
PLANTS: --plant-hindsight-labels (`_labels` = smoothed_labels) -> K4 RED;
--plant-uncounted-trials (`_spa_pool` = chosen arm alone) -> K3 RED;
--plant-cost-free (`_regime_charge` charges nothing) -> K5 RED.
R1: 60-bar fallback, 20 placebos, block sd 0.006/0.015, mean block 120 bars,
MU scaled by block sd: prereg §2 and §4, a priori. Seed 20261223; no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Dict, List, Mapping, Optional, Sequence

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_cl1565_weighted_ensemble as s1            # noqa: E402
from adaptive_apex.research import hansen_spa as hs        # noqa: E402
from adaptive_apex.research import holdout as ho           # noqa: E402
from adaptive_apex.runtime import regime_estimator as rx    # noqa: E402

R24 = {
    "red": [
        "--plant-hindsight-labels: smoothed_labels (whole-series quantile) replace "
        "the filtered labels. K4 RED - RS positions through t0 move when returns "
        "after t0 are replaced.",
        "--plant-uncounted-trials: the SPA pool is the chosen arm alone. K3 RED.",
        "--plant-cost-free: RS and RSF are charged nothing. K5 RED.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K5 OK, exit 0."],
    "same_path": "`_labels`, `_spa_pool`, `_regime_charge`: one function each, rebound and restored.",
    "seeds": {"fixed": [20261223], "fresh": "--seed, run on the day"},
    "spa_resamples_on_worlds": 300,
}

SEED = 20261223
ARMS = ("B", "RS", "RSF")
CHOICE = ("RS", "RSF")
MIN_STATE_BARS = 60
PLACEBOS = 20
SD_CALM, SD_VOL, MEAN_BLOCK = 0.006, 0.015, 120
S_WORLDS, P_WORLDS, N_WORLDS = 20, 20, 150
BARS = 3000


def _labels(window):
    return rx.filtered_labels(window)


def _spa_pool(hold, candidate):
    return {k: list(v) for k, v in hold.items() if k != "B"}


def _regime_charge(pos, ret, cost):
    return s1._charge(pos, ret, cost)


def label_seq(ret: Sequence[float], keys: Sequence[str]) -> List[Optional[str]]:
    px, win = 1.0, []
    for k, r in zip(keys, ret):
        px *= math.exp(r)
        win.append({"ts": k, "close": px})
    lab = _labels(win)
    return [lab.get(k, (None,))[0] for k in keys]


def choose(fam_pos, ret, cost, fit, states: Sequence[Optional[str]]):
    nets = s1.family_nets(fam_pos, ret, cost)
    a, b = fit
    fit_sr = [s1.sharpe(r[a:b]) for r in nets]
    best = max(range(len(fam_pos)), key=lambda i: (fit_sr[i], -i))
    per_state, fallback = {}, []
    lag = [None] + list(states[:-1])
    for st in sorted({s for s in lag[a:b] if s}):
        idx = [t for t in range(a, b) if lag[t] == st]
        if len(idx) < MIN_STATE_BARS:
            per_state[st] = (best, None)
            fallback.append(st)
            continue
        srs = [s1.sharpe([nets[i][t] for t in idx]) for i in range(len(fam_pos))]
        j = max(range(len(fam_pos)), key=lambda i: (srs[i], -i))
        per_state[st] = (j, srs[j])
    return best, per_state, fallback, lag


def positions(fam_pos, ret, cost, fit, states) -> Dict[str, List[float]]:
    best, per_state, fallback, lag = choose(fam_pos, ret, cost, fit, states)
    n = len(ret)
    rs, rsf = [], []
    for t in range(n):
        st = lag[t]
        j, sr = per_state.get(st, (best, None)) if st else (best, None)
        rs.append(float(fam_pos[j][t]))
        rsf.append(0.0 if (sr is not None and sr <= 0) else float(fam_pos[j][t]))
    return {"B": [float(p) for p in fam_pos[best]], "RS": rs, "RSF": rsf,
            "_best": best, "_fallback": fallback, "_map": {k: v[0] for k, v in per_state.items()}}


def nets_of(pos, ret, cost):
    return {k: (s1._charge(v, ret, cost) if k == "B" else _regime_charge(v, ret, cost))
            for k, v in pos.items() if not k.startswith("_")}


def spa_on_holdout(nets, span, *, resamples, seed):
    a, b = span
    hold = {k: list(v[a:b]) for k, v in nets.items()}
    cand = max(CHOICE, key=lambda k: (s1._mean(hold[k]), k))
    res = hs.spa_test(candidate=cand, candidate_returns=hold[cand], pool_returns=_spa_pool(hold, cand),
                      benchmark_returns=hold["B"], block_length=hs.KC4_BLOCK_LENGTH,
                      resamples=resamples, seed=seed)
    return cand, res


# ---------------------------------------------------------------------------
# planted worlds
# ---------------------------------------------------------------------------
def world(rng: random.Random, kind: str, bars: int = BARS):
    lat = [s1._latent(rng, bars) for _ in range(s1.N_FAM)]
    fam_pos = [[1 if lat[i][t] + s1.READ_NOISE * rng.gauss(0, 1) > 0 else 0 for t in range(bars)]
               for i in range(s1.N_FAM)]
    vol, cur = [], (rng.random() < 0.5)
    for _ in range(bars):
        if rng.random() < 1.0 / MEAN_BLOCK:
            cur = not cur
        vol.append(cur)
    ret = []
    for t in range(bars):
        sd = SD_VOL if vol[t] else SD_CALM
        mu = s1.MU * sd / s1.SD
        d = 0.0
        if t > 0 and kind == "S":
            d = lat[0][t - 1] if vol[t] else lat[1][t - 1]
        elif t > 0 and kind == "P":
            d = lat[0][t - 1]
        ret.append(mu * d + sd * rng.gauss(0, 1))
    return fam_pos, ret


def run_world(rng, kind, cost, *, spa, resamples, seed):
    fam_pos, ret = world(rng, kind)
    keys = [f"{i:06d}" for i in range(len(ret))]
    sp = s1.spans_of(len(ret))
    pos = positions(fam_pos, ret, cost, sp["fit"], label_seq(ret, keys))
    nets = nets_of(pos, ret, cost)
    a, b = sp["holdout"]
    out = {"sr": {k: s1.sharpe(v[a:b]) for k, v in nets.items()}, "pos": pos, "ret": ret}
    if spa:
        cand, res = spa_on_holdout(nets, sp["holdout"], resamples=resamples, seed=seed)
        out["reject"] = hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)
    return out


def k4_causal(seed):
    rng = random.Random(seed)
    bad = []
    for kind in ("S", "P"):
        fam_pos, ret = world(rng, kind, bars=2000)
        keys = [f"{i:06d}" for i in range(len(ret))]
        sp = s1.spans_of(len(ret))
        t0 = sp["holdout"][0] + 100
        base = positions(fam_pos, ret, s1.LOW_COST, sp["fit"], label_seq(ret, keys))
        ret2 = ret[:t0 + 1] + [0.08 * ((-1) ** (j // 7)) for j in range(len(ret) - t0 - 1)]
        alt = positions(fam_pos, ret2, s1.LOW_COST, sp["fit"], label_seq(ret2, keys))
        for k in CHOICE:
            if any(abs(x - y) > 1e-12 for x, y in zip(base[k][:t0 + 1], alt[k][:t0 + 1])):
                bad.append(f"{kind}:{k}")
    return {"ok": not bad, "moved": bad}


def k5_charge(sample):
    bad = []
    for kind, w in sample:
        for k, p in w["pos"].items():
            if k.startswith("_"):
                continue
            for cost in (0.0, s1.LOW_COST, 0.016):
                net = nets_of({k: p}, w["ret"], cost)[k]
                gross = s1._charge(p, w["ret"], 0.0)
                held = 0.0
                for nv, g, x in zip(net, gross, p):
                    if abs(nv - (g - cost / 2 * abs(x - held))) > 1e-12:
                        bad.append(f"{kind}:{k}@{cost}")
                        break
                    held = x
    return {"ok": not bad, "broken": sorted(set(bad))}


def run_planted(seed):
    rng = random.Random(seed)
    res, sample = {}, []
    for kind, nw in (("S", S_WORLDS), ("P", P_WORLDS)):
        diffs = {k: [] for k in CHOICE}
        for _ in range(nw):
            w = run_world(rng, kind, s1.LOW_COST, spa=False, resamples=0, seed=0)
            if len(sample) < 3:
                sample.append((kind, w))
            for k in CHOICE:
                diffs[k].append(w["sr"][k] - w["sr"]["B"])
        res[kind] = {k: s1.paired(v) for k, v in diffs.items()}
    rej = 0
    for j in range(N_WORLDS):
        rej += run_world(rng, "N", s1.LOW_COST, spa=True, resamples=R24["spa_resamples_on_worlds"], seed=seed + j)["reject"]
    rate = rej / N_WORLDS
    bound = 0.05 + 3 * math.sqrt(0.05 * 0.95 / N_WORLDS)
    inv = {"K1": {"ok": not (res["P"]["RS"]["mean"] <= -2 * res["P"]["RS"]["se"]), "RS": res["P"]["RS"]},
           "K2": {"ok": res["S"]["RS"]["t"] >= 2.0, "t": res["S"]["RS"]["t"]},
           "K3": {"ok": rate <= bound, "rate": rate, "bound": bound, "worlds": N_WORLDS},
           "K4": k4_causal(seed + 7), "K5": k5_charge(sample)}
    return {"paired_vs_B": res, "invariants": inv, "green": all(v["ok"] for v in inv.values())}


def _plant_hindsight(window):
    return rx.smoothed_labels(window)


def _plant_uncounted(hold, candidate):
    return {candidate: list(hold[candidate])}


def _plant_cost_free(pos, ret, cost):
    return s1._charge(pos, ret, 0.0)


PLANTS = {"hindsight-labels": ("_labels", _plant_hindsight, "K4"),
          "uncounted-trials": ("_spa_pool", _plant_uncounted, "K3"),
          "cost-free": ("_regime_charge", _plant_cost_free, "K5")}


def run_plant(name, seed):
    attr, fn, target = PLANTS[name]
    mod = sys.modules[__name__]
    orig = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        if target == "K4":
            inv = {"K4": k4_causal(seed + 7)}
        elif target == "K5":
            inv = {"K5": k5_charge([("S", run_world(random.Random(seed), "S", s1.LOW_COST, spa=False, resamples=0, seed=0))])}
        else:
            inv = run_planted(seed)["invariants"]
    finally:
        setattr(mod, attr, orig)
    return {"plant": name, "target": target, "red": not inv[target]["ok"], "invariants": inv}


# ---------------------------------------------------------------------------
# real
# ---------------------------------------------------------------------------
def real_measurement(run_on, cache_dir, seed, reservation_path):
    import scripts.mc_fit_arms as mfa
    from scripts.mc_f12_ensemble_rule import real_cells_kept_alive
    costs = mfa.registered_round_trip(run_on)
    cells, skipped, keep = real_cells_kept_alive(cache_dir)
    by_inst: Dict[str, list] = {}
    for c in cells:
        by_inst.setdefault(c.instrument, []).append(c)
    rows, excluded = {}, {}
    for ii, (inst, cs) in enumerate(sorted(by_inst.items())):
        ci = costs.get(inst, {"state": "ABSENT"})
        if ci.get("state") != "REGISTERED":
            excluded[inst] = ci.get("reason", "ABSENT")
            continue
        cost = ci["round_trip"]
        cs = sorted(cs, key=lambda c: c.family)
        mem = [c.members[c.candidate_key] for c in cs]
        n = min(len(m.pos) for m in mem)
        fam_pos = [m.pos[:n] for m in mem]
        ret = mem[0].logret[:n]
        dates = mem[0].dates[:n]
        dated = list(zip(dates, ret))
        reservation = "not requested"
        if reservation_path:
            try:
                _b, r = ho.reserve_dated(reservation_path, dated, instrument=inst, bar_size="1d", reserved_on=run_on)
                reservation = f"recorded={r is not None} boundary={_b.boundary_label}"
            except Exception as exc:                        # noqa: BLE001
                reservation = f"REFUSED {type(exc).__name__}: {exc}"
        dev = ho.boundary_for_dated(dated).index
        fe = int(dev * s1.FIT_SHARE)
        sp = {"fit": (0, fe), "validate": (fe, dev), "holdout": (dev, n)}
        states = label_seq(ret, list(dates))
        pos = positions(fam_pos, ret, cost, sp["fit"], states)
        nets = nets_of(pos, ret, cost)
        a, b = sp["holdout"]
        cand, res = spa_on_holdout(nets, sp["holdout"], resamples=hs.KC4_RESAMPLES, seed=hs.KC4_SEED)
        prng = random.Random(seed + ii)
        plac = []
        for _ in range(PLACEBOS):
            off = prng.randint(n // 10, 9 * n // 10)
            shifted = states[-off:] + states[:-off]
            pp = positions(fam_pos, ret, cost, sp["fit"], shifted)
            plac.append(s1.sharpe(nets_of({"RS": pp["RS"]}, ret, cost)["RS"][a:b]))
        turn = {}
        for k in ARMS:
            held, tt = 0.0, 0.0
            for x in pos[k][a:b]:
                tt += abs(x - held)
                held = x
            turn[k] = round(tt / max(1, b - a) * 252, 1)
        rows[inst] = {"cost_bps": ci["round_trip_bps"], "B_family": cs[pos["_best"]].family,
                      "state_map": {st: cs[j].family for st, j in pos["_map"].items()},
                      "fallback_states": pos["_fallback"], "holdout_bars": n - dev,
                      "first_holdout_date": dates[dev], "reservation": reservation,
                      "holdout_sr": {k: round(s1.sharpe(v[a:b]), 4) for k, v in nets.items()},
                      "turnover_per_year": turn, "placebo_RS_sr": [round(x, 4) for x in plac],
                      "spa": {"candidate": cand, "p_consistent": round(res.p_consistent, 4),
                              "reject": hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)}}
    across = {k: s1.paired([rows[i]["holdout_sr"][k] - rows[i]["holdout_sr"]["B"] for i in rows]) for k in CHOICE}
    rs_mean = across["RS"]["mean"]
    plac_means = [s1._mean([rows[i]["placebo_RS_sr"][p] - rows[i]["holdout_sr"]["B"] for i in rows])
                  for p in range(PLACEBOS)]
    del keep
    return {"run_on": run_on, "instruments": rows, "excluded": excluded, "skipped": skipped,
            "across_vs_B": across, "placebos_beaten_by_RS": sum(1 for m in plac_means if rs_mean > m)}


def verdict(real):
    acr = real["across_vs_B"]
    rej = any(r["spa"]["reject"] for r in real["instruments"].values())
    ups = [k for k in CHOICE if acr[k]["mean"] >= acr[k]["se"]]
    downs = [k for k in CHOICE if acr[k]["mean"] <= -acr[k]["se"]]
    if ups and rej and real["placebos_beaten_by_RS"] >= 19:
        return f"ADDS EDGE ({', '.join(ups)})"
    if not ups and not downs:
        return "EQUIVALENT"
    if len(downs) == len(CHOICE):
        return "WORSE"
    return "MIXED"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--run-on")
    ap.add_argument("--cache-dir", default="data/cache")
    ap.add_argument("--reserve")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload, code = {"R24": R24, "seed": a.seed}, 0
    if a.real:
        if not a.run_on:
            ap.error("--real needs --run-on")
        real = real_measurement(a.run_on, a.cache_dir, a.seed, a.reserve)
        real["verdict"] = verdict(real)
        payload["real"] = real
    else:
        chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
        if chosen:
            payload["plants"] = [run_plant(n, a.seed) for n in chosen]
            code = 0 if all(p["red"] for p in payload["plants"]) else 1
        else:
            payload["planted"] = run_planted(a.seed)
            code = 0 if payload["planted"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
