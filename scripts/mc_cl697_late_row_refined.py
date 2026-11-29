"""F176 / CL-697 provisional (b), STEP 4 of the four-step method: the REFINED
option set, pre-registered and simulated. Steps 1-3 (break-test each option
alone, research at each break, refine) are the research note's dated addition
of 2026-11-17 headed "FOUR-STEP REDO". This script's sha256 is committed to the
record BEFORE its first run (amos-assistant, 2026-11-17).

THE REFINED SET (late row = a judgement whose `judged_on` week is already
closed; weekly BHY at q 0.05 is ruled, f5c169cc, and is not varied):

  NEXT_FIXED  joins the earliest week now closing, counted once in its m,
              passed or failed (NEXT with CL-759 fixed);
  REFUSE      never a discovery, counted in no m;
  QUARANTINE  REFUSE, plus ONE fresh re-judgement of the same cell (same truth,
              a new p) entering the next live week's family as an on-time row;
  WNEXT       joins the next week with p-value weight w = 0.2 under weighted
              BHY (Blanchard & Roquain 2008: weights averaging <= 1 keep the
              step-up valid under any dependence; on-time rows weight 1);
  OWN_LORD    every late row, across all weeks, is ONE online family in
              arrival order, controlled by LORD++ at q 0.05 (Javanmard &
              Montanari 2018; Ramdas et al. 2017).

PLANTS (must read RED, the dropped options): --plant-own (m = 1 per late row)
and --plant-reopen (any retraction of a closed week's promotion).

THE WORLD is the earlier script's, unchanged (scripts/mc_cl697_late_row_family.py):
m 613 a week, pi {0.02, 0.10}, MU 3.5, 26 weeks, lag 1-4 weeks, worlds
random (honest rerun) and selective (nulls with p ~ U(0, 0.05)); f {0, 0.001,
0.01, 0.065} gated, 0.20 stress (reported only). 200 reps.

GATES, fixed now:
  GREEN  NEXT_FIXED, REFUSE, QUARANTINE, WNEXT: mean weekly FDR <= 0.05 + 2se
         at every gated f, both worlds, both pi.
  GREEN  OWN_LORD: late-family FDR (mean over reps of V/max(R,1) of the whole
         run's late family) <= 0.05 + 2se at every gated f > 0 in the RANDOM
         world. The selective world is reported, not gated: its late "p" is
         not a valid p-value, so LORD's guarantee does not apply to it.
  RED    each plant at some gated f > 0.

DECISION RULE, fixed now: among the options GREEN on every gate, prefer the
fewest late FALSE discoveries in the selective world summed over gated f and
both pi; ties (within 1 over 200 reps) broken by the higher total power at
f 0.065 in the random world, pi 0.02.

BASIS (R1): q ruled (f5c169cc); m derived from data (research note §9);
w 0.2 chosen a priori (strict enough that a selected late null needs p below
one fifth of an on-time row's bar, loose enough that an honest real edge at
MU 3.5 can still pass); LORD++ constants from Ramdas et al. 2017 (W0 = q/2,
gamma_j = 0.0772 * log(max(j,2)) / (j exp(sqrt(log j)))); everything else as
the earlier script.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

import numpy as np
from scipy.stats import norm

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research.look_ledger import harmonic, step_up  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-own: each late row its own family (m = 1); late-family FDR > 0.05 + 2se at a gated f > 0 -> RED",
            "--plant-reopen: closed weeks re-controlled with their late rows; any retraction at a gated f > 0 -> RED"],
    "green": ["unplanted: NEXT_FIXED, REFUSE, QUARANTINE, WNEXT weekly FDR <= 0.05 + 2se, and OWN_LORD random-world late FDR <= 0.05 + 2se, at every gated f; exit 0"],
    "same_path": "the earlier script's world and draws; the policies only route the late rows",
    "seeds": {"fixed": [20261119], "fresh": [20261120]},
}

M = 613
Q = 0.05
DOOR = 0.05
MU = 3.5
W_LATE = 0.2
PIS = (0.02, 0.10)
FS = (0.0, 0.001, 0.01, 0.065, 0.20)
GATED = (0.0, 0.001, 0.01, 0.065)
WORLDS = ("random", "selective")
WEEKS = 26
POLICIES = ("NEXT_FIXED", "REFUSE", "QUARANTINE", "WNEXT", "OWN_LORD", "OWN", "REOPEN")
OUT = os.path.join("artifacts", "mc_cl697_late_row_refined.json")
_C = {}


def _c(m):
    if m not in _C:
        _C[m] = harmonic(m)
    return _C[m]


def _bhy(p):
    if len(p) == 0:
        return np.zeros(0, bool)
    rej, _ = step_up(list(map(float, p)), q=Q, c=_c(len(p)))
    out = np.zeros(len(p), bool)
    out[list(rej)] = True
    return out & (np.asarray(p) <= DOOR)


def _wbhy(p, w):
    """Weighted BHY: the step-up on p / w (Blanchard & Roquain 2008); the door
    still reads the raw p."""
    pw = np.minimum(np.asarray(p) / np.asarray(w), 1.0)
    if len(pw) == 0:
        return np.zeros(0, bool)
    rej, _ = step_up(list(map(float, pw)), q=Q, c=_c(len(pw)))
    out = np.zeros(len(pw), bool)
    out[list(rej)] = True
    return out & (np.asarray(p) <= DOOR)


def _gamma(j):
    return 0.07720838 * math.log(max(j, 2)) / (j * math.exp(math.sqrt(math.log(j))))


def _lord(p):
    """LORD++ (Ramdas et al. 2017) over a stream in arrival order, level Q."""
    w0 = Q / 2
    taus, out = [], []
    for t, pt in enumerate(p, start=1):
        a = _gamma(t) * w0
        if taus:
            a += (Q - w0) * _gamma(t - taus[0])
            a += Q * sum(_gamma(t - tj) for tj in taus[1:])
        r = pt <= a
        out.append(r)
        if r:
            taus.append(t)
    return np.asarray(out, bool)


def _draw(rng, n, pi):
    alt = rng.random(n) < pi
    return alt, norm.sf(rng.standard_normal(n) + np.where(alt, MU, 0.0))


def _fresh(rng, alt):
    return norm.sf(rng.standard_normal(len(alt)) + np.where(alt, MU, 0.0))


def _late(rng, n, pi, world):
    if world == "random":
        return _draw(rng, n, pi)
    return np.zeros(n, bool), rng.random(n) * DOOR


def _acc():
    return {"fdp": [], "tp": 0, "alt": 0, "late_v": 0, "late_r": 0, "retract": 0}


def one_rep(rng, pi, f, world):
    weeks = [_draw(rng, M, pi) for _ in range(WEEKS)]
    late = []
    for w in range(WEEKS):
        n = rng.binomial(M, f) if f > 0 else 0
        a, p = _late(rng, n, pi, world)
        org = w - rng.integers(1, 5, n)
        k = org >= 0
        late.append((a[k], p[k], org[k]))
    # one fresh re-judgement per late row, drawn once, used by QUARANTINE only
    fresh = [_fresh(rng, la) for la, _, _ in late]
    n_alt = sum(int(a.sum()) for a, _ in weeks) + sum(int(a.sum()) for a, _, _ in late)
    res = {k: _acc() for k in POLICIES}
    for w in range(WEEKS):
        a0, p0 = weeks[w]
        la, lp, _ = late[w]
        z0, z1 = np.zeros(len(a0), bool), np.ones(len(la), bool)
        fam = {
            "NEXT_FIXED": (np.r_[a0, la], np.r_[p0, lp], np.r_[z0, z1], None),
            "REFUSE": (a0, p0, z0, None),
            "WNEXT": (np.r_[a0, la], np.r_[p0, lp], np.r_[z0, z1],
                      np.r_[np.ones(len(a0)), np.full(len(la), W_LATE)]),
            "OWN": (a0, p0, z0, None),
            "OWN_LORD": (a0, p0, z0, None),
        }
        if w >= 1:  # the re-judgements of rows that ARRIVED last week
            qa, qf = late[w - 1][0], fresh[w - 1]
            fam["QUARANTINE"] = (np.r_[a0, qa], np.r_[p0, qf],
                                 np.r_[z0, np.ones(len(qa), bool)], None)
        else:
            fam["QUARANTINE"] = (a0, p0, z0, None)
        for pol, (a, p, is_l, wt) in fam.items():
            d = _wbhy(p, wt) if wt is not None else _bhy(p)
            r = res[pol]
            v, rr = int((d & ~a).sum()), int(d.sum())
            r["fdp"].append(v / max(rr, 1))
            r["tp"] += int((d & a).sum())
            if pol in ("NEXT_FIXED", "WNEXT"):
                r["late_v"] += int((d & ~a & is_l).sum())
                r["late_r"] += int((d & is_l).sum())
        if len(la):
            dl = lp <= Q
            res["OWN"]["late_v"] += int((dl & ~la).sum())
            res["OWN"]["late_r"] += int(dl.sum())
            res["OWN"]["tp"] += int((dl & la).sum())
    # OWN_LORD: the whole run's late rows, in arrival order, one online family
    la_all = np.concatenate([x[0] for x in late]) if late else np.zeros(0, bool)
    lp_all = np.concatenate([x[1] for x in late]) if late else np.zeros(0)
    dl = _lord(lp_all) & (lp_all <= DOOR)
    res["OWN_LORD"]["late_v"] = int((dl & ~la_all).sum())
    res["OWN_LORD"]["late_r"] = int(dl.sum())
    res["OWN_LORD"]["tp"] += int((dl & la_all).sum())
    # REOPEN (plant): re-control every week with the late rows dated into it
    for w in range(WEEKS):
        a0, p0 = weeks[w]
        first = _bhy(p0)
        ex_a = [late[u][0][late[u][2] == w] for u in range(WEEKS)]
        ex_p = [late[u][1][late[u][2] == w] for u in range(WEEKS)]
        a, p = np.concatenate([a0] + ex_a), np.concatenate([p0] + ex_p)
        d = _bhy(p)
        res["REOPEN"]["retract"] += int((first & ~d[:len(p0)]).sum())
        res["REOPEN"]["fdp"].append(int((d & ~a).sum()) / max(int(d.sum()), 1))
        res["REOPEN"]["tp"] += int((d & a).sum())
        res["REOPEN"]["late_v"] += int((d[len(p0):] & ~a[len(p0):]).sum())
        res["REOPEN"]["late_r"] += int(d[len(p0):].sum())
    for k in res:
        res[k]["alt"] = n_alt
    return res


def run(seed, reps, plant_own=False, plant_reopen=False):
    rows, red = [], []
    for wi, world in enumerate(WORLDS):
        for pi_i, pi in enumerate(PIS):
            for f_i, f in enumerate(FS):
                rng = np.random.default_rng([seed, wi, pi_i, f_i])
                acc = {k: _acc() for k in POLICIES}
                late_fdp = {k: [] for k in ("OWN_LORD", "OWN")}
                for _ in range(reps):
                    r = one_rep(rng, pi, f, world)
                    for k, v in r.items():
                        acc[k]["fdp"].extend(v["fdp"])
                        for x in ("tp", "alt", "late_v", "late_r", "retract"):
                            acc[k][x] += v[x]
                        if k in late_fdp and f > 0:
                            late_fdp[k].append(v["late_v"] / max(v["late_r"], 1))
                for k, a in acc.items():
                    fd = np.asarray(a["fdp"], float)
                    fdr = float(fd.mean()) if len(fd) else 0.0
                    se = float(fd.std(ddof=1) / np.sqrt(len(fd))) if len(fd) > 1 else 0.0
                    lf = np.asarray(late_fdp.get(k, []), float)
                    lfdr = float(lf.mean()) if len(lf) else 0.0
                    lse = float(lf.std(ddof=1) / np.sqrt(len(lf))) if len(lf) > 1 else 0.0
                    row = {"world": world, "pi": pi, "f": f, "policy": k, "fdr": fdr, "fdr_se": se,
                           "power": a["tp"] / max(a["alt"], 1), "late_v": a["late_v"], "late_r": a["late_r"],
                           "late_fdr_run": lfdr, "late_fdr_run_se": lse,
                           "retractions_per_year": a["retract"] / reps * 52 / WEEKS}
                    rows.append(row)
                    if f not in GATED:
                        continue
                    if k in ("NEXT_FIXED", "REFUSE", "QUARANTINE", "WNEXT") and fdr > Q + 2 * se:
                        red.append(f"{k} {world} pi={pi} f={f}: weekly FDR {fdr:.4f} > {Q} + 2se ({se:.4f})")
                    if k == "OWN_LORD" and world == "random" and f > 0 and lfdr > Q + 2 * lse:
                        red.append(f"OWN_LORD random pi={pi} f={f}: late-family FDR {lfdr:.4f} > {Q} + 2se ({lse:.4f})")
                    if plant_own and k == "OWN" and f > 0 and lfdr > Q + 2 * lse:
                        red.append(f"OWN (plant) {world} pi={pi} f={f}: late-family FDR {lfdr:.3f}")
                    if plant_reopen and k == "REOPEN" and f > 0 and a["retract"] > 0:
                        red.append(f"REOPEN (plant) {world} pi={pi} f={f}: {a['retract']} retraction(s)")
    return rows, red


def decide(rows):
    """The pre-registered decision rule over the GREEN options."""
    cands = ("NEXT_FIXED", "REFUSE", "QUARANTINE", "WNEXT", "OWN_LORD")
    sel = {k: sum(r["late_v"] for r in rows if r["policy"] == k and r["world"] == "selective"
                  and r["f"] in GATED) for k in cands}
    pw = {k: next(r["power"] for r in rows if r["policy"] == k and r["world"] == "random"
                  and r["f"] == 0.065 and r["pi"] == 0.02) for k in cands}
    best = min(sel.values())
    tied = [k for k in cands if sel[k] - best <= 1]
    return {"selective_late_false": sel, "power_f0.065_pi0.02": pw,
            "chosen": max(tied, key=lambda k: pw[k]), "tied_on_rule_1": tied}


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261119)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--plant-own", action="store_true")
    ap.add_argument("--plant-reopen", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    rows, red = run(a.seed, a.reps, a.plant_own, a.plant_reopen)
    planted = a.plant_own or a.plant_reopen
    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    dec = decide(rows)
    art = {"script_sha256": sha, "seed": a.seed, "reps": a.reps, "weeks": WEEKS, "m": M, "mu": MU,
           "w_late": W_LATE, "plants": {"own": a.plant_own, "reopen": a.plant_reopen},
           "decision": dec, "rows": rows, "red": red, "R24": R24}
    if a.artifact or not planted:
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    print(f"{'world':9s} {'pi':>4s} {'f':>5s} {'policy':10s} {'FDR':>6s} {'se':>6s} {'power':>6s} "
          f"{'lateV':>6s} {'lateR':>6s} {'runLFDR':>7s} {'retr/y':>7s}")
    for r in rows:
        print(f"{r['world']:9s} {r['pi']:4.2f} {r['f']:5.3f} {r['policy']:10s} {r['fdr']:6.4f} "
              f"{r['fdr_se']:6.4f} {r['power']:6.3f} {r['late_v']:6d} {r['late_r']:6d} "
              f"{r['late_fdr_run']:7.3f} {r['retractions_per_year']:7.2f}")
    print("DECISION:", json.dumps(dec))
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red[:12]:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
