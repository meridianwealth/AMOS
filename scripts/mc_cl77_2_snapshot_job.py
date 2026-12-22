"""MC gate — F08 / CL-77, R-CL77-2: W1b, the sweep snapshots and a nightly job continues (the hunt's wiring act).
Session A9, 2026-12-22. Pre-registration: research/R-CL77-2-hunt-wiring-four-steps.md section 4 (commit a9c5ab1a),
committed before this file.

    py -3.14 scripts/mc_cl77_2_snapshot_job.py                         # fixed seed 20261222 (the record)
    py -3.14 scripts/mc_cl77_2_snapshot_job.py --seed 20261223         # fresh seed
    py -3.14 scripts/mc_cl77_2_snapshot_job.py --plant-no-job          # must go RED (C3), exit 1
    py -3.14 scripts/mc_cl77_2_snapshot_job.py --plant-late-snapshot   # must go RED (C2), exit 1
    py -3.14 scripts/mc_cl77_2_snapshot_job.py --plant-data-date       # must go RED (C2), exit 1
    py -3.14 scripts/mc_cl77_2_snapshot_job.py --quick                 # smoke, never a verdict of record

W1b (what the build will run): the sweep's look is `screen_core.calibrated_p` at 999 draws, unchanged; a look with
g999 < h = 10 (p <= 0.010) SNAPSHOTS its generator state after draw 999 and its frame; the nightly job continues
the snapshot to an under-forecast cap (`draws_needed(33)`), stopping at the h-th exceedance; the phase end tops
every still-capped look up to `draws_needed(m)`. W0 is the 999-draw p alone. The worlds, the estimators and O2c's
reference are R-CL77-1's gate's, imported, so the two gates test one model.
CRITERIA: C1 the sweep untouched (first-999 p identical to calibrated_p; snapshot iff g999 < 10); C2 W1b identical
to straight O2c (every p, every world's BHY set); C3 W1b's planted-edge discoveries exceed W0's at exact McNemar
p <= 0.01, FDR <= q + 99% half-width; C4 with 10% and 50% of snapshots lost (entering at the 999-draw p), FDR <= q +
99% half-width. GREEN = all four (exit 0); any failing -> RED (exit 1).
Deterministic: one SeedSequence child per world; no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from scipy.stats import binomtest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.research import look_ledger as LL  # noqa: E402
from adaptive_apex.research import screen_core as SC  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
import mc_cl77_bhy_reach as G1  # noqa: E402  (R-CL77-1's gate: worlds, estimators, O2c)

R24 = {
    "red": ["--plant-no-job: the nightly job never runs; every look enters BHY at its 999-draw p, so W1b = W0 and C3's reach fails -> RED (exit 1)",
            "--plant-late-snapshot: the snapshot is saved after draw 1,000 and resumed as if after 999; C2's identity fails -> RED (exit 1)",
            "--plant-data-date: the phase vector also takes the previous world's looks (a DATA-date key mixing two phases); C2's discovery sets differ -> RED (exit 1)"],
    "green": ["unplanted: sweep p identical and snapshot iff g999 < 10 (C1), W1b identical to O2c (C2), reach over W0 at McNemar p <= 0.01 with FDR in band (C3), lost snapshots in band (C4); exit 0"],
    "same_path": "screen_core.calibrated_p, screen_core.resample_indices, screen_core.direction_statistic, screen_core.on_off, look_ledger.phase_end_control, look_ledger.draws_needed",
    "seeds": {"fixed": [20261222], "fresh": [20261223]},
}
OUT = os.path.join("artifacts", "mc_cl77_2_snapshot_job.json")
H, FIRST, M = G1.H, G1.FIRST, G1.M
Q = LL.PHASE_FDR_LEVEL
LOSS_RATES = (0.10, 0.50)


def cont(f, saved, frame, g, from_n, to_n):
    """Continue a saved stream from draw `from_n` to `to_n`: (p, capped, state, g)."""
    r, obs = frame
    rng = np.random.default_rng()
    rng.bit_generator.state = saved
    for i in range(from_n + 1, to_n + 1):
        g += G1.draw(rng, f, r, obs)
        if g >= H:
            return H / i, False, None, g
    return (g + 1) / (to_n + 1), True, json.loads(json.dumps(rng.bit_generator.state)), g


def w1b_look(f, r, cs, n_under, n_full, *, late=False, job=True):
    """One look under W1b: (sweep p, snapshotted, phase p)."""
    snap_at = FIRST + 1 if late else FIRST
    p_sweep, capped, saved, frame, g = G1.o2c_live(f, r, cs, snap_at)
    if late and not capped:
        # the late plant's own path: an uncapped 1,000-draw stream still reports its 999-draw p
        p_sweep = G1.o2c_live(f, r, cs, FIRST)[0]
    if not capped:
        return p_sweep, False, p_sweep
    if late:
        p_sweep = G1.o2c_live(f, r, cs, FIRST)[0]
    if not job:
        return p_sweep, True, p_sweep
    p, still, st, g = cont(f, saved, frame, g, FIRST, n_under)          # the nightly job
    if still:
        p, _, _, _ = cont(f, st, frame, g, n_under, n_full)               # the phase-end top-up
    return p_sweep, True, p


def fdr_of(ids, truth):
    d = set(ids)
    return sum(1 for x in d if not truth[x]) / max(len(d), 1)


def half99(xs):
    a = np.array(xs, dtype=float)
    return float(2.576 * a.std(ddof=1) / math.sqrt(len(a))) if len(a) > 1 else float("inf")


def run(seed, worlds, plants):
    root = np.random.SeedSequence(seed)
    w_seqs = root.spawn(worlds)
    n_full, n_under = LL.draws_needed(M), LL.draws_needed(33)
    plan = [("on_off_calibrated", k < G1.EDGES_PER_STAT) for k in range(M // 2)] + \
           [("direction", k < G1.EDGES_PER_STAT) for k in range(M // 2)]
    feas = pf.require_inputs({"edge_looks": pf.times_entry(worlds * 2 * G1.EDGES_PER_STAT),
                              "worlds": pf.times_entry(worlds)})
    feas["read_before_scoring"] = True
    res = {"feasibility": feas, "draws_full": n_full, "draws_under": n_under, "m": M}
    c1_mis, c2_mis_p, c2_mis_set = 0, 0, 0
    fd_w1b, fd_w0, fd_lost = [], [], {lr: [] for lr in LOSS_RATES}
    found = {"w1b": 0, "w0": 0}
    only = {"w1b": 0, "w0": 0}
    snaps = 0
    prev_w1b = None
    for w, ss in enumerate(w_seqs):
        rng = np.random.default_rng(ss)
        loss_rng = np.random.default_rng(np.random.SeedSequence([seed, w, 7]))
        lw1b, lw0, lo2c, truth = [], [], [], {}
        lost = {lr: [] for lr in LOSS_RATES}
        for k, (stat, edge) in enumerate(plan):
            r, pos = G1.world_look(rng, stat, edge)
            f = G1.stat_of(stat, pos)
            cs = int(rng.integers(0, 2 ** 62))
            tid = f"W{w}-L{k}"
            truth[tid] = edge
            shipped = SC.calibrated_p(f, r, seed=cs, draws=FIRST).p_value
            p_sweep, snap, p_phase = w1b_look(f, r, cs, n_under, n_full,
                                              late=plants["late_snapshot"], job=not plants["no_job"])
            g999 = int(round(shipped * (FIRST + 1))) - 1
            c1_mis += (p_sweep != shipped) + (snap != (g999 < H))
            snaps += snap
            p_o2c = G1.o2c_live(f, r, cs, n_full)[0]
            c2_mis_p += p_phase != p_o2c
            lw1b.append(LL.Look(tid, p_phase, shape=stat))
            lw0.append(LL.Look(tid, p_sweep, shape=stat))
            lo2c.append(LL.Look(tid, p_o2c, shape=stat))
            u = loss_rng.random()
            for lr in LOSS_RATES:
                lost[lr].append(LL.Look(tid, p_sweep if (snap and u < lr) else p_phase, shape=stat))
        vec = lw1b + (prev_w1b or []) if plants["data_date"] else lw1b
        d_w1b = {x for x in LL.phase_end_control(vec, phase=f"W{w}").discoveries if x in truth}
        d_o2c = set(LL.phase_end_control(lo2c, phase=f"W{w}").discoveries)
        d_w0 = set(LL.phase_end_control(lw0, phase=f"W{w}").discoveries)
        c2_mis_set += len(d_w1b ^ d_o2c)
        fd_w1b.append(fdr_of(d_w1b, truth))
        fd_w0.append(fdr_of(d_w0, truth))
        for lr in LOSS_RATES:
            fd_lost[lr].append(fdr_of(LL.phase_end_control(lost[lr], phase=f"W{w}").discoveries, truth))
        found["w1b"] += sum(1 for x in d_w1b if truth[x])
        found["w0"] += sum(1 for x in d_w0 if truth[x])
        only["w1b"] += sum(1 for x in d_w1b - d_w0 if truth[x])
        only["w0"] += sum(1 for x in d_w0 - d_w1b if truth[x])
        prev_w1b = [LL.Look(f"P{lk.trial_id}", lk.p_value, shape=lk.shape) for lk in lw1b]
    edges = worlds * 2 * G1.EDGES_PER_STAT
    res["C1"] = {"looks": worlds * M, "snapshots": snaps, "mismatches": c1_mis, "holds": c1_mis == 0}
    res["C2"] = {"p_mismatches": c2_mis_p, "set_mismatches": c2_mis_set,
                 "holds": c2_mis_p == 0 and c2_mis_set == 0}
    b, c = only["w1b"], only["w0"]
    mp = float(binomtest(b, b + c, 0.5, alternative="greater").pvalue) if b + c else 1.0
    fdm, hw = float(np.mean(fd_w1b)), half99(fd_w1b)
    res["C3"] = {"power_w1b": found["w1b"] / edges, "power_w0": found["w0"] / edges,
                 "discordant_w1b_only": b, "discordant_w0_only": c, "mcnemar_exact_p": mp,
                 "fdr_w1b": fdm, "half_width99": hw, "fdr_w0": float(np.mean(fd_w0)),
                 "holds": bool(found["w1b"] > found["w0"] and mp <= 0.01 and fdm <= Q + hw)}
    c4 = {}
    for lr in LOSS_RATES:
        m_, h_ = float(np.mean(fd_lost[lr])), half99(fd_lost[lr])
        c4[str(lr)] = {"fdr": m_, "half_width99": h_, "holds": bool(m_ <= Q + h_)}
    res["C4"] = {"by_loss_rate": c4, "holds": all(v["holds"] for v in c4.values())}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261222)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-no-job", action="store_true")
    ap.add_argument("--plant-late-snapshot", action="store_true")
    ap.add_argument("--plant-data-date", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    plants = {"no_job": a.plant_no_job, "late_snapshot": a.plant_late_snapshot, "data_date": a.plant_data_date}
    worlds = 4 if a.quick else 60
    try:
        res = run(a.seed, worlds, plants)
    except pf.Infeasible as exc:
        print(json.dumps({"verdict": "INFEASIBLE", "feasibility": exc.args[0] if exc.args else None},
                         indent=2, default=str))
        return 3
    res.update({"seed": a.seed, "plants": plants, "quick": a.quick, "R24": R24, "worlds": worlds,
                "prereg": "research/R-CL77-2-hunt-wiring-four-steps.md section 4, a9c5ab1a"})
    ok = all(res[c]["holds"] for c in ("C1", "C2", "C3", "C4"))
    res["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    out = a.out
    if out is None and not a.quick:
        if not any(plants.values()):
            out = OUT if a.seed == 20261222 else OUT.replace(".json", f"_seed{a.seed}.json")
        else:
            out = OUT.replace(".json", "_plant_" + "_".join(k for k, v in plants.items() if v) + ".json")
    if out:
        write_record(text + "\n", os.path.join(REPO, out) if not os.path.isabs(out) else out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
