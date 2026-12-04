"""MC gate for F174 / CL-695, R-CL695-3 (research/R-CL695-3-pit-capture.md, pre-registration
248826e2): does the pooled up-share-against-down-share test on the point-in-time replays hold its
size under dependence, convexity and selection, and what power does it have?

THE STATISTIC (one rule, one window): U = sum(p r | r > 0) / sum(r | r > 0), D likewise on r < 0,
S = U - D. S is LINEAR in the position path: S = sum_t p_t w_t with w_t = r_t (1{r_t > 0} / su -
1{r_t < 0} / sd). So S under EVERY circular shift k of the path is one FFT cross-correlation:
S(k) = sum_t w_t p[(t - k) mod n] = ifft(fft(w) * conj(fft(p)))[k].

THE TEST (section 4.1's fixed form): mean S over rules with exposure > 0, against a JOINT
calendar-time circular shift. One offset D in days per replicate, uniform on [0.05, 0.95] x 3650
days, applied to every rule: rule i shifts by k_i = round((D mod span_i) / span_i * n_i) bars,
wrapped within its own window. That converts the common calendar offset into bars by the rule's
own bar density. It is the gate's form of the scratch analysis in section 3, which mapped D date
by date. One-sided p = (1 + #{mean_b >= mean_obs}) / (1 + B). Per rule, p from the same joint
replicates, then BH at 0.05. The independent-shift null (each rule its own D) runs beside it.

WORLDS (W0-W4) and CRITERIA (C1-C6) are the pre-registration's, carried in R24 below.

    py -3.14 scripts/mc_cl695_pit_capture.py --sim [--fresh-seed N] --out PATH
    py -3.14 scripts/mc_cl695_pit_capture.py --real --root LIVE_TREE --out PATH        # exploratory re-read
    py -3.14 scripts/mc_cl695_pit_capture.py --confirm --root LIVE_TREE --n-star N --out PATH

No wall clock is read: dates come from the store, seeds are declared or passed in.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

R24 = {
    "SEEDS": (695, 20261204), "N_WORLDS": 200, "B_SIM": 199, "B_REAL": 9999,
    "REAL_SEEDS": (695, 20261205), "M": 115, "K": 86, "LEN": (300, 2900), "DEV": 1500,
    "VOL": 0.02, "DF": 4, "LOAD": 0.5, "LOAD_W1": 0.8, "FLIP_W1": 0.10, "EXPOSURE": 0.28,
    "SPELL": 10, "MA": 50, "Q": (0.009, 0.018, 0.027), "CANDIDATES_W4": 10,
    "M_POWER": (115, 230, 345, 460), "N_POWER": 100, "OFFSET_DAYS": 3650.0, "OFFSET_U": (0.05, 0.95),
    "ALPHA": 0.05, "SIZE_BOUND": 0.081, "C4_SHARE": 0.9, "C5_POWER": 0.80, "C6_ANY_BH": 0.10,
    "LOOK_TAKEN_THROUGH": "2026-12-04", "CONFIRM_FROM": "2026-12-05", "LAG": 2,
}


# ---------------------------------------------------------------- the statistic and the null
def weights(r):
    r = np.asarray(r, float)
    up, dn = r > 0, r < 0
    su, sd = r[up].sum(), r[dn].sum()
    if su <= 0 or sd >= 0:
        return None
    return np.where(up, r / su, 0.0) - np.where(dn, r / sd, 0.0)


def all_shifts(p, w):
    """S(k) for every circular shift k = 0..n-1 of the position path p."""
    return np.real(np.fft.ifft(np.fft.fft(w) * np.conj(np.fft.fft(np.asarray(p, float)))))


def offsets(rng, b):
    lo, hi = R24["OFFSET_U"]
    return rng.uniform(lo, hi, size=b) * R24["OFFSET_DAYS"]


def shift_index(D, span, n):
    return np.rint(np.mod(D, span) / span * n).astype(int) % n


def bh_count(ps, alpha):
    ps = np.sort(np.asarray(ps))
    m = len(ps)
    ok = np.nonzero(ps <= alpha * np.arange(1, m + 1) / m)[0]
    return int(ok[-1] + 1) if len(ok) else 0


def test(rules, rng, B, independent=False):
    """rules: list of (Sk array over all shifts, span_days, n). Returns pooled p, per-rule p, BH."""
    obs = np.array([sk[0] for sk, _, _ in rules])
    reps = np.empty((B, len(rules)))
    D = offsets(rng, B)
    for i, (sk, span, n) in enumerate(rules):
        Di = offsets(rng, B) if independent else D
        reps[:, i] = sk[shift_index(Di, span, n)]
    mo = obs.mean()
    p_pool = (1 + np.sum(reps.mean(1) >= mo)) / (1 + B)
    p_rule = (1 + np.sum(reps >= obs[None, :], axis=0)) / (1 + B)
    return {"mean_S": float(mo), "p": float(p_pool), "bh": bh_count(p_rule, R24["ALPHA"]),
            "p_rule_min": float(p_rule.min())}


# ---------------------------------------------------------------- the synthetic worlds
def markov(rng, n, e=None, spell=None):
    e = R24["EXPOSURE"] if e is None else e
    spell = R24["SPELL"] if spell is None else spell
    off_mean = spell * (1 - e) / e
    out = np.empty(n)
    state = rng.random() < e
    i = 0
    while i < n:
        L = rng.geometric(1.0 / (spell if state else off_mean))
        out[i:i + L] = 1.0 if state else 0.0
        i += L
        state = not state
    return out


def panel(rng, k, T, load):
    f = rng.standard_t(R24["DF"], size=T)
    e = rng.standard_t(R24["DF"], size=(k, T))
    x = load * f[None, :] + math.sqrt(1 - load ** 2) * e
    return x / x.std() * R24["VOL"]


def rule_entry(p, r):
    w = weights(r)
    if w is None or np.mean(p) <= 0:
        return None
    return (all_shifts(p, w), float(len(r)), len(r))


def world(kind, rng, M, q=0.0):
    K = max(1, round(M * R24["K"] / R24["M"]))
    lo, hi = R24["LEN"]
    lens = rng.integers(lo, hi + 1, size=M)
    extra = R24["DEV"] + R24["MA"] + 1
    T = hi + extra
    R = panel(rng, K, T, R24["LOAD_W1"] if kind == "W1" else R24["LOAD"])
    rules, dev_minus_win = [], []
    shared = {}
    for i in range(M):
        k, n = i % K, int(lens[i])
        r = R[k, T - n:]
        if kind in ("W0", "W3"):
            p = markov(rng, n)
            if kind == "W3":
                peek = rng.random(n) < q
                p = np.where(peek, (r > 0).astype(float), p)
        elif kind == "W1":
            if k not in shared:
                shared[k] = markov(rng, T)
            base = shared[k][T - n:]
            flip = rng.random(n) < R24["FLIP_W1"]
            p = np.where(flip, 1.0 - base, base)
        elif kind == "W2":
            price = np.cumprod(1.0 + R[k])
            ma = np.convolve(price, np.ones(R24["MA"]) / R24["MA"], mode="full")[:T]
            sig = (price > ma).astype(float)
            sig[:R24["MA"]] = 0.0
            p = np.concatenate([[0.0], sig[:-1]])[T - n:]  # decided on the bar before
        elif kind == "W4":
            dev_r = R[k, T - n - R24["DEV"]:T - n]
            best, best_s = None, -np.inf
            for _ in range(R24["CANDIDATES_W4"]):
                path = markov(rng, R24["DEV"] + n)
                wd = weights(dev_r)
                s = float(np.dot(path[:R24["DEV"]], wd)) if wd is not None else -np.inf
                if s > best_s:
                    best, best_s = path, s
            p = best[R24["DEV"]:]
            ww = weights(r)
            if ww is not None:
                dev_minus_win.append(best_s - float(np.dot(p, ww)))
        else:
            raise ValueError(kind)
        ent = rule_entry(p, r)
        if ent is not None:
            rules.append(ent)
    return rules, dev_minus_win


def run_sim(seed):
    B, N, a = R24["B_SIM"], R24["N_WORLDS"], R24["ALPHA"]
    out = {}
    for code, kind in enumerate(("W0", "W1", "W2", "W4")):
        rej, rej_ind, any_bh, inflate, meanS = 0, 0, 0, 0, []
        for w in range(N):
            rng = np.random.default_rng([seed, code, w])
            rules, dmw = world(kind, rng, R24["M"])
            t = test(rules, rng, B)
            rej += t["p"] <= a
            any_bh += t["bh"] > 0
            meanS.append(t["mean_S"])
            if kind in ("W0", "W1"):
                rej_ind += test(rules, rng, B, independent=True)["p"] <= a
            if kind == "W4":
                inflate += (np.mean(dmw) > 0) if dmw else 0
        out[kind] = {"reject": rej / N, "any_bh": any_bh / N, "mean_S": float(np.mean(meanS))}
        if kind in ("W0", "W1"):
            out[kind]["reject_independent"] = rej_ind / N
        if kind == "W4":
            out[kind]["dev_above_window_share"] = inflate / N
    power = {}
    for qi, q in enumerate(R24["Q"]):
        for M in R24["M_POWER"]:
            n_w = N if M == R24["M"] else R24["N_POWER"]
            rej, ms = 0, []
            for w in range(n_w):
                rng = np.random.default_rng([seed, 10 + qi, M, w])
                rules, _ = world("W3", rng, M, q=q)
                t = test(rules, rng, B)
                rej += t["p"] <= a
                ms.append(t["mean_S"])
            power[f"q={q}|M={M}"] = {"power": rej / n_w, "mean_S": float(np.mean(ms)), "worlds": n_w}
    out["W3"] = power
    nstar = next((M for M in R24["M_POWER"] if power[f"q={R24['Q'][0]}|M={M}"]["power"] >= R24["C5_POWER"]),
                 None)
    b = R24["SIZE_BOUND"]
    crit = {
        "C1": out["W0"]["reject"] <= b,
        "C2": out["W1"]["reject"] <= b and out["W1"]["reject_independent"] > out["W1"]["reject"],
        "C3": out["W2"]["reject"] <= b,
        "C4": out["W4"]["reject"] <= b and out["W4"]["dev_above_window_share"] >= R24["C4_SHARE"],
        "C5": power[f"q={R24['Q'][2]}|M={R24['M']}"]["power"] >= R24["C5_POWER"],
        "C6": out["W0"]["any_bh"] <= R24["C6_ANY_BH"],
    }
    return {"seed": seed, "worlds": out, "criteria": crit, "all_pass": all(crit.values()),
            "n_star": nstar if nstar is not None else "above 460"}


# ---------------------------------------------------------------- the real replays
def _days(s):
    s = s.strip()
    d = (dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M") if len(s) > 10
         else dt.datetime.strptime(s[:10], "%Y-%m-%d"))
    return d.toordinal() + d.hour / 24 + d.minute / 1440


def real_rules(root, keep):
    """Measure every replay row `keep(row)` admits, through the measurement script's own
    `measure` (the cache door, fetches refused), and return the test's rule entries."""
    import pathlib
    sys.path.insert(0, os.path.join(ROOT, "research"))
    import measure_cl695_pit_capture as mc
    from adaptive_apex.data_vendors import market_data as md
    root = pathlib.Path(root)
    md.CACHE = root / "data" / "cache"
    for name in ("eod_rows", "eodhd_minutes", "binance_minutes", "_api_key"):
        setattr(md, name, mc._no_fetch)
    rows = [r for r in mc._rows(root / "data" / "trials" / "pit_replays.jsonl") if keep(r)]
    sizes = mc.bar_sizes(root / "data" / "trials" / "kc4_pool.jsonl", {r["strategy_id"] for r in rows})
    entries, census = [], {"rows": len(rows), "measured": 0, "held": 0}
    for row in rows:
        bs = sizes.get(row["strategy_id"])
        if not bs:
            continue
        paths = {}
        m = mc.measure(row, bs, lag=R24["LAG"], shifts=1, seed=695, paths=paths)
        if m.get("state") != "MEASURED":
            continue
        census["measured"] += 1
        if m["exposure"] <= 0:
            continue
        pth = paths[row["strategy_id"]]
        t = [_days(x) for x in pth["dates"]]
        span = t[-1] - t[0] + (t[-1] - t[-2])
        ent = rule_entry(np.asarray(pth["p"]), np.asarray(pth["r"]))
        if ent is not None:
            entries.append((ent[0], span, ent[2]))
            census["held"] += 1
    return entries, census


