"""F14 / CL-984 (c), step 4 GATE: which daily field a non-US equity's file
should mean, in planted worlds. Pre-registered at research/R-CL984-daily-field-
alternation.md section 15 (commit d0ce86c6), committed alone before any scored run.

Worlds: 2,520 daily bars, iid normal log returns (drift 0.06, vol 0.25 a year),
quarterly dividends at a yield y ~ U[0.01, 0.06] (raw close drops by
D = y/4 x the previous close on the ex-date), kinds DIV, SPLIT (plus one
unconfirmed split, ratio in {2, 5, 10, 50}, in the middle 80%) and TWIN.
Truth = total return (dividend reinvested); Adjusted = multiplicative
back-adjustment as of the download bar; Raw = traded close.

Policies: c1 (everything reads Adjusted), c2 (everything reads Raw, a plant),
c0 (judge Adjusted, forward Raw, a plant). Criteria K1-K4 per cell, exactly as
the pre-registration states. Pure simulation, stdout only, writes nothing.

    py -3.14 scripts/mc_cl984_field_choice.py [--seed FRESH] [--worlds 200]

Readings the pre-registration left open, fixed here before any result:
  * the ex-dates are bars 63, 126, ..., 2457; the "download before the last
    dividend" is the first 2457 bars with every event before bar 2457 applied;
  * K1's statistic is |mean over worlds of (ann on Adjusted - ann on Truth)|,
    each world's positions computed on Adjusted (c1) or Raw (c2 plant);
  * K3's c0 statistic is mean over worlds of |judge - forward|, against
    0.5 x the mean planted y of the cell; the plant "fails as stated" when
    that statistic is >= the line.
"""

import argparse

import numpy as np

N = 2520
MU, SIG = 0.06 / 252, 0.25 / np.sqrt(252)
EVERY = 63
Y_LO, Y_HI = 0.01, 0.06
RATIOS = (2, 5, 10, 50)
KINDS = ("DIV", "SPLIT", "TWIN")
RULES = ("ma_cross", "breakout", "buy_hold")
FIXED_SEEDS = (984, 20261129)
K1_TOL, K2_TOL, K3_FRAC, K4_TOL = 0.002, 0.01, 0.5, 0.01
T1 = N - EVERY                         # 2457: the last ex-date

R24 = {
    "red": ["c2 fails K1 (Raw drops the dividend)",
            "c2 fails K2 (Raw carries the unconfirmed split)",
            "c0 fails K3 (judge and forward read different fields)"],
    "green": ["TWIN: Raw equals Adjusted bar for bar; every criterion passes"],
    "same_path": "world() and evaluate()",
    "seeds": {"fixed": [984, 20261129], "fresh": "--seed (declared 7)"},
}


def world(rng, kind):
    """(truth, adjusted_full, adjusted_at_T1, raw, y)."""
    r = rng.normal(MU, SIG, N)
    y = rng.uniform(Y_LO, Y_HI) if kind != "TWIN" else 0.0
    close = np.empty(N)                # unsplit traded close
    div = np.zeros(N)
    close[0] = 100.0
    for t in range(1, N):
        c = close[t - 1] * np.exp(r[t])
        if y and t % EVERY == 0:
            div[t] = (y / 4) * close[t - 1]
            c -= div[t]
        close[t] = c
    truth = 100.0 * np.exp(np.cumsum(np.r_[0.0, r[1:]]))
    split_at, ratio = None, 1
    if kind == "SPLIT":
        split_at = int(rng.integers(int(0.1 * N), int(0.9 * N)))
        ratio = int(rng.choice(RATIOS))
    raw = close.copy()
    if split_at is not None:
        raw[split_at:] /= ratio

    def adjusted(upto):
        """Back-adjusted as downloaded with bars [0, upto): every event at a
        bar e < upto scales the bars before e."""
        f = np.ones(upto)
        for e in range(1, upto):
            if div[e]:
                f[:e] *= 1.0 - div[e] / close[e - 1]
            if split_at is not None and e == split_at:
                f[:e] /= ratio
        return raw[:upto] * f

    return truth, adjusted(N), adjusted(T1), raw, y


def positions(s, rule):
    n = len(s)
    pos = np.zeros(n)
    if rule == "buy_hold":
        pos[100:] = 1.0
    elif rule == "ma_cross":
        c = np.cumsum(np.r_[0.0, s])
        for t in range(99, n):
            fast = (c[t + 1] - c[t - 19]) / 20
            slow = (c[t + 1] - c[t - 99]) / 100
            pos[t] = 1.0 if fast > slow else 0.0
    elif rule == "breakout":
        w55 = np.lib.stride_tricks.sliding_window_view(s, 55)
        w20 = np.lib.stride_tricks.sliding_window_view(s, 20)
        hi = w55.max(axis=1)           # hi[k] = max s[k..k+54]
        lo = w20.min(axis=1)
        inpos = False
        for t in range(55, n):
            if not inpos and s[t] > hi[t - 55]:
                inpos = True
            elif inpos and s[t] < lo[t - 20]:
                inpos = False
            pos[t] = 1.0 if inpos else 0.0
    return pos


