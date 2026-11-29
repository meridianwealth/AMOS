"""CL-975 (F08, session A12): measure, on the live stores, what an A/B of
stage-head ordering against FIFO could detect — READ ONLY.

Questions (research/R-CL975-stage-head-ab.md, section "Measured on our stores"):
  M1  Does the stage head's registered P(judged) DISCRIMINATE the cells that
      reach the judge, and the cells that pass? (AUC, rates by quintile.)
  M2  Does ordering change WHICH cells run? Only where a pass is capped: the
      deferred share per arm, from bg_hunt_allocation.jsonl sweep_end rows.
  M3  At the observed rates, how many looks per arm would a two-proportion
      test on passes per look need, and on the judged-per-look surrogate?

Stores read (never written): data/loop_state/bg_predictions.jsonl,
bg_passes.jsonl, bg_hunt_allocation.jsonl under --repo (default: the live tree).
No clock, no randomness. Prints one JSON object.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
Z_A, Z_B = 1.959964, 0.841621      # alpha 0.05 two-sided, power 0.80 (a priori, conventional)


def rows(p: Path):
    if not p.exists():
        return
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def auc(scores_pos, scores_neg):
    """Mann-Whitney AUC by rank, ties averaged."""
    allv = [(s, 1) for s in scores_pos] + [(s, 0) for s in scores_neg]
    if not scores_pos or not scores_neg:
        return None
    allv.sort(key=lambda t: t[0])
    ranks, i = [0.0] * len(allv), 0
    while i < len(allv):
        j = i
        while j + 1 < len(allv) and allv[j + 1][0] == allv[i][0]:
            j += 1
        r = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[k] = r
        i = j + 1
    rp = sum(r for r, (_, y) in zip(ranks, allv) if y == 1)
    n1, n0 = len(scores_pos), len(scores_neg)
    return (rp - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def n_per_arm(p1: float, p2: float):
    """Two-proportion normal approximation (Fleiss), looks per arm."""
    if p1 == p2:
        return None
    pb = (p1 + p2) / 2.0
    num = (Z_A * math.sqrt(2 * pb * (1 - pb)) + Z_B * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p1 - p2) ** 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(LIVE))
    ap.add_argument("--since", default="2026-10-30", help="sweep_end rows on/after this run_on (M2)")
    a = ap.parse_args()
    st = Path(a.repo) / "data" / "loop_state"

    # passes, keyed the way a cell can find them: instrument|interval|family|date
    pass_keys = set()
    pass_dates = defaultdict(int)
    for r in rows(st / "bg_passes.jsonl"):
        d = str(r.get("run_on") or "")[:10]
        pass_keys.add((r.get("instrument"), str(r.get("interval") or "1d"), r.get("family"), d))
        pass_dates[d[:7]] += 1

    reg = {}
    out_rows = []
    # M4: within one sweep fit (fit_seq) and one hunt arm, how many distinct
    # P(judged) values do the registered cells carry, by instrument vs by effect?
    by_fit_arm = defaultdict(lambda: {"p": set(), "eff": set(), "sym": set(), "pairs": defaultdict(set)})
    for r in rows(st / "bg_predictions.jsonl"):
        k = r.get("kind")
        if k == "registered":
            pj = (((r.get("prediction") or {}).get("stage") or {}).get("probs") or {}).get("judged")
            if pj is not None and str(r.get("run_on") or "")[:10] >= a.since:
                b = by_fit_arm[(r.get("fit_seq"), r.get("asset_class"), r.get("interval"))]
                b["p"].add(round(float(pj), 6))
                b["eff"].add(r.get("effect"))
                b["sym"].add(r.get("instrument"))
                b["pairs"][r.get("effect")].add(round(float(pj), 6))
            reg[r.get("seq")] = (pj, r.get("instrument"), str(r.get("interval") or "1d"),
                                 r.get("family"), str(r.get("run_on") or "")[:10], r.get("cell"))
        elif k == "resolved":
            g = reg.pop(r.get("ref_seq"), None)
            if g is None or g[0] is None or r.get("stage_actual") is None:
                continue
            pj, sym, iv, fam, d, cell = g
            judged = r.get("stage_actual") == "judged"
            strict = judged and r.get("g1_actual") == "PASSED" and r.get("kc4_actual") == "PASS"
            passed = (sym, iv, fam, d) in pass_keys
            out_rows.append((float(pj), judged, strict, passed, d))

    n = len(out_rows)
    res = {"resolved_scored": n, "first_date": min((x[4] for x in out_rows), default=None),
           "last_date": max((x[4] for x in out_rows), default=None),
           "passes_by_month": dict(sorted(pass_dates.items()))}
    for name, idx in (("judged", 1), ("strict_g1_kc4", 2), ("pass_joined", 3)):
        pos = [x[0] for x in out_rows if x[idx]]
        neg = [x[0] for x in out_rows if not x[idx]]
        res[f"M1_{name}"] = {"n_pos": len(pos), "rate": (len(pos) / n) if n else None,
                             "auc_p_judged": auc(pos, neg) if len(pos) <= 200000 else None}
    # quintiles of p_judged
    srt = sorted(out_rows, key=lambda x: x[0])
    q = []
    for i in range(5):
        part = srt[i * n // 5:(i + 1) * n // 5]
        if not part:
            continue
        q.append({"quintile": i + 1, "n": len(part),
                  "p_judged_range": [round(part[0][0], 6), round(part[-1][0], 6)],
                  "judged_rate": sum(x[1] for x in part) / len(part),
                  "strict_rate": sum(x[2] for x in part) / len(part),
                  "pass_joined": sum(x[3] for x in part)})
    res["M1_quintiles"] = q

    # M2: deferred share per arm (capped passes only matter if cells are deferred)
    run_t, def_t, sweeps, capped = defaultdict(int), defaultdict(int), 0, 0
    for r in rows(st / "bg_hunt_allocation.jsonl"):
        if r.get("kind") != "sweep_end" or str(r.get("run_on") or "")[:10] < a.since:
            continue
        sweeps += 1
        dba = r.get("deferred_by_arm") or {}
        if any(v for v in dba.values()):
            capped += 1
        for arm, v in (r.get("run_by_arm") or {}).items():
            run_t[arm] += int(v or 0)
        for arm, v in dba.items():
            def_t[arm] += int(v or 0)
    res["M2"] = {"since": a.since, "sweeps": sweeps, "sweeps_with_a_deferral": capped,
                 "run": sum(run_t.values()), "deferred": sum(def_t.values()),
                 "deferred_share": (sum(def_t.values()) / (sum(run_t.values()) + sum(def_t.values())))
                 if run_t else None,
                 "by_arm": {k: {"run": run_t[k], "deferred": def_t.get(k, 0)} for k in sorted(run_t)}}

    # M3: looks per arm for a two-proportion test, at observed rates and at the
    # top-quintile-versus-pool lift the stage head shows (the most an ordering
    # could buy if it ran ONLY top-quintile cells)
    def need(rate_key, top_key):
        base = res[rate_key]["rate"] or 0.0
        top = q[-1][top_key] if q else 0.0
        return {"pool_rate": base, "top_quintile_rate": top,
                "looks_per_arm_top_vs_pool": n_per_arm(top, base) if base and top else None,
                "looks_per_arm_doubling": n_per_arm(2 * base, base) if base else None}
    res["M3_judged"] = need("M1_judged", "judged_rate")
    res["M3_strict"] = need("M1_strict_g1_kc4", "strict_rate")
    pj_rate = res["M1_pass_joined"]["rate"] or 0.0
    groups = list(by_fit_arm.values())
    res["M4"] = {"fit_arm_groups": len(groups),
                 "groups_where_one_effect_has_one_p": sum(
                     1 for g in groups if all(len(v) == 1 for v in g["pairs"].values())),
                 "mean_distinct_p_per_group": (sum(len(g["p"]) for g in groups) / len(groups)) if groups else None,
                 "mean_effects_per_group": (sum(len(g["eff"]) for g in groups) / len(groups)) if groups else None,
                 "mean_instruments_per_group": (sum(len(g["sym"]) for g in groups) / len(groups)) if groups else None,
                 "reading": ("P(judged) is keyed (effect, class, interval): if every effect carries one p "
                             "per fit and arm, the head cannot rank instruments, only families")}
    res["M3_pass"] = {"pool_rate": pj_rate,
                      "looks_per_arm_doubling": n_per_arm(2 * pj_rate, pj_rate) if pj_rate else None}
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
