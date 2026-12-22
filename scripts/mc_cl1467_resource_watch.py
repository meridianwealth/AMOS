r"""The gate for R-CL1467-1 (F182 / CL-1467): the machine's process count and commit charge, watched.

    py -3.14 scripts/mc_cl1467_resource_watch.py             # R, the plants and the options, both seed sets
    py -3.14 scripts/mc_cl1467_resource_watch.py --record    # also write artifacts/mc_cl1467_resource_watch/run<N>.json

Pre-registered in research/R-CL1467-process-commit-watch.md section 4 (commit 24950789) BEFORE this
script existed. Draws 7-day worlds sampled every 15 min in the row shape `resource_watch.observe`
writes and runs the SHIPPED `health/resource_watch.assess` every hour (the path `alerts/rules.py`
`machine_resources` reads). A world pages at the first hour `assess` gives P1 or P0.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import resource_watch as RW  # noqa: E402
from adaptive_apex.health import disk_watch as DW  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl1467_resource_watch"
DAYS = 7
STEP = 900
H = 3600.0
GB = 1e9
N = 40
FIXED = list(range(1, N + 1))
FRESH = [20261222 + i for i in range(N)]
CLASSES = ("H", "HR", "L", "LL", "LF")

R24 = {
    "red": ["P-a persistence off (parts=1): predicted RED on B1/B2",
            "P-b commit rules only (use_processes=False): predicted RED on B4",
            "P-c floors only (use_slopes=False): predicted RED on B3"],
    "green": ["R as built: B1-B6 on seeds 1..40 and 20261222+0..39, 40 worlds per class"],
    "same_path": "the shipped health/resource_watch.assess on rows shaped as observe writes them; "
                 "each plant passes only assess's own parts/use_* arguments",
    "seeds": {"fixed": "1..40", "fresh": "20261222+0..39"},
}

HEALTHY_IMAGES = {"python.exe": 100, "svchost.exe": 96, "conhost.exe": 50, "bash.exe": 30,
                  "py.exe": 25, "claude.exe": 20, "powershell.exe": 15, "openconsole.exe": 15,
                  "node.exe": 12, "git.exe": 4, "misc.exe": 0}
WAVE_IMAGES = (("claude.exe", 0.15), ("bash.exe", 0.25), ("conhost.exe", 0.25), ("python.exe", 0.15),
               ("py.exe", 0.1), ("node.exe", 0.1))
LEAK_IMAGES = ("python.exe", "conhost.exe", "bash.exe", "leaker.exe")


def _wave_level(t, start, ramp, hold, size):
    if t < start:
        return 0.0
    if t < start + ramp:
        return size * (t - start) / ramp
    if t < start + ramp + hold:
        return size
    if t < start + ramp + hold + H:
        return size * (1 - (t - start - ramp - hold) / H)
    return 0.0


def world(cls, seed):
    """[(rows), truth] for one world."""
    rng = random.Random(f"{cls}:{seed}")
    T = DAYS * 86400
    base = rng.uniform(450, 650)
    scale = base / sum(HEALTHY_IMAGES.values())
    imgs0 = {k: v * scale for k, v in HEALTHY_IMAGES.items()}
    waves = []
    t = 0.0
    while True:
        t += rng.expovariate(2 / 86400)
        if t >= T:
            break
        waves.append((t, rng.uniform(0.5, 3) * H, rng.uniform(2, 10) * H, rng.uniform(100, 400)))
    if cls == "HR":
        waves.append((rng.uniform(0.5, 6) * 86400, 8 * H, 10 * 86400, rng.uniform(150, 300)))
    jobs = []
    t = 0.0
    while True:
        t += rng.expovariate(1 / 86400)
        if t >= T:
            break
        jobs.append((t, rng.uniform(0.5, 6) * H, rng.uniform(1, 24) * H, rng.uniform(20, 60) * GB))
    commit0 = rng.uniform(80, 140) * GB
    step = rng.random() < 0.5
    leak = None
    if cls in ("L", "LL", "LF"):
        rate = {"L": (35, 55), "LL": (10, 50), "LF": (100, 300)}[cls]
        leak = {"start": rng.uniform(1, 3) * 86400, "rate": rng.uniform(*rate),
                "shape": rng.choice(("steady", "accelerating", "bursty")),
                "mb": 2e6 if cls == "LL" else 89e6, "image": rng.choice(LEAK_IMAGES)}
    leaked = 0.0
    rows = []
    exhausted = None
    t = 0.0
    while t <= T + 4 * 86400:            # runs past day 7 only to find exhaustion; rows stop at day 7
        lim = 511e9 if (step and t >= 4 * 86400) else 549.09e9
        if leak and t >= leak["start"]:
            age = t - leak["start"]
            r = leak["rate"]
            if leak["shape"] == "accelerating":
                r *= 0.5 + min(1.0, age / (96 * H))
            elif leak["shape"] == "bursty":
                r *= 3.0 if int(age // (4 * H)) % 2 == 0 else 0.2
            leaked += r * STEP / H
        imgs = dict(imgs0)
        wv = 0.0
        for (s, ra, ho, sz) in waves:
            lv = _wave_level(t, s, ra, ho, sz)
            wv += lv
            for nm, w in WAVE_IMAGES:
                imgs[nm] += lv * w
        imgs["misc.exe"] += base * rng.uniform(-0.03, 0.03) + base * 0.03
        if leak:
            imgs[leak["image"]] = imgs.get(leak["image"], 0) + leaked
        ic = {k: max(0, int(round(v))) for k, v in imgs.items()}
        procs = sum(ic.values())
        jb = sum(_wave_level(t, s, ra, ho, sz) for (s, ra, ho, sz) in jobs)
        commit = commit0 + jb + wv * 30e6 + (leaked * leak["mb"] if leak else 0.0)
        if leak and exhausted is None and (commit >= lim or (cls == "LL" and procs >= 9000)):
            exhausted = t
        if t <= T:
            row = {"at": t, "processes": procs, "commit": int(min(commit, lim)), "commit_limit": int(lim),
                   "threads": procs * 20, "handles": procs * 300,
                   "images": dict(sorted(ic.items(), key=lambda kv: (-kv[1], kv[0]))[:RW.TOP_IMAGES])}
            if rng.random() < 0.002:
                row["processes"] = 1
            rows.append(row)
        if exhausted is not None and t > T:
            break
        if not leak and t >= T:
            break
        t += STEP
    if exhausted is not None:
        rows = [r for r in rows if r["at"] <= exhausted]
    return rows, {"leak": leak, "exhausted": exhausted}


def run_world(rows, *, kind="R"):
    """First page (t, tier, grown) and first P0 time, at hourly assessments."""
    first = None
    p0 = None
    kw = {"R": {}, "P-a": {"parts": 1}, "P-b": {"use_processes": False},
          "P-c": {"use_slopes": False}, "O3": {"use_commit": False}}.get(kind)
    i = 0
    end = rows[-1]["at"] if rows else 0
    t = 0.0
    while t <= end:
        while i < len(rows) and rows[i]["at"] <= t:
            i += 1
        seen = rows[:i]
        if kind == "O2":
            drows = [{"at": r["at"], "volume": "commit", "roles": ["commit"],
                      "free": int(r["commit_limit"] - r["commit"]), "total": int(r["commit_limit"])} for r in seen]
            tier = DW.assess(drows, now=t).get("commit", {}).get("tier") if drows else None
            grown = []
        else:
            res = RW.assess(seen, now=t, **kw)
            tier, grown = res["tier"], res["grown"]
        if tier and first is None:
            first = (t, tier, [g[0] for g in grown])
        if tier == "P0" and p0 is None:
            p0 = t
            break
        t += H
    return first, p0


def score(kind, seeds):
    out = {}
    for cls in CLASSES:
        rec = []
        for s in seeds:
            rows, tr = world(cls, s)
            first, p0 = run_world(rows, kind=kind)
            lk, ex = tr["leak"], tr["exhausted"]
            rec.append({"seed": s, "paged": first is not None,
                        "first_after_start_h": (first[0] - lk["start"]) / H if (first and lk) else None,
                        "lead_h": ((ex if ex is not None else math.inf) - first[0]) / H if (first and lk) else None,
                        "p0_before_ex": (p0 is not None and (ex is None or p0 < ex)) if lk else None,
                        "named_first": (bool(first[2]) and first[2][0] == lk["image"]) if (first and lk) else None,
                        "page_before_start": bool(first and lk and first[0] < lk["start"]),
                        "exhausted_h": ex / H if ex is not None else None})
        out[cls] = rec
    return out


def bars(sc):
    H_, HR, L, LL, LF = (sc[c] for c in CLASSES)
    def cnt(rs, f):
        return sum(1 for r in rs if f(r))
    b = {}
    b["B1"] = (cnt(H_, lambda r: r["paged"]), "<=2", cnt(H_, lambda r: r["paged"]) <= 2)
    b["B2"] = (cnt(HR, lambda r: r["paged"]), "<=4", cnt(HR, lambda r: r["paged"]) <= 4)
    b3a = cnt(L, lambda r: r["paged"] and not r["page_before_start"] and r["first_after_start_h"] <= 24)
    b3b = cnt(L, lambda r: r["paged"] and not r["page_before_start"] and r["lead_h"] >= 24)
    b["B3"] = ((b3a, b3b), ">=38 and >=38", b3a >= 38 and b3b >= 38)
    b4a = cnt(LL, lambda r: r["paged"] and not r["page_before_start"] and r["lead_h"] > 0)
    b4b = cnt(LL, lambda r: r["paged"] and not r["page_before_start"] and r["first_after_start_h"] <= 24)
    b["B4"] = ((b4a, b4b), ">=38 and >=36", b4a >= 38 and b4b >= 36)
    b5a = cnt(LF, lambda r: r["paged"] and not r["page_before_start"] and r["lead_h"] > 0)
    b5b = cnt(LF, lambda r: r["p0_before_ex"])
    b["B5"] = ((b5a, b5b), "=40 and >=36", b5a == 40 and b5b >= 36)
    paged = [r for c in (L, LL, LF) for r in c if r["paged"] and not r["page_before_start"]]
    nf = sum(1 for r in paged if r["named_first"])
    b["B6"] = ((nf, len(paged)), ">=90%", bool(paged) and nf >= 0.9 * len(paged))
    return b


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    result = {"prereg": "24950789", "r24": R24, "runs": {}}
    for kind, sets in (("R", ("fixed", "fresh")), ("P-a", ("fixed",)), ("P-b", ("fixed",)), ("P-c", ("fixed",)),
                       ("O2", ("fixed",)), ("O3", ("fixed",))):
        for nm in sets:
            sc = score(kind, FIXED if nm == "fixed" else FRESH)
            bb = bars(sc)
            green = all(v[2] for v in bb.values())
            result["runs"][f"{kind}/{nm}"] = {"bars": {k: [v[0], v[1], v[2]] for k, v in bb.items()},
                                              "green": green, "worlds": sc}
            print(f"{kind:4} {nm:5} {'GREEN' if green else 'RED  '} "
                  + "  ".join(f"{k}={v[0]}{'' if v[2] else '!'}" for k, v in bb.items()), flush=True)
    r_ok = result["runs"]["R/fixed"]["green"] and result["runs"]["R/fresh"]["green"]
    plants_red = all(not result["runs"][f"{p}/fixed"]["green"] for p in ("P-a", "P-b", "P-c"))
    verdict = "ADOPT R" if (r_ok and plants_red) else "NOT ADOPTED (decision rule)"
    result["verdict"] = verdict
    print("VERDICT:", verdict, "| R green both sets:", r_ok, "| plants all RED:", plants_red)
    if a.record:
        os.makedirs(OUT, exist_ok=True)
        n = 1
        while (OUT / f"run{n}.json").exists():
            n += 1
        from adaptive_apex.governance import gate_report
        held = gate_report.write_record(json.dumps(result, indent=1, sort_keys=True, default=str) + "\n",
                                        OUT / f"run{n}.json")
        print("recorded", held)
    return 0 if verdict == "ADOPT R" else 1


if __name__ == "__main__":
    raise SystemExit(main())