def ann(pos, s):
    ret = s[1:] / s[:-1] - 1.0
    return 252.0 * float(np.mean(pos[:-1] * ret))


def evaluate(seed, worlds):
    out = {}
    for ki, kind in enumerate(KINDS):
        rng = np.random.default_rng([seed, ki])
        acc = {rule: {"k1_c1": [], "k1_c2": [], "k2_c1": 0.0, "k2_c2": 0.0,
                      "k3_c1": [], "k3_c0": [], "k4": [], "y": [], "twin_eq": True}
               for rule in RULES}
        for _ in range(worlds):
            truth, adj, adj_t1, raw, y = world(rng, kind)
            tr_ret, adj_ret, raw_ret = (truth[1:] / truth[:-1] - 1,
                                        adj[1:] / adj[:-1] - 1, raw[1:] / raw[:-1] - 1)
            for rule in RULES:
                a = acc[rule]
                p_adj, p_raw = positions(adj, rule), positions(raw, rule)
                a["k1_c1"].append(ann(p_adj, adj) - ann(p_adj, truth))
                a["k1_c2"].append(ann(p_raw, raw) - ann(p_raw, truth))
                a["k2_c1"] = max(a["k2_c1"], float(np.max(np.abs(adj_ret - tr_ret))))
                a["k2_c2"] = max(a["k2_c2"], float(np.max(np.abs(raw_ret - tr_ret))))
                judge = ann(p_adj, adj)
                a["k3_c1"].append(abs(judge - ann(p_adj, adj)))
                a["k3_c0"].append(abs(judge - ann(p_raw, raw)))
                if rule != "buy_hold":
                    a["k4"].append(float(np.mean(positions(adj_t1, rule)
                                                 != p_adj[:T1])))
                a["y"].append(y)
                if kind == "TWIN" and not np.allclose(raw, adj, rtol=1e-12, atol=0):
                    a["twin_eq"] = False
        for rule in RULES:
            a = acc[rule]
            out[(kind, rule)] = {
                "k1_c1": abs(float(np.mean(a["k1_c1"]))),
                "k1_c2": abs(float(np.mean(a["k1_c2"]))),
                "k2_c1": a["k2_c1"], "k2_c2": a["k2_c2"],
                "k3_c1": float(np.mean(a["k3_c1"])),
                "k3_c0": float(np.mean(a["k3_c0"])),
                "k3_line": K3_FRAC * float(np.mean(a["y"])),
                "k4": float(np.mean(a["k4"])) if a["k4"] else None,
                "twin_eq": a["twin_eq"],
            }
    return out


def verdicts(kind, rule, m):
    v = {}
    if kind in ("DIV", "SPLIT"):
        v["K1 c1"] = m["k1_c1"] <= K1_TOL
        v["K1 c2 plant fails"] = m["k1_c2"] > K1_TOL
        v["K3 c1"] = m["k3_c1"] == 0.0
        v["K3 c0 plant fails"] = m["k3_c0"] >= m["k3_line"]
        if m["k4"] is not None:
            v["K4 c1"] = m["k4"] <= K4_TOL
    if kind == "SPLIT":
        v["K2 c1"] = m["k2_c1"] <= K2_TOL
        v["K2 c2 plant fails"] = m["k2_c2"] > K2_TOL
    if kind == "TWIN":
        v["twin Raw == Adjusted"] = m["twin_eq"]
        v["twin K1 c1"] = m["k1_c1"] <= K1_TOL
        v["twin K3 c1"] = m["k3_c1"] == 0.0
        if m["k4"] is not None:
            v["twin K4 c1"] = m["k4"] <= K4_TOL
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="the fresh seed")
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args()
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    crit_ok, plants_ok = True, True
    for seed in seeds:
        res = evaluate(seed, a.worlds)
        print(f"\n=== seed {seed}, {a.worlds} worlds per cell ===")
        print("kind   rule      K1c1     K1c2     K2c1     K2c2     K3c1   K3c0     K3line   K4       verdicts")
        for (kind, rule), m in res.items():
            v = verdicts(kind, rule, m)
            k4 = f"{m['k4']:.5f}" if m["k4"] is not None else "   -   "
            fails = [k for k, ok in v.items() if not ok]
            print(f"{kind:<6} {rule:<9} {m['k1_c1']:.5f}  {m['k1_c2']:.5f}  {m['k2_c1']:.5f}  "
                  f"{m['k2_c2']:.5f}  {m['k3_c1']:.3f}  {m['k3_c0']:.5f}  {m['k3_line']:.5f}  {k4}  "
                  + ("all hold" if not fails else "NOT HOLDING: " + "; ".join(fails)))
            for k, ok in v.items():
                if not ok:
                    if "plant" in k:
                        plants_ok = False
                    else:
                        crit_ok = False
    print("\nCRITERIA (K1-K4 for c1, twin):", "ALL PASS" if crit_ok else "A CRITERION FAILS")
    print("PLANTS (c2 on K1/K2, c0 on K3):", "ALL FAIL AS STATED" if plants_ok
          else "A PLANT DID NOT FAIL AS STATED (a defect of the gate, reported)")


if __name__ == "__main__":
    main()
