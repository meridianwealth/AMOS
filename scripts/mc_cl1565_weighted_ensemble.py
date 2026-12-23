r"""MC gate and measurement for CL-1565 simulation 1: does a PERFORMANCE-WEIGHTED
ensemble across the hunted families capture edge that the best single family,
chosen on development, does not? Pre-registered in
`research/R-CL1565-1-weighted-ensemble-prereg.md` (6e7c549a8, dated correction
9de24c47b), committed BEFORE this script was written.

    py -3.14 scripts/mc_cl1565_weighted_ensemble.py                 # planted worlds: K1-K5, GREEN
    py -3.14 scripts/mc_cl1565_weighted_ensemble.py --all-plants    # the three plants, each RED
    py -3.14 scripts/mc_cl1565_weighted_ensemble.py --real --run-on 2026-12-23 \
        --cache-dir C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache

RESEARCH ONLY. Nothing in the loops reads this. A recommendation it produces
goes to Hussain through amos-assistant as a dated-admission ask.

THE ARMS (prereg §2, all chosen a priori, all counted)
  B    the family with the best FIT net Sharpe, held through VALIDATE and HOLDOUT
  V    mean of the family positions
  E99  w ∝ max(0, S_i), S_i the forgotten sum of family i's net returns, λ 0.99
  E95  the same at λ 0.95
  H1   w ∝ exp(η S_i^0.99), η = 1 / (cross-family sd of S at t−1)
  H10  η = 10 / that sd
  CR   Huang et al. 2023 eq. 15 by its stated intent (prereg dated correction 1),
       position 1 when Σ w_i p_i > 0
  Every weight that sets position t reads family net returns through bar t−1
  only (`_weights_input_index`), one bar stricter than the rules themselves.

THE INVARIANTS
  K1  P-worlds (persistent edge in one family): no weighted arm beats B by
      >= 1 paired se over worlds, at 2.5 bps.
  K2  R-worlds (edge rotates among four families every 56 bars): the better of
      E95/E99 beats B with paired t >= 2 over worlds, at 2.5 bps.
  K3  N-worlds (no edge): the SPA rejection rate at 0.05 with every arm
      counted is within 0.05 + 3 binomial se.
  K4  causality: replacing every return after bar t0 leaves every arm's
      positions through t0 unchanged, on every world type.
  K5  charge identity: every arm's net stream equals its gross stream minus
      (c/2)·Σ|Δp|, to 1e-12.

THE PLANTS (one function rebound each, restored in `finally`; identical worlds
and seed as the GREEN twin)
  --plant-lookahead-weights   weights read family nets through bar t+1 → K4 RED
                              (and K3 expected to inflate).
  --plant-uncounted-trials    the SPA pool is the chosen arm alone → K3 RED.
  --plant-cost-free-ensemble  weighted arms charged nothing → K5 RED.

R1 PROVENANCE: λ 0.99/0.95 from Hassanniakalager et al. 2021 §2.3 (DMA's
forgetting set); η scale-free, chosen a priori (no source gives a Hedge learning
rate over trading rules, survey §4.1); 56 = 4 × E95's half-life (≈14 bars);
2.5 bps the low cost of R-F12's sweep; K-bars (1 se, t 2, 3 binomial se) as
R-F12's gate; KC4's SPA block length, level and seed from `hansen_spa`, with
resamples reduced on the worlds only (R24 literal). Every other figure is
derived by this script.

DETERMINISM: one seed threaded (`--seed`, fixed 20261223); no clock in any path
(`--run-on` is the recorded day).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import hansen_spa as hs        # noqa: E402
from adaptive_apex.research import holdout as ho           # noqa: E402

R24 = {
    "red": [
        "--plant-lookahead-weights: every weighted arm's weights read family "
        "net returns through bar t+1 when setting position t. K4 RED - the "
        "positions through t0 move when returns after t0 are replaced.",
        "--plant-uncounted-trials: the SPA is handed the arm with the best "
        "holdout mean with a pool of that arm alone, so the search over six "
        "arms is not deflated. K3 RED - the null rejection rate exceeds "
        "0.05 + 3 binomial se.",
        "--plant-cost-free-ensemble: the weighted and vote arms are charged "
        "nothing whatever the cost. K5 RED - net differs from gross minus "
        "(c/2)*sum|dp|.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1-K5 OK, exit 0."],
    "same_path": (
        "`_weights_input_index` is the one function naming the last family-net "
        "bar a weight may read; `_spa_pool` the one building the SPA pool; "
        "`_charge` the one charging a position path. A plant rebinds exactly "
        "one of them at module level and restores it in a finally block."
    ),
    "seeds": {"fixed": [20261223], "fresh": "--seed, run on the day"},
    "spa_resamples_on_worlds": 300,
}

SEED = 20261223
N_FAM = 22
BARS = 3000
PHI = 0.95
SD = 0.01
MU = 0.0015
READ_NOISE = 0.5
ROTATE_EVERY = 56
ROTATING = (0, 1, 2, 3)
LOW_COST = 2.5e-4
P_WORLDS = 30
R_WORLDS = 30
N_WORLDS = 200
WORLD_RESAMPLES = 300
FIT_SHARE = 2.0 / 3.0
ARMS = ("B", "V", "E99", "E95", "H1", "H10", "CR")
WEIGHTED = ("V", "E99", "E95", "H1", "H10", "CR")
PERIODS = 252


# ---------------------------------------------------------------------------
# small statistics
# ---------------------------------------------------------------------------
def _mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def _sd(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def sharpe(xs: Sequence[float]) -> float:
    s = _sd(xs)
    return 0.0 if s == 0 else _mean(xs) / s * math.sqrt(PERIODS)


def paired(diffs: Sequence[float]) -> dict:
    n = len(diffs)
    m = _mean(diffs)
    se = _sd(diffs) / math.sqrt(n) if n > 1 else float("inf")
    return {"n": n, "mean": m, "se": se, "t": (m / se) if se not in (0.0, float("inf")) else 0.0}


# ---------------------------------------------------------------------------
# the one charge, the one weight-input index, the one SPA pool (plant seams)
# ---------------------------------------------------------------------------
def _charge(pos: Sequence[float], ret: Sequence[float], cost: float) -> List[float]:
    """`r_t · p_{t−1} − (c/2)·|p_t − p_{t−1}|`, p_{−1} = 0 — the F12 station's
    averaged-position charge as ratified under CL-361, at the scalar rate."""
    half = cost / 2.0
    out, held = [], 0.0
    for r, p in zip(ret, pos):
        out.append(r * held - half * abs(p - held))
        held = p
    return out


def _weights_input_index(t: int) -> int:
    """The last family-net bar a weight setting position t may read: t − 1."""
    return t - 1


def _spa_pool(arm_streams: Mapping[str, Sequence[float]], candidate: str) -> Dict[str, List[float]]:
    """Every non-benchmark arm: the search the SPA deflates."""
    return {k: list(v) for k, v in arm_streams.items() if k != "B"}


# ---------------------------------------------------------------------------
# the arms
# ---------------------------------------------------------------------------
def family_nets(fam_pos: Sequence[Sequence[int]], ret: Sequence[float], cost: float) -> List[List[float]]:
    return [_charge([float(p) for p in fp], ret, cost) for fp in fam_pos]


def _forgotten(nets: Sequence[Sequence[float]], lam: float) -> List[List[float]]:
    """S[i][t] = λ S[i][t−1] + net[i][t] — the state AFTER bar t."""
    out = []
    for row in nets:
        s, acc = 0.0, []
        for v in row:
            s = lam * s + v
            acc.append(s)
        out.append(acc)
    return out


def _state_at(S: Sequence[Sequence[float]], t: int) -> Optional[List[float]]:
    k = _weights_input_index(t)
    if k < 0:
        return None
    k = min(k, len(S[0]) - 1)
    return [row[k] for row in S]


def arm_positive_weights(fam_pos, S) -> List[float]:
    n = len(fam_pos[0])
    out = []
    for t in range(n):
        st = _state_at(S, t)
        if st is None:
            out.append(0.0)
            continue
        w = [max(0.0, x) for x in st]
        tot = sum(w)
        out.append(0.0 if tot <= 0 else sum(wi * fp[t] for wi, fp in zip(w, fam_pos)) / tot)
    return out


def arm_hedge(fam_pos, S, k: float) -> List[float]:
    n, m = len(fam_pos[0]), len(fam_pos)
    out = []
    for t in range(n):
        st = _state_at(S, t)
        if st is None:
            out.append(sum(fp[t] for fp in fam_pos) / m)
            continue
        sd = _sd(st)
        if sd <= 0:
            w = [1.0] * m
        else:
            eta = k / sd
            top = max(st)
            w = [math.exp(eta * (x - top)) for x in st]
        tot = sum(w)
        out.append(sum(wi * fp[t] for wi, fp in zip(w, fam_pos)) / tot)
    return out


def arm_cr(fam_pos, nets) -> List[float]:
    """Huang et al. 2023 eq. 15 by its stated intent (prereg correction 1)."""
    n, m = len(fam_pos[0]), len(fam_pos)
    w = [1.0 / m] * m
    weights_after: List[List[float]] = []
    for t in range(n):
        R = [row[t] for row in nets]
        rbar = sum(R) / m
        rng = max(R) - min(R)
        npos = sum(1 for x in R if x > 0)
        nneg = sum(1 for x in R if x < 0)
        if rng > 0 and npos and nneg:
            w = [wi + (Ri - rbar) / rng * ((nneg / m) if Ri < 0 else (npos / m) if Ri > 0 else 0.0)
                 for wi, Ri in zip(w, R)]
        weights_after.append(list(w))
    out = []
    for t in range(n):
        k = _weights_input_index(t)
        if k < 0:
            out.append(0.0)
            continue
        wk = weights_after[min(k, n - 1)]
        out.append(1.0 if sum(wi * fp[t] for wi, fp in zip(wk, fam_pos)) > 0 else 0.0)
    return out


def arm_positions(fam_pos: Sequence[Sequence[int]], ret: Sequence[float], cost: float,
                  fit: Tuple[int, int]) -> Dict[str, List[float]]:
    nets = family_nets(fam_pos, ret, cost)
    a, b = fit
    fit_sr = [sharpe(row[a:b]) for row in nets]
    best = max(range(len(fam_pos)), key=lambda i: (fit_sr[i], -i))
    S99, S95 = _forgotten(nets, 0.99), _forgotten(nets, 0.95)
    m = len(fam_pos)
    return {
        "B": [float(p) for p in fam_pos[best]],
        "V": [sum(fp[t] for fp in fam_pos) / m for t in range(len(ret))],
        "E99": arm_positive_weights(fam_pos, S99),
        "E95": arm_positive_weights(fam_pos, S95),
        "H1": arm_hedge(fam_pos, S99, 1.0),
        "H10": arm_hedge(fam_pos, S99, 10.0),
        "CR": arm_cr(fam_pos, nets),
    }


def arm_nets(positions: Mapping[str, Sequence[float]], ret, cost) -> Dict[str, List[float]]:
    return {k: (_charge(v, ret, cost) if k == "B" else _ensemble_charge(v, ret, cost))
            for k, v in positions.items()}


def _ensemble_charge(pos, ret, cost):
    return _charge(pos, ret, cost)


# ---------------------------------------------------------------------------
# spans and the SPA
# ---------------------------------------------------------------------------
def spans_of(n: int) -> Dict[str, Tuple[int, int]]:
    dev = int(n * (1 - ho.HOLDOUT_FRACTION))
    fit_end = int(dev * FIT_SHARE)
    return {"fit": (0, fit_end), "validate": (fit_end, dev), "holdout": (dev, n)}


def spa_on_holdout(nets: Mapping[str, Sequence[float]], span, *, resamples: int, seed: int):
    a, b = span
    hold = {k: list(v[a:b]) for k, v in nets.items()}
    cand = max(WEIGHTED, key=lambda k: (_mean(hold[k]), k))
    pool = _spa_pool(hold, cand)
    res = hs.spa_test(candidate=cand, candidate_returns=hold[cand], pool_returns=pool,
                      benchmark_returns=hold["B"], block_length=hs.KC4_BLOCK_LENGTH,
                      resamples=resamples, seed=seed)
    return cand, res


# ---------------------------------------------------------------------------
# planted worlds
# ---------------------------------------------------------------------------
def _latent(rng: random.Random, n: int) -> List[float]:
    z, out = 0.0, []
    s = math.sqrt(1 - PHI * PHI)
    for _ in range(n):
        z = PHI * z + s * rng.gauss(0, 1)
        out.append(z)
    return out


def world(rng: random.Random, kind: str, bars: int = BARS):
    lat = [_latent(rng, bars) for _ in range(N_FAM)]
    fam_pos = []
    for i in range(N_FAM):
        fam_pos.append([1 if lat[i][t] + READ_NOISE * rng.gauss(0, 1) > 0 else 0 for t in range(bars)])
    ret = []
    for t in range(bars):
        drive = 0.0
        if t > 0:
            if kind == "P":
                drive = lat[0][t - 1]
            elif kind == "R":
                drive = lat[ROTATING[(t // ROTATE_EVERY) % len(ROTATING)]][t - 1]
        ret.append(MU * drive + SD * rng.gauss(0, 1))
    # a family's position at t earns ret[t+1]; the drive of ret[t] is lat[.][t-1],
    # so the family reading lat[i][t] at t is positioned for ret[t+1] = MU·lat[i][t] + noise.
    return fam_pos, ret


def run_world(rng, kind, cost, *, spa: bool, resamples: int, seed: int):
    fam_pos, ret = world(rng, kind)
    sp = spans_of(len(ret))
    pos = arm_positions(fam_pos, ret, cost, sp["fit"])
    nets = arm_nets(pos, ret, cost)
    a, b = sp["holdout"]
    out = {"sr": {k: sharpe(v[a:b]) for k, v in nets.items()}, "pos": pos, "ret": ret,
           "fam_pos": fam_pos, "nets": nets}
    if spa:
        cand, res = spa_on_holdout(nets, sp["holdout"], resamples=resamples, seed=seed)
        out["spa"] = {"candidate": cand, "p": res.p_consistent,
                      "reject": hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)}
    return out


def k4_causal(rng: random.Random) -> dict:
    bad = []
    for kind in ("P", "R", "N"):
        fam_pos, ret = world(rng, kind, bars=600)
        sp = spans_of(len(ret))
        base = arm_positions(fam_pos, ret, LOW_COST, sp["fit"])
        t0 = 450
        ret2 = ret[:t0 + 1] + [0.05 * ((-1) ** j) for j in range(len(ret) - t0 - 1)]
        alt = arm_positions(fam_pos, ret2, LOW_COST, sp["fit"])
        for k in ARMS:
            if k == "B":
                continue          # B is chosen on FIT, which ends before t0
            if any(abs(x - y) > 1e-12 for x, y in zip(base[k][:t0 + 1], alt[k][:t0 + 1])):
                bad.append(f"{kind}:{k}")
    return {"ok": not bad, "moved": bad}


def k5_charge(sample) -> dict:
    bad = []
    for kind, w in sample:
        for k, p in w["pos"].items():
            for cost in (0.0, LOW_COST, 0.016):
                net = arm_nets({k: p}, w["ret"], cost)[k]
                gross = _charge(p, w["ret"], 0.0)
                held, dp = 0.0, []
                for x in p:
                    dp.append(abs(x - held))
                    held = x
                if any(abs(n_ - (g - cost / 2 * d)) > 1e-12 for n_, g, d in zip(net, gross, dp)):
                    bad.append(f"{kind}:{k}@{cost}")
                    break
    return {"ok": not bad, "broken": sorted(set(bad))}


def run_planted(seed: int) -> dict:
    rng = random.Random(seed)
    res: Dict[str, dict] = {}
    sample = []
    # K1, K2 at the low cost
    for kind, nw in (("P", P_WORLDS), ("R", R_WORLDS)):
        diffs = {k: [] for k in WEIGHTED}
        for _ in range(nw):
            w = run_world(rng, kind, LOW_COST, spa=False, resamples=0, seed=0)
            if len(sample) < 4:
                sample.append((kind, w))
            for k in WEIGHTED:
                diffs[k].append(w["sr"][k] - w["sr"]["B"])
        res[kind] = {k: paired(v) for k, v in diffs.items()}
    k1_bad = [k for k, s in res["P"].items() if s["mean"] >= s["se"]]
    best_f = max(("E95", "E99"), key=lambda k: res["R"][k]["t"])
    k2_ok = res["R"][best_f]["t"] >= 2.0
    # K3 null SPA calibration
    rejects, n = 0, N_WORLDS
    for j in range(n):
        w = run_world(rng, "N", LOW_COST, spa=True, resamples=WORLD_RESAMPLES, seed=seed + j)
        rejects += 1 if w["spa"]["reject"] else 0
        if len(sample) < 6:
            sample.append(("N", w))
    rate = rejects / n
    bound = 0.05 + 3 * math.sqrt(0.05 * 0.95 / n)
    k4 = k4_causal(random.Random(seed + 7))
    k5 = k5_charge(sample)
    inv = {
        "K1": {"ok": not k1_bad, "beats_B_by_1se": k1_bad},
        "K2": {"ok": k2_ok, "arm": best_f, "t": res["R"][best_f]["t"]},
        "K3": {"ok": rate <= bound, "rate": rate, "bound": bound, "worlds": n},
        "K4": k4,
        "K5": k5,
    }
    return {"paired_vs_B": res, "invariants": inv, "green": all(v["ok"] for v in inv.values())}


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
def _plant_lookahead(t: int) -> int:
    return t + 1


def _plant_uncounted(arm_streams, candidate):
    return {candidate: list(arm_streams[candidate])}


def _plant_cost_free(pos, ret, cost):
    return _charge(pos, ret, 0.0)


PLANTS = {
    "lookahead-weights": ("_weights_input_index", _plant_lookahead, "K4"),
    "uncounted-trials": ("_spa_pool", _plant_uncounted, "K3"),
    "cost-free-ensemble": ("_ensemble_charge", _plant_cost_free, "K5"),
}


def run_plant(name: str, seed: int) -> dict:
    attr, fn, target = PLANTS[name]
    mod = sys.modules[__name__]
    orig = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        out = run_planted(seed)
    finally:
        setattr(mod, attr, orig)
    red = not out["invariants"][target]["ok"]
    return {"plant": name, "target": target, "red": red, "invariants": out["invariants"]}


# ---------------------------------------------------------------------------
# the real measurement
# ---------------------------------------------------------------------------
def real_measurement(run_on: str, cache_dir: str, seed: int, reservation_path: Optional[str]) -> dict:
    import scripts.mc_fit_arms as mfa
    from scripts.mc_f12_ensemble_rule import real_cells_kept_alive

    costs = mfa.registered_round_trip(run_on)
    cells, skipped, keep = real_cells_kept_alive(cache_dir)
    by_inst: Dict[str, list] = {}
    for c in cells:
        by_inst.setdefault(c.instrument, []).append(c)
    rows, excluded = {}, {}
    for inst, cs in sorted(by_inst.items()):
        cinfo = costs.get(inst, {"state": "ABSENT", "reason": "not in VENUE_FOR"})
        if cinfo.get("state") != "REGISTERED":
            excluded[inst] = cinfo.get("reason", "ABSENT")
            continue
        cost = cinfo["round_trip"]
        cs = sorted(cs, key=lambda c: c.family)
        members = [c.members[c.candidate_key] for c in cs]
        dates = members[0].dates
        n = min(len(m.pos) for m in members)
        fam_pos = [m.pos[:n] for m in members]
        ret = members[0].logret[:n]
        dated = list(zip(dates[:n], ret))
        reservation = "not requested"
        if reservation_path:
            try:
                _b, r = ho.reserve_dated(reservation_path, dated, instrument=inst, bar_size="1d",
                                         reserved_on=run_on)
                reservation = f"recorded={r is not None} boundary={_b.boundary_label}"
            except Exception as exc:                        # noqa: BLE001
                reservation = f"REFUSED {type(exc).__name__}: {exc}"
        bnd = ho.boundary_for_dated(dated)
        dev = bnd.index
        sp = {"fit": (0, int(dev * FIT_SHARE)), "validate": (int(dev * FIT_SHARE), dev),
              "holdout": (dev, n)}
        row = {"cost_bps": cinfo["round_trip_bps"], "families": [c.family for c in cs],
               "bars": n, "holdout_bars": n - dev, "first_holdout_date": dates[dev],
               "reservation": reservation}
        for label, c in (("registered", cost), ("zero", 0.0), ("bps160", 0.016)):
            pos = arm_positions(fam_pos, ret, c, sp["fit"])
            nets = arm_nets(pos, ret, c)
            a, b = sp["holdout"]
            entry = {"holdout_sr": {k: round(sharpe(v[a:b]), 4) for k, v in nets.items()},
                     "validate_sr": {k: round(sharpe(v[sp["validate"][0]:sp["validate"][1]]), 4)
                                     for k, v in nets.items()}}
            best_i = max(range(len(fam_pos)),
                         key=lambda i: (sharpe(family_nets([fam_pos[i]], ret, c)[0][sp["fit"][0]:sp["fit"][1]]), -i))
            entry["B_family"] = cs[best_i].family
            if label == "registered":
                cand, res = spa_on_holdout(nets, sp["holdout"], resamples=hs.KC4_RESAMPLES, seed=hs.KC4_SEED)
                entry["spa"] = {"candidate": cand, "p_consistent": round(res.p_consistent, 4),
                                "p_lower": round(res.p_lower, 4), "p_upper": round(res.p_upper, 4),
                                "reject": hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)}
            row[label] = entry
        rows[inst] = row
    across = {}
    for k in WEIGHTED:
        d = [rows[i]["registered"]["holdout_sr"][k] - rows[i]["registered"]["holdout_sr"]["B"] for i in rows]
        across[k] = paired(d) if d else None
    del keep
    return {"run_on": run_on, "instruments": rows, "excluded": excluded,
            "skipped": skipped, "across_vs_B": across}


def verdict(real: dict) -> str:
    acr = {k: v for k, v in real["across_vs_B"].items() if v}
    if not acr:
        return "NO INSTRUMENTS"
    rejects = any(r["registered"]["spa"]["reject"] for r in real["instruments"].values())
    ups = [k for k, v in acr.items() if k != "V" and v["mean"] >= v["se"]]
    downs = [k for k, v in acr.items() if k != "V" and v["mean"] <= -v["se"]]
    weighted = [k for k in acr if k != "V"]
    if ups and rejects:
        return f"ADDS EDGE ({', '.join(ups)})"
    if not ups and not downs:
        return "EQUIVALENT"
    if len(downs) == len(weighted):
        return "WORSE"
    return "MIXED"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--run-on")
    ap.add_argument("--cache-dir", default="data/cache")
    ap.add_argument("--reserve", help="holdout reservation file (records the look)")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed}
    code = 0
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
