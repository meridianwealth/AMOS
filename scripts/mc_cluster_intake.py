r"""Planted-truth Monte Carlo of the fault log's CLUSTER INTAKE rule.

    py -3.14 scripts/mc_cluster_intake.py [--reps 200] [--seed 20261008]
    py -3.14 scripts/mc_cluster_intake.py --plant shuffle   (labels carry no information: P1 must lose its edge)
    py -3.14 scripts/mc_cluster_intake.py --plant hub       (every fault cites the hub file: P0's wrong joins must rise)

WHY (Hussain, 2026-10-08): "can you double check thoroughly fault by fault to understand if the way we
are making clusters is even correct research and confirm", then "can you fix it here", with the
standing method: research, break-test, Monte Carlo, only then implement.

THE QUESTION. A fault arrives with a Where cell (files) and, under the proposed rule, two labels
recorded at intake: the module that OWNS the fix and a MECHANISM CLASS (an ODC-style fix type). Which
intake policy groups faults with the same true mechanism together, keeps different mechanisms apart,
and does not strand a late sibling of a cluster that has already been folded?

THE WORLD (all a priori, stated):
  * 40 true mechanisms; fault counts per mechanism are Pareto-skewed (Andersson & Runeson 2007, grade A:
    "a small number of modules contain a majority of the faults"), so many mechanisms carry one fault.
  * modules are Pareto-skewed too: 25 modules, the hottest owning many mechanisms.
  * a fault's Where cites its owner, a random other file of its mechanism, and the HUB file
    (`loop_background.py`, the estate's measured hub: 19 of 57 clusters) with probability 0.3.
  * the owner label is wrong with probability e/2, the mechanism-class label with probability e
    (ODC: the type "is implied by the eventual correction" — intake labels are hypotheses).
  * clusters are FOLDED over time: after each fault, a random open cluster folds with probability 0.15.

THE POLICIES:
  P0 TODAY    top-1 by raw basename overlap with the cluster's surface; a cluster with any folded row
              is refused (the PARTLY FOLDED check, CL-166) and the fault opens a new cluster.
  P1 RESEARCH join the cluster whose recorded (owner, class) both match; folded clusters accept new
              open rows; otherwise a new cluster.
  P2I / P2D  P2's two halves alone: the IDF fallback only / the diagnosis re-check only.
  P2 IMPROVED P1, plus: (a) when no two-label match exists, an IDF-weighted file overlap (a hub file
              weighs ~0) may join if the OWNER matches and the weighted score clears 1.0; (b) a
              DIAGNOSIS re-check at fold time re-draws each fault's labels with half the intake error
              and merges clusters whose diagnosed (owner, class) agree.

METRICS against the planted truth (pairs of faults):
  recall     share of same-mechanism pairs that share a cluster (missed joins lower it)
  precision  share of same-cluster pairs that share a mechanism (wrong joins lower it)
  stranded   share of faults whose mechanism already had a FOLDED cluster and that landed elsewhere
             (the supplementary-fix shape, Beyer et al. 2021 / Park et al. 2012)
  singleton  share of clusters with one fault (reported, NOT a target)
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter, defaultdict

HUB = "loop_background.py"


def pareto_weights(n, alpha, rng):
    w = [1.0 / (i + 1) ** alpha for i in range(n)]
    rng.shuffle(w)
    return w


def make_world(rng, n_faults=160, n_mech=40, n_mod=25, hub_p=0.3, plant=None):
    mods = [f"mod{i}.py" for i in range(n_mod)]
    mod_w = pareto_weights(n_mod, 1.2, rng)
    mechs = []
    for m in range(n_mech):
        owner = rng.choices(mods, mod_w)[0]
        extra = rng.sample([x for x in mods if x != owner], 2)
        klass = rng.randrange(8)               # ODC-style fix types
        mechs.append({"owner": owner, "files": [owner] + extra, "klass": klass})
    mech_w = pareto_weights(n_mech, 1.1, rng)
    faults = []
    for _ in range(n_faults):
        m = rng.choices(range(n_mech), mech_w)[0]
        spec = mechs[m]
        where = {spec["owner"], rng.choice(spec["files"][1:])}
        if plant == "hub" or rng.random() < hub_p:
            where.add(HUB)
        if rng.random() < 0.3:
            where.add(rng.choice(mods))         # an incidental mention
        faults.append({"m": m, "where": where, "owner": spec["owner"], "klass": spec["klass"]})
    return faults, mods


def label(f, e, rng, mods, plant=None):
    if plant == "shuffle":
        return rng.choice(mods), rng.randrange(8)
    owner = f["owner"] if rng.random() >= e / 2 else rng.choice(mods)
    klass = f["klass"] if rng.random() >= e else rng.randrange(8)
    return owner, klass


def run(policy, faults, mods, e, rng, plant=None):
    clusters = []        # each: {"rows": [fault idx], "folded": set(), "owner", "klass", "files": Counter}
    of = {}              # fault idx -> cluster idx
    stranded = eligible = 0
    folded_mech = set()
    df = Counter()
    for f in faults:
        df.update(f["where"])
    n = len(faults)

    def idf(name):
        return math.log((n + 1) / (df[name] + 1))

    for i, f in enumerate(faults):
        o, k = label(f, e, rng, mods, plant)
        target = None
        if policy == "P0":
            best = (0, None)
            for ci, c in enumerate(clusters):
                s = len(f["where"] & set(c["files"]))
                if s > best[0]:
                    best = (s, ci)
            if best[1] is not None and not clusters[best[1]]["folded"]:
                target = best[1]
        else:
            for ci, c in enumerate(clusters):
                if c["owner"] == o and c["klass"] == k:
                    target = ci
                    break
            if target is None and policy in ("P2", "P2I"):
                best = (0.0, None)
                for ci, c in enumerate(clusters):
                    if c["owner"] != o:
                        continue
                    s = sum(idf(x) for x in f["where"] & set(c["files"]))
                    if s > best[0]:
                        best = (s, ci)
                if best[0] >= 1.0:
                    target = best[1]
        if f["m"] in folded_mech:
            eligible += 1
        if target is None:
            clusters.append({"rows": [i], "folded": set(), "owner": o, "klass": k,
                             "files": Counter(f["where"])})
            target = len(clusters) - 1
        else:
            clusters[target]["rows"].append(i)
            clusters[target]["files"].update(f["where"])
        of[i] = target
        if f["m"] in folded_mech:
            prior = {of[j] for j in range(i) if faults[j]["m"] == f["m"]
                     and j in clusters[of[j]]["folded"]}
            if target not in prior:
                stranded += 1
        # folding
        open_c = [ci for ci, c in enumerate(clusters) if set(c["rows"]) - c["folded"]]
        if open_c and rng.random() < 0.15:
            ci = rng.choice(open_c)
            c = clusters[ci]
            if policy in ("P2", "P2D"):      # diagnosis re-check: merge clusters whose diagnosed labels agree
                diag = Counter(label(faults[r], e / 2, rng, mods, plant) for r in c["rows"])
                (do, dk), _ = diag.most_common(1)[0]
                for cj, d in enumerate(clusters):
                    if cj != ci and d["rows"] and d["owner"] == do and d["klass"] == dk \
                            and not d["folded"]:
                        for r in d["rows"]:
                            of[r] = ci
                        c["rows"] += d["rows"]
                        c["files"].update(d["files"])
                        d["rows"] = []
            c["folded"] |= set(c["rows"])
            for r in c["rows"]:
                folded_mech.add(faults[r]["m"])
    # metrics
    same_m = same_c = both = 0
    for a in range(n):
        for b in range(a + 1, n):
            sm = faults[a]["m"] == faults[b]["m"]
            sc = of[a] == of[b]
            same_m += sm
            same_c += sc
            both += sm and sc
    sizes = Counter(of.values())
    return {"recall": both / max(same_m, 1), "precision": both / max(same_c, 1),
            "stranded": stranded / max(eligible, 1),
            "singleton": sum(1 for v in sizes.values() if v == 1) / max(len(sizes), 1),
            "clusters": len(sizes)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261008)
    ap.add_argument("--plant", choices=("shuffle", "hub"))
    ap.add_argument("--artifact")
    a = ap.parse_args(argv)
    out = {}
    print(f"seed {a.seed}; {a.reps} worlds per cell; plant={a.plant}")
    print(f"{'e':>4} {'policy':6} {'recall':>7} {'precision':>9} {'stranded':>9} {'singleton':>9} {'clusters':>8}")
    for e in (0.0, 0.2, 0.4):
        for p in ("P0", "P1", "P2I", "P2D", "P2"):
            acc = defaultdict(float)
            for r in range(a.reps):
                rng = random.Random(a.seed * 1000 + r)
                faults, mods = make_world(rng, plant=a.plant)
                res = run(p, faults, mods, e, random.Random(a.seed + r), a.plant)
                for k, v in res.items():
                    acc[k] += v / a.reps
            out[f"{e}:{p}"] = dict(acc)
            print(f"{e:>4} {p:6} {acc['recall']:7.3f} {acc['precision']:9.3f} {acc['stranded']:9.3f} "
                  f"{acc['singleton']:9.3f} {acc['clusters']:8.1f}")
    if a.artifact:
        with open(a.artifact, "w", encoding="utf-8") as fh:
            json.dump({"seed": a.seed, "reps": a.reps, "plant": a.plant, "cells": out}, fh, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