def admissible(r):
    return (r.get("admissibility") or {}).get("state") == "ADMISSIBLE" and r.get("look_number") == 1


def run_real(root, *, confirm=False, n_star=None):
    if confirm:
        keep = lambda r: admissible(r) and str(r["replay_on"])[:10] >= R24["CONFIRM_FROM"]  # noqa: E731
    else:
        keep = lambda r: admissible(r) and str(r["replay_on"])[:10] <= R24["LOOK_TAKEN_THROUGH"]  # noqa: E731
    rules, census = real_rules(root, keep)
    res = {"kind": "CONFIRMATORY" if confirm else "EXPLORATORY (look already taken, section 3 O8d)",
           "census": census}
    if confirm and (n_star is None or census["held"] < n_star):
        res["state"] = f"NOT READ: {census['held']} held rules, the pre-registered read waits for {n_star}"
        return res
    for s in R24["REAL_SEEDS"]:
        res[f"seed {s}"] = test(rules, np.random.default_rng(s), R24["B_REAL"])
    res["rejects"] = all(res[f"seed {s}"]["p"] <= R24["ALPHA"] for s in R24["REAL_SEEDS"])
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sim", action="store_true")
    g.add_argument("--real", action="store_true")
    g.add_argument("--confirm", action="store_true")
    ap.add_argument("--fresh-seed", type=int, default=None)
    ap.add_argument("--root", default=None)
    ap.add_argument("--n-star", type=int, default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rec = {"gate": "scripts/mc_cl695_pit_capture.py", "prereg": "248826e2", "R24": R24}
    if a.sim:
        seeds = list(R24["SEEDS"]) + ([a.fresh_seed] if a.fresh_seed is not None else [])
        rec["runs"] = [run_sim(s) for s in seeds]
        fixed = [r for r in rec["runs"] if r["seed"] in R24["SEEDS"]]
        rec["fixed_seeds_all_pass"] = all(r["all_pass"] for r in fixed)
    else:
        if not a.root:
            ap.error("--real and --confirm need --root")
        rec["real"] = run_real(a.root, confirm=a.confirm, n_star=a.n_star)
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True, default=str) + "\n", a.out)
    print(json.dumps(rec.get("runs", rec.get("real")), indent=1, default=str)[:6000])
    return 0 if (not a.sim or rec["fixed_seeds_all_pass"]) else 1


if __name__ == "__main__":
    sys.exit(main())
