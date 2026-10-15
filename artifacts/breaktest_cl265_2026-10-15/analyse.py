"""Fold runs_seed*.jsonl into results.json and apply prereg.md's decision rule (arms A-E; F reported
as exploratory, outside the rule)."""
import glob, json, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ("A", "B", "C", "D", "E", "F")
RULE_ARMS = ("A", "B", "C", "D", "E")
rows = []
for p in sorted(glob.glob(os.path.join(HERE, "runs_seed*.jsonl"))):
    seed = os.path.basename(p)[9:-6]
    rows += [dict(json.loads(l), seed=seed) for l in open(p, encoding="utf-8")]

cases = list(rows[0]["cases"])
res = {"runs": len(rows), "seeds": sorted({r["seed"] for r in rows}), "cases": {}}
for c in cases:
    xs = [r["cases"][c] for r in rows if r["cases"][c]]
    entry = {"n": len(xs), "skipped": len(rows) - len(xs), "arms": {}}
    for a in ARMS:
        wo = [x[a]["wrong_open_h"] for x in xs]
        wc = [x[a]["wrong_closed_h"] for x in xs]
        closed = [x[a]["reach"] for x in xs if x[a]["reach"] is not None]
        entry["arms"][a] = {
            "wrong_open_h_mean": round(statistics.fmean(wo), 1) if wo else None,
            "wrong_open_runs": sum(v > 0 for v in wo),
            "wrong_closed_h_mean": round(statistics.fmean(wc), 1) if wc else None,
            "wrong_closed_runs": sum(v > 0 for v in wc),
            "reopened_after_closing": f"{sum(closed)} of {len(closed)}",
        }
    oc = [x["O_reach"] for x in xs if x["O_reach"] is not None]
    entry["oracle_reopened_after_closing"] = f"{sum(oc)} of {len(oc)}"
    res["cases"][c] = entry


def dominated(c, a):
    e = res["cases"][c]["arms"]
    for b in RULE_ARMS:
        if b == a:
            continue
        ba, bb = e[a], e[b]
        if (bb["wrong_open_h_mean"] <= ba["wrong_open_h_mean"] and bb["wrong_closed_h_mean"] <= ba["wrong_closed_h_mean"]
                and (bb["wrong_open_h_mean"] < ba["wrong_open_h_mean"] or bb["wrong_closed_h_mean"] < ba["wrong_closed_h_mean"])):
            return b
    return None


verdict = {}
for a in RULE_ARMS:
    dom = {c: dominated(c, a) for c in cases if res["cases"][c]["n"]}
    must_zero = [c for c in ("1_deleted_standdown", "3a_all_deleted_standdown", "3b_all_deleted_ask",
                             "5b_rewind_rung_deleted")
                 if res["cases"][c]["n"] and res["cases"][c]["arms"][a]["wrong_open_runs"]]
    verdict[a] = {"dominated_in": {c: b for c, b in dom.items() if b}, "wrongly_open_where_rule_needs_zero": must_zero}
res["rule"] = verdict
res["C_verdict"] = ("HOLDS" if not verdict["C"]["dominated_in"] and not verdict["C"]["wrongly_open_where_rule_needs_zero"]
                    else "REFUTED")
json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), indent=1)
print(json.dumps(res, indent=1))
