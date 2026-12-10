"""R-CL1083-1 gate (F272 / CL-1083, session A15, 2026-12-10): does O8 (wide words, widened structure that
cannot be cleared, a word-only keep cleared only by another session's reading bound to the row's hash) free
the clusters today's reading keeps falsely, without missing a cluster structure keeps?

Pre-registered in research/R-CL1083-1-kept-kind-reading.md section 9 (commit 2bb78bf6), before this gate.

    py -3.14 scripts/mc_r_cl1083_1_kept_kind_clear.py [--out FILE] [--fresh N]

Reads only research/data/R-CL1083-1/row_flags.json (frozen at 08590809). Imports no estate module except the
record writer. Exit 0 only when K1-K4 hold.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

R24 = {
    "gate": "R-CL1083-1",
    "prereg": "2bb78bf6",
    "data": "research/data/R-CL1083-1/row_flags.json",
    "seeds": {"fixed": [1083, 20261210]},
    "worlds": 400,
    "errors": [0.0, 0.05, 0.10, 0.20],
    "plant_error": 0.10,
    "edit_share": 0.10,
    "freed_cluster": "F35-SITTING-RULING-ROUTE",
    "plants": {"P-STRUCT": "RED", "P-SELF": "RED", "P-EDIT": "RED"},
    "twin": {"O8 at e=0": "GREEN"},
}

MUST = ("KEPT", "UNCLEAR")


def load():
    d = json.loads((REPO / R24["data"]).read_text(encoding="utf-8"))
    return d["clusters"], d["rows"]


def must_keep(key, ids, rows):
    return key.startswith("F203-") or any(rows[r] and rows[r]["truth"] in MUST for r in ids)


def today(key, ids, rows):
    return key.startswith("F203-") or any(rows[r] is None or rows[r]["tag_old"] or rows[r]["word"] for r in ids)


def o8(key, ids, rows, clears, *, claimant="builder", struct_clearable=False, hash_bound=True, self_counts=False):
    """clears: {row: (by, sha_at_clear)}."""
    if key.startswith("F203-"):
        return True
    for r in ids:
        v = rows[r]
        if v is None:
            return True
        if v["struct"] and not struct_clearable:
            return True
        if not (v["word"] or v["struct"]):
            continue
        c = clears.get(r)
        ok = (c is not None and (self_counts or c[0] != claimant) and (not hash_bound or c[1] == v["sha"]))
        if not ok:
            return True
    return False


def clear_world(rng, clusters, rows, e, *, by="reader", include_struct=False):
    """A second reader reads each word-only row (and, under P-STRUCT, each structural row) once."""
    clears = {}
    for r, v in rows.items():
        if v is None or not (v["word"] or (include_struct and v["struct"])):
            continue
        if v["struct"] and not include_struct:
            continue
        wrong = v["truth"] in MUST and rng.random() < e
        if v["truth"] == "NOT" or wrong:
            clears[r] = (by, v["sha"])
    return clears


def score(clusters, rows, keep):
    miss, false = [], []
    for k, ids in clusters.items():
        m, kk = must_keep(k, ids, rows), keep(k, ids)
        if m and not kk:
            miss.append(k)
        if kk and not m:
            false.append(k)
    return miss, false


def struct_clusters(clusters, rows):
    return {k for k, ids in clusters.items() if any(rows[r] and rows[r]["struct"] for r in ids)}


def run_seed(seed, clusters, rows):
    out = {"seed": seed, "by_e": {}}
    sc = struct_clusters(clusters, rows)
    k3 = True
    for e in R24["errors"]:
        rng = random.Random(seed * 1000 + int(e * 100))
        misses = []
        for _ in range(R24["worlds"]):
            cl = clear_world(rng, clusters, rows, e)
            miss, _ = score(clusters, rows, lambda k, ids: o8(k, ids, rows, cl))
            misses.append(len(miss))
            if any(m in sc for m in miss):
                k3 = False
        out["by_e"][str(e)] = {"mean_miss": sum(misses) / len(misses), "worst_miss": max(misses)}
    # twin: e = 0
    cl0 = clear_world(random.Random(seed), clusters, rows, 0.0)
    miss0, false0 = score(clusters, rows, lambda k, ids: o8(k, ids, rows, cl0))
    row_miss0 = [r for k, ids in clusters.items() for r in ids
                 if rows[r] and rows[r]["truth"] in MUST and not o8(k, [r], rows, cl0)]
    tmiss, tfalse = score(clusters, rows, lambda k, ids: today(k, ids, rows))
    out.update({"o8_e0_miss": miss0, "o8_e0_row_miss": row_miss0, "o8_e0_false": len(false0),
                "today_miss": tmiss, "today_false": len(tfalse),
                "freed": sorted(set(tfalse) - set(false0)),
                "freed_cluster": R24["freed_cluster"] not in false0 and R24["freed_cluster"] in tfalse})
    # P-STRUCT: structure clearable, e = plant_error
    rng = random.Random(seed + 1)
    p_struct = False
    for _ in range(R24["worlds"]):
        cl = clear_world(rng, clusters, rows, R24["plant_error"], include_struct=True)
        miss, _ = score(clusters, rows, lambda k, ids: o8(k, ids, rows, cl, struct_clearable=True))
        if any(m in sc for m in miss):
            p_struct = True
            break
    # P-SELF: the claimant clears every word-only row of its own cluster
    self_clears = {r: ("builder", v["sha"]) for r, v in rows.items() if v and v["word"] and not v["struct"]}
    pm, _ = score(clusters, rows, lambda k, ids: o8(k, ids, rows, self_clears, self_counts=True))
    gm, _ = score(clusters, rows, lambda k, ids: o8(k, ids, rows, self_clears))
    # P-EDIT: cleared truth-NOT rows, 10% edited to a kept subject after the clear
    rng = random.Random(seed + 2)
    cl = clear_world(random.Random(seed), clusters, rows, 0.0)
    edited = {r: dict(v) for r, v in rows.items()}
    for r in sorted(cl):
        if rng.random() < R24["edit_share"]:
            edited[r] = dict(rows[r], truth="KEPT", sha="edited-" + rows[r]["sha"][:8])
    em, _ = score(clusters, edited, lambda k, ids: o8(k, ids, edited, cl, hash_bound=False))
    eg, _ = score(clusters, edited, lambda k, ids: o8(k, ids, edited, cl))
    out["plants"] = {"P-STRUCT": "RED" if p_struct else "GREEN",
                     "P-SELF": "RED" if pm else "GREEN", "P-SELF guarded misses": len(gm),
                     "P-EDIT": "RED" if em else "GREEN", "P-EDIT guarded misses": len(eg),
                     "P-EDIT edited rows": sum(1 for r in cl if edited[r]["sha"] != rows[r]["sha"])}
    out["K"] = {
        "K1": not miss0 and not row_miss0,
        "K2": len(false0) < len(tfalse) and out["freed_cluster"],
        "K3": k3,
        "K4": p_struct and bool(pm) and not gm and bool(em) and not eg and not miss0,
    }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "big")
    clusters, rows = load()
    res = {"R24": R24, "fresh_seed": fresh, "runs": [run_seed(s, clusters, rows)
                                                     for s in R24["seeds"]["fixed"] + [fresh]]}
    ok = all(all(r["K"].values()) for r in res["runs"])
    res["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(res, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
