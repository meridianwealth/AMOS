r"""The gate for R-CL1467-1, trial 2 (F182 / CL-1467): R2 on unseen seeds.

    py -3.14 scripts/mc_cl1467_round2.py            # R2 on both unseen sets, plants P-a..P-d, the measured leg
    py -3.14 scripts/mc_cl1467_round2.py --record   # also write artifacts/mc_cl1467_resource_watch/round2_run<N>.json

Pre-registered in research/R-CL1467-process-commit-watch.md section 7 (commit 92187a89) BEFORE this
script existed. It runs trial 1's gate (`scripts/mc_cl1467_resource_watch.py`, unchanged since
658581a1: worlds, classes, scoring, bars B1-B6) on the SHIPPED `health/resource_watch.assess`, on
the unseen seeds 41..80 and 20261223+0..39 only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl1467_resource_watch as G  # noqa: E402
from adaptive_apex.health import resource_watch as RW  # noqa: E402

UNSEEN = list(range(41, 81))
FRESH2 = [20261223 + i for i in range(40)]
PLANTS = {"P-a": {"parts": 1}, "P-b": {"use_processes": False}, "P-c": {"use_slopes": False},
          "P-d": {"use_concentration": False}}
SAMPLES = REPO / "research" / "data" / "R-CL1467" / "healthy_samples_2026-12-22.jsonl"

R24 = {
    "red": ["P-a persistence off (parts=1)", "P-b commit rules only, the trend paging alone (trial 1's form)",
            "P-c floors only", "P-d concentration off: predicted RED on B1/B2"],
    "green": ["R2 as built: trial 1's bars B1-B6 on seeds 41..80 and 20261223+0..39, 40 worlds per class"],
    "same_path": "the shipped health/resource_watch.assess, through trial 1's gate unchanged; each plant "
                 "passes only assess's own keyword arguments",
    "seeds": {"fixed": "41..80", "fresh": "20261223+0..39"},
}


def with_plant(kw):
    orig = RW.assess

    def planted(rows, *, now, **k):
        return orig(rows, now=now, **{**k, **kw})
    return orig, planted


def measured_leg():
    """R2 hour by hour over the real healthy record, and the concentration of each real rise."""
    if not SAMPLES.exists():
        return {"rows": 0}
    rows = [json.loads(x) for x in SAMPLES.read_text(encoding="utf-8").splitlines() if x.strip()]
    pages, rises = [], []
    t = rows[0]["at"] if rows else 0
    while rows and t <= rows[-1]["at"]:
        seen = [r for r in rows if r["at"] <= t]
        a = RW.assess(seen, now=t)
        if a["tier"]:
            pages.append([t, a["tier"], a["reason"]])
        t += 3600
    for i, r in enumerate(rows):
        for j in range(i + 1, len(rows)):
            if rows[j]["processes"] - r["processes"] >= 50:
                grown = sorted(((n, rows[j]["images"].get(n, 0) - r["images"].get(n, 0))
                                for n in set(r["images"]) | set(rows[j]["images"])), key=lambda x: -x[1])
                pos = sum(g for _, g in grown if g > 0)
                rises.append({"from": r["at"], "to": rows[j]["at"], "rise": rows[j]["processes"] - r["processes"],
                              "top2_share": round(sum(g for _, g in grown[:2] if g > 0) / pos, 3) if pos else None,
                              "top2": grown[:2]})
                break
    return {"rows": len(rows), "span_h": round((rows[-1]["at"] - rows[0]["at"]) / 3600, 2) if rows else 0,
            "pages": pages, "rises_ge_50": rises,
            "max_top2_share": max((x["top2_share"] for x in rises if x["top2_share"] is not None), default=None)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    result = {"prereg": "92187a89", "gate_trial1": "658581a1", "r24": R24, "runs": {}}
    for nm, seeds in (("unseen", UNSEEN), ("fresh2", FRESH2)):
        bb = G.bars(G.score("R", seeds))
        green = all(v[2] for v in bb.values())
        result["runs"][f"R2/{nm}"] = {"bars": {k: [v[0], v[1], v[2]] for k, v in bb.items()}, "green": green}
        print(f"R2   {nm:6} {'GREEN' if green else 'RED  '} " + "  ".join(f"{k}={v[0]}{'' if v[2] else '!'}" for k, v in bb.items()), flush=True)
    for p, kw in PLANTS.items():
        orig, planted = with_plant(kw)
        RW.assess = planted
        try:
            bb = G.bars(G.score("R", UNSEEN))
        finally:
            RW.assess = orig
        green = all(v[2] for v in bb.values())
        result["runs"][f"{p}/unseen"] = {"bars": {k: [v[0], v[1], v[2]] for k, v in bb.items()}, "green": green}
        print(f"{p:4} unseen {'GREEN' if green else 'RED  '} " + "  ".join(f"{k}={v[0]}{'' if v[2] else '!'}" for k, v in bb.items()), flush=True)
    result["measured_leg"] = measured_leg()
    ml = result["measured_leg"]
    print("measured leg:", ml.get("rows"), "rows over", ml.get("span_h"), "h; pages", len(ml.get("pages") or []),
          "; rises >= 50:", len(ml.get("rises_ge_50") or []), "; max top-2 share", ml.get("max_top2_share"))
    r_ok = result["runs"]["R2/unseen"]["green"] and result["runs"]["R2/fresh2"]["green"]
    plants_red = all(not result["runs"][f"{p}/unseen"]["green"] for p in PLANTS)
    verdict = "ADOPT R2" if (r_ok and plants_red) else "NOT ADOPTED (decision rule)"
    result["verdict"] = verdict
    print("VERDICT:", verdict, "| R2 green both sets:", r_ok, "| plants all RED:", plants_red)
    if a.record:
        from adaptive_apex.governance import gate_report
        os.makedirs(G.OUT, exist_ok=True)
        n = 1
        while (G.OUT / f"round2_run{n}.json").exists():
            n += 1
        held = gate_report.write_record(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n",
                                        G.OUT / f"round2_run{n}.json")
        print("recorded", held)
    return 0 if verdict == "ADOPT R2" else 1


if __name__ == "__main__":
    raise SystemExit(main())
