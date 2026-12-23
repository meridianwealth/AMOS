"""Step-3 volume of the refined entry rule (R-CL1565-7): statistical doors at a
liberal level alpha1 (KC4 p <= alpha1; MinTRL's threshold scaled from 95% to
1 - alpha1 by (z_{1-alpha1} / z_0.95)^2, eq. 13's dependence on z), every other G1
door unchanged. Read-only. Usage: py -3.14 measure_step3.py <live data dir>"""
import collections, json, sys, pathlib
from statistics import NormalDist
D = pathlib.Path(sys.argv[1])
rows = [json.loads(l) for l in (D / "loop_state" / "bg_failures.jsonl").open(encoding="utf-8") if l.strip()]
judged = [r for r in rows if r.get("kc4_spa_p") is not None]
z95 = NormalDist().inv_cdf(0.95)
out = {}
for a1 in (0.10, 0.20):
    scale = (NormalDist().inv_cdf(1 - a1) / z95) ** 2
    n, by_month, no_values = 0, collections.Counter(), 0
    for r in judged:
        if r["kc4_spa_p"] > a1:
            continue
        d = r.get("g1_doors") or {}
        if not d:
            continue
        others = [k for k, v in d.items() if v == "FAILED" and k != "sample_sufficiency"]
        if others:
            continue
        if d.get("sample_sufficiency") == "FAILED":
            v = (r.get("g1_door_values") or {}).get("sample_sufficiency") or {}
            if not (v.get("value") and v.get("threshold")):
                no_values += 1
                continue
            if v["value"] < v["threshold"] * scale:
                continue
        n += 1
        by_month[r.get("run_on", "")[:7]] += 1
    out[str(a1)] = {"mintrl_scale": round(scale, 4), "admitted": n,
                    "by_month": dict(sorted(by_month.items())),
                    "ss_failed_without_values_skipped": no_values}
print(json.dumps(out, indent=1))
