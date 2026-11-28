"""Apply prereg.md's rules: Part 1 (F vs B, D on fresh seeds), Part 2 (R1-R3 per cell), Part 3 (joint).
Writes results.json beside this file."""
import glob, json, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
out = {}

# ---------------- Part 1
rows = []
for p in sorted(glob.glob(os.path.join(HERE, "p1", "runs_seed*.jsonl"))):
    rows += [json.loads(l) for l in open(p, encoding="utf-8")]
p1 = {"runs": len(rows), "cases": {}}
for c in (rows[0]["cases"] if rows else []):
    xs = [r["cases"][c] for r in rows if r["cases"][c]]
    p1["cases"][c] = {"n": len(xs), **{a: {
        "wo": round(st.fmean(x[a]["wrong_open_h"] for x in xs), 1),
        "wo_runs": sum(x[a]["wrong_open_h"] > 0 for x in xs),
        "wc": round(st.fmean(x[a]["wrong_closed_h"] for x in xs), 1),
        "wc_runs": sum(x[a]["wrong_closed_h"] > 0 for x in xs)} for a in "ABCDEF"}}
C = p1["cases"]
if not C:
    p1["F_verdict"] = "NOT RUN YET"
if C:
  f1 = all(C[c]["F"]["wo_runs"] == 0 for c in ("1_deleted_standdown", "2_deleted_ask", "3a_all_deleted_standdown",
                                               "3b_all_deleted_ask", "4a_rung_torn"))
  f2 = C["5b_rewind_rung_deleted"]["F"]["wo"] <= C["5b_rewind_rung_deleted"]["D"]["wo"] and \
       C["5b_rewind_rung_deleted"]["F"]["wo"] <= 0.10 * C["5b_rewind_rung_deleted"]["A"]["wo"]
  f3 = all(C[c]["F"]["wc_runs"] == 0 for c in ("1_deleted_standdown", "2_deleted_ask", "4a_rung_torn"))
  f4 = all(C[c]["F"]["wc"] <= C[c]["B"]["wc"] for c in C)
  p1["rule"] = {"F1": f1, "F2": f2, "F3": f3, "F4": f4}
  p1["F_verdict"] = "HOLDS" if all(p1["rule"].values()) else "REFUTED"
out["part1"] = p1


# ---------------- Part 2
def load(part):
    rs = []
    for p in sorted(glob.glob(os.path.join(HERE, "p23", f"part{part}_seed*.jsonl"))):
        rs += [json.loads(l) for l in open(p, encoding="utf-8")]
    return rs


def cell_stats(rs, key):
    relapse = [v for r in rs for v in r[key]["relapse"]]
    reopen = [v for r in rs for v in r[key]["false_reopen_d"]]
    rec = [v for r in rs for v in r[key]["recovery_d"]]
    downs = sum(r[key]["downs"] for r in rs)
    acts = sum(r[key]["acts"] for r in rs)
    return {"caught_spells": len(relapse), "relapse_mean": round(st.fmean(relapse), 2) if relapse else None,
            "false_standdowns": len(reopen), "reopen_median_d": round(st.median(reopen), 1) if reopen else None,
            "recovery_median_d": round(st.median(rec), 1) if rec else None,
            "acts_per_standdown": round(acts / downs, 2) if downs else None, "downs": downs,
            "open_while_bad_h": round(st.fmean(r[key]["open_while_bad_h"] for r in rs), 1),
            "closed_while_good_d": round(st.fmean(r[key]["closed_while_good_d"] for r in rs), 1)}


PATHS = ("P0", "P1", "P2", "P3", "P1b")
rs2 = load(2)
cells = sorted({(r["g"], r["lam"], r["r"]) for r in rs2})
p2 = {"runs": len(rs2), "cells": {}}
adm = {p: 0 for p in PATHS}
for cell in cells:
    sub = [r for r in rs2 if (r["g"], r["lam"], r["r"]) == cell]
    e = {}
    for p in PATHS:
        s = cell_stats(sub, p)
        is_tap = p == "P3"
        r1 = s["relapse_mean"] is None or s["relapse_mean"] <= 2
        r2 = s["reopen_median_d"] is None or s["reopen_median_d"] <= 35
        r3 = s["acts_per_standdown"] is None or s["acts_per_standdown"] <= (12 if is_tap else 2)
        s["R1"], s["R2"], s["R3"] = r1, r2, r3
        s["admissible"] = r1 and r2 and r3
        adm[p] += s["admissible"]
        e[p] = s
    p2["cells"][f"g={cell[0]} lam={cell[1]} r={cell[2]}"] = e
p2["admissible_cells_of"] = {p: f"{adm[p]} of {len(cells)}" for p in PATHS}
out["part2"] = p2

# ---------------- Part 3
rs3 = load(3)
keys = ("P0_J2", "P1_J2", "P1_J1", "P2_J2", "P3_J2", "P1b_J2", "P1b_J1")
p3 = {"runs": len(rs3), "overall": {}}
for k in keys:
    s = cell_stats(rs3, k)
    s["acts_per_run"] = round(st.fmean(r[k]["acts"] for r in rs3), 2)
    p3["overall"][k] = s
p3["by_rate"] = {}
for r_rate in (0.0, 0.3, 0.8):
    sub = [r for r in rs3 if r["r"] == r_rate]
    p3["by_rate"][str(r_rate)] = {k: {"closed_while_good_d": cell_stats(sub, k)["closed_while_good_d"],
                                      "relapse_mean": cell_stats(sub, k)["relapse_mean"],
                                      "acts_per_run": round(st.fmean(r[k]["acts"] for r in sub), 2)} for k in keys}
out["part3"] = p3
json.dump(out, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), indent=1)
print(json.dumps({"part1": {"rule": p1.get("rule"), "F": p1["F_verdict"]},
                  "part2_admissible": p2["admissible_cells_of"]}, indent=1))
