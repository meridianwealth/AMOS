"""F176 / CL-697, provisional (b) of addendum 1251: WHICH FAMILY does a row
judged into an already-closed week belong to?

Pre-registered 2026-11-17 (session A3) BEFORE the first run; the gates below
are not changed after seeing a result (R3: nothing about the check moves to
accommodate the answer).

THE QUESTION. `batch_control.close_due` controls each ISO week's judged rows
with BHY at q 0.05 (ruled, f5c169cc). A row whose `judged_on` falls in a week
already closed is LATE. Four policies:

  NEXT      (as specified)  the late row joins the earliest week now closing,
                            counted once in that week's m;
  NEXT_AB   (as BUILT, 5b99ac4f) NEXT for a late PENDING row, but a late
                            FAILED row is counted in no week's m (close_week
                            only gathers failures whose own week is closing);
  REFUSE                    the late row is never a discovery (counted in no m);
  REOPEN                    the closed week is re-controlled with the late
                            row added; earlier promotions may be RETRACTED;
  OWN                       the late row is its own family (m = 1).

THE WORLD. Each week m = 613 on-time judged rows (the measured weekly count,
research note §9). A fraction pi is a real edge with one-sided z shift MU;
the rest are null (p ~ U(0,1)). A door pass is p <= 0.05 (p <= 0.05 is
exactly MinTRL <= n, pinned by batch_control's tests). Late rows: L ~
Binomial(m, f) EXTRA judgements arriving in a week, dated 1-4 weeks back.
  random    late rows are drawn from the same mixture (an honest rerun);
  selective late rows are NULL with p ~ U(0, 0.05): the worst case, an
            operator re-running exactly the cells that will door-pass on
            noise. Reported as a stress world.

f grid: 0 (MEASURED 2026-11-17: zero past-week one-shot runs and zero
overlapping processes in bg_events.jsonl since 2026-10-13), 0.001, 0.01,
0.065 (the worst rate ever measured: 427 of 6,601 rows under the old
data-date key), and 0.20 (stress, reported, NOT gated).

GATES (gated f in {0, 0.001, 0.01, 0.065}; both worlds; both pi):
  GREEN  NEXT, NEXT_AB and REFUSE: mean weekly FDR (V / max(R,1) over the
         week's whole family, late rows included) <= 0.05 + 2 se;
         REOPEN is reported, OWN is reported.
  RED    --plant-own-family: the late rows routed by OWN; the late family's
         FDR > 0.05 + 2 se at some gated f > 0 -> RED (its m = 1 is the
         per-test level, the uncounted-trials failure).
  RED    --plant-reopen: the closed decision must stand ("The closed decision
         stands", batch_control docstring); REOPEN at some gated f > 0
         retracts a promotion -> RED.

BASIS of each figure (R1): q 0.05 ruled (f5c169cc); m 613 derived from data
(research note §9); pi {0.02, 0.10} as §9; MU 3.5 chosen a priori so that
BHY power at m 613 is mid-range (not 0, not 1), where a policy difference can
show; lag 1-4 weeks chosen a priori (the measured old-key lags: 156 <= 7
days, 212 of 8-30 days); weeks 26 and reps 200 chosen a priori for se.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import numpy as np
from scipy.stats import norm

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research.look_ledger import harmonic, step_up  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

R24 = {
    "red": ["--plant-own-family: late rows tested as their own family (m = 1); late-family FDR > 0.05 + 2se at a gated f > 0 -> RED",
            "--plant-reopen: closed weeks re-controlled with late rows; any retraction of a promotion at a gated f > 0 -> RED"],
    "green": ["unplanted: NEXT, NEXT_AB and REFUSE weekly FDR <= 0.05 + 2se at every gated f, both worlds, both pi; exit 0"],
    "same_path": "the same weekly worlds and seeds under every policy; the plants only re-route the late rows",
    "seeds": {"fixed": [20261117], "fresh": "--seed <run day> on demand"},
}

M = 613
Q = 0.05
DOOR = 0.05
MU = 3.5
PIS = (0.02, 0.10)
FS = (0.0, 0.001, 0.01, 0.065, 0.20)
GATED = (0.0, 0.001, 0.01, 0.065)
WORLDS = ("random", "selective")
WEEKS = 26
OUT = os.path.join("artifacts", "mc_cl697_late_row_family.json")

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
    return out


def _draw(rng, n, pi):
    alt = rng.random(n) < pi
    z = rng.standard_normal(n) + np.where(alt, MU, 0.0)
    return alt, norm.sf(z)


def _late(rng, n, pi, world):
    if world == "random":
        return _draw(rng, n, pi)
    return np.zeros(n, bool), rng.random(n) * DOOR


def one_rep(rng, pi, f, world):
    """One 26-week run: every policy over the SAME draws."""
    weeks = [_draw(rng, M, pi) for _ in range(WEEKS)]
    late = []  # per arrival week: (alt, p, origin_week)
    for w in range(WEEKS):
        n = rng.binomial(M, f) if f > 0 else 0
        a, p = _late(rng, n, pi, world)
        org = w - rng.integers(1, 5, n)
        keep = org >= 0
        late.append((a[keep], p[keep], org[keep]))
    res = {k: {"fdp": [], "tp": 0, "alt": 0, "late_v": 0, "late_r": 0,
               "retract": 0, "uncounted": 0}
           for k in ("NEXT", "NEXT_AB", "REFUSE", "REOPEN", "OWN")}
    n_alt = sum(int(a.sum()) for a, _ in weeks) + sum(int(a.sum()) for a, _, _ in late)
    # NEXT / NEXT_AB / REFUSE / OWN: week w closes over on-time rows of w
    # plus the late rows that ARRIVED in w (the week then closing).
    first_dec = []
    for w in range(WEEKS):
        a0, p0 = weeks[w]
        la, lp, _ = late[w]
        for pol in ("NEXT", "NEXT_AB", "REFUSE", "OWN"):
            if pol == "NEXT":
                a, p, is_l = np.r_[a0, la], np.r_[p0, lp], np.r_[np.zeros(len(a0), bool), np.ones(len(la), bool)]
            elif pol == "NEXT_AB":
                k = lp <= DOOR  # only late PENDING rows enter; late failures counted nowhere
                a, p = np.r_[a0, la[k]], np.r_[p0, lp[k]]
                is_l = np.r_[np.zeros(len(a0), bool), np.ones(int(k.sum()), bool)]
                res[pol]["uncounted"] += int((~k).sum())
            else:
                a, p, is_l = a0, p0, np.zeros(len(a0), bool)
            d = _bhy(p) & (p <= DOOR)
            if pol == "OWN" and len(la):
                dl = (lp <= Q)
                res[pol]["late_v"] += int((dl & ~la).sum())
                res[pol]["late_r"] += int(dl.sum())
                res[pol]["tp"] += int((dl & la).sum())
                res[pol]["fdp"].append(int((dl & ~la).sum()) / max(int(dl.sum()), 1))
            v, r = int((d & ~a).sum()), int(d.sum())
            res[pol]["fdp"].append(v / max(r, 1)) if pol != "OWN" else None
            res[pol]["tp"] += int((d & a).sum())
            res[pol]["late_v"] += int((d & ~a & is_l).sum()) if pol != "OWN" else 0
            res[pol]["late_r"] += int((d & is_l).sum()) if pol != "OWN" else 0
            if pol == "REFUSE":
                res[pol]["uncounted"] += len(la)
        first_dec.append(_bhy(p0) & (p0 <= DOOR))
    # REOPEN: at the end, every week re-controlled with the late rows dated
    # into it; a promotion made at its first close and lost now is a RETRACTION.
    for w in range(WEEKS):
        a0, p0 = weeks[w]
        ex_a = [late[u][0][late[u][2] == w] for u in range(WEEKS)]
        ex_p = [late[u][1][late[u][2] == w] for u in range(WEEKS)]
        a = np.concatenate([a0] + ex_a)
        p = np.concatenate([p0] + ex_p)
        d = _bhy(p) & (p <= DOOR)
        res["REOPEN"]["retract"] += int((first_dec[w] & ~d[:len(p0)]).sum())
        v, r = int((d & ~a).sum()), int(d.sum())
        res["REOPEN"]["fdp"].append(v / max(r, 1))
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
                acc = {}
                for _ in range(reps):
                    r = one_rep(rng, pi, f, world)
                    for k, v in r.items():
                        a = acc.setdefault(k, {"fdp": [], "tp": 0, "alt": 0, "late_v": 0,
                                               "late_r": 0, "retract": 0, "uncounted": 0})
                        a["fdp"].extend(v["fdp"])
                        for x in ("tp", "alt", "late_v", "late_r", "retract", "uncounted"):
                            a[x] += v[x]
                for k, a in acc.items():
                    fd = np.asarray(a["fdp"], float)
                    fdr = float(fd.mean()) if len(fd) else 0.0
                    se = float(fd.std(ddof=1) / np.sqrt(len(fd))) if len(fd) > 1 else 0.0
                    row = {"world": world, "pi": pi, "f": f, "policy": k, "fdr": fdr, "fdr_se": se,
                           "power": a["tp"] / max(a["alt"], 1),
                           "late_fdr": a["late_v"] / max(a["late_r"], 1), "late_r": a["late_r"],
                           "retractions_per_year": a["retract"] / reps * 52 / WEEKS,
                           "late_uncounted_per_year": a["uncounted"] / reps * 52 / WEEKS}
                    rows.append(row)
                    if f not in GATED:
                        continue
                    if k in ("NEXT", "NEXT_AB", "REFUSE") and fdr > Q + 2 * se:
                        red.append(f"{k} {world} pi={pi} f={f}: weekly FDR {fdr:.4f} > {Q} + 2se ({se:.4f})")
                    if plant_own and k == "OWN" and f > 0 and a["late_r"] and \
                            row["late_fdr"] > Q + 2 * max(se, 1e-9):
                        red.append(f"OWN (plant) {world} pi={pi} f={f}: late-family FDR {row['late_fdr']:.3f}")
                    if plant_reopen and k == "REOPEN" and f > 0 and a["retract"] > 0:
                        red.append(f"REOPEN (plant) {world} pi={pi} f={f}: {a['retract']} retraction(s)")
    return rows, red


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261117)
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--plant-own-family", action="store_true")
    ap.add_argument("--plant-reopen", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    rows, red = run(a.seed, a.reps, a.plant_own_family, a.plant_reopen)
    planted = a.plant_own_family or a.plant_reopen
    with open(os.path.abspath(__file__), "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    art = {"script_sha256": sha, "seed": a.seed, "reps": a.reps, "weeks": WEEKS, "m": M,
           "mu": MU, "plants": {"own_family": a.plant_own_family, "reopen": a.plant_reopen},
           "rows": rows, "red": red, "R24": R24}
    if a.artifact or not planted:
        write_record(json.dumps(art, indent=1), a.artifact or OUT)
    print(f"{'world':9s} {'pi':>4s} {'f':>5s} {'policy':7s} {'FDR':>6s} {'se':>6s} {'power':>6s} "
          f"{'lateFDR':>7s} {'lateR':>6s} {'retr/y':>7s} {'uncnt/y':>8s}")
    for r in rows:
        print(f"{r['world']:9s} {r['pi']:4.2f} {r['f']:5.3f} {r['policy']:7s} {r['fdr']:6.4f} "
              f"{r['fdr_se']:6.4f} {r['power']:6.3f} {r['late_fdr']:7.3f} {r['late_r']:6d} "
              f"{r['retractions_per_year']:7.2f} {r['late_uncounted_per_year']:8.1f}")
    if red:
        print(("RED (plant seen): " if planted else "RED: ") + f"{len(red)} breach(es)")
        for x in red[:12]:
            print("  " + x)
        return 1
    print("GREEN" + (" — PLANT NOT SEEN" if planted else ""))
    return 1 if planted else 0


if __name__ == "__main__":
    sys.exit(main())
