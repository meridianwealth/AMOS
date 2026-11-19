r"""F43 / CL-62 STEP 4 gate: may a venue's daily bar be trusted on its published closing time?

Pre-registered in research/R-F43-trusted-prefix-residue.md Part 6, Step 4, committed BEFORE this
script was first run. Read that section for the world, the arms, the metrics and the decision rule;
this file implements them and changes none of them.

OPEN-TRUSTED: the share of fetches where an option trusts a bar whose TRUE auction end is after
the fetch. REGAINED: the share of closed bars it no longer withholds. An option is ADMISSIBLE only
with OPEN-TRUSTED = 0 on every world except the named CSAT day.

Pure simulation. The one store input is the step-1 artifact's empirical fetch offsets
(artifacts/f43_cl62/step1_run1.json). No clock is read; seeds are parameters.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

R24 = {
    "red": ["O4 (KRX at 15:30, no random-end allowance) on the uniform-fetch world (b): must "
            "alarm OPEN-TRUSTED > 0"],
    "green": ["O1 (KRX at 15:30:30, its published bound) on the same world and the same "
              "draws: OPEN-TRUSTED = 0"],
    "same_path": ("plant and twin score the SAME fetch and auction-end draws through one "
                  "scorer; they differ only in the registered close"),
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}

N = 20_000
TAILS_MIN = (2.0, 10.0, 30.0)          # stress means for the unbounded venues (pre-registered)


def _empirical(suffixes):
    p = os.path.join(REPO, "artifacts", "f43_cl62", "step1_run1.json")
    with open(p, encoding="utf-8") as fh:
        rows = json.load(fh)["rows"]
    return [r["minutes_after_end"] for r in rows if r.get("placed") and r["suffix"] in suffixes]


def _true_end_offset(rng, venue, tail, csat):
    """Minutes after the venue's EARLIEST published end at which the closing price is set."""
    if venue == "KRX":
        return rng.uniform(0, 0.5) + (60.0 if csat else 0.0)
    return rng.uniform(0, 2.0) + rng.expovariate(1.0 / tail)


def score(rng, venue, registered_at, fetch_world, tail=2.0, csat=False, emp=None):
    """(OPEN-TRUSTED, REGAINED) for a calendar that calls the bar closed `registered_at` minutes
    after the earliest end (None = the withhold, O3)."""
    open_trusted = regained = closed = 0
    for _ in range(N):
        end = _true_end_offset(rng, venue, tail, csat)
        fetch = (rng.choice(emp) if fetch_world == "a" else rng.uniform(0, 60.0))
        trusted = registered_at is not None and fetch >= registered_at
        if fetch < end:
            open_trusted += trusted
        else:
            closed += 1
            regained += trusted
    return open_trusted / N, (regained / closed if closed else 0.0)


def run(seed):
    out = []
    emp_ko = _empirical({".KO"})
    emp_eu = _empirical({".SW", ".PA", ".AS", ".CO", ".XETRA"})
    arms_krx = {"O1": 0.5, "O3": None, "O4": 0.0}
    for world in ("a", "b"):
        for csat in (False, True):
            for arm, reg in arms_krx.items():
                rng = random.Random(f"{seed}:{world}:{csat}:KRX:{arm}")
                ot, rg = score(rng, "KRX", reg, world, csat=csat, emp=emp_ko)
                out.append({"venue": "KRX", "world": world, "csat": csat, "arm": arm,
                            "open_trusted": ot, "regained": round(rg, 4)})
        for tail in TAILS_MIN:
            for arm, reg in {"O2_M15": 15.0, "O2_M60": 60.0, "O3": None}.items():
                rng = random.Random(f"{seed}:{world}:{tail}:EU:{arm}")
                ot, rg = score(rng, "EU", reg, world, tail=tail, emp=emp_eu)
                out.append({"venue": "EU", "world": world, "tail_min": tail, "arm": arm,
                            "open_trusted": ot, "regained": round(rg, 4)})
    return out


def verdict(rows):
    def get(**k):
        return [r for r in rows if all(r.get(a) == b for a, b in k.items())]
    o1 = [r for r in get(venue="KRX", arm="O1") if not r["csat"]]
    checks = {
        "O1 admissible (OPEN-TRUSTED 0 on every non-CSAT world)": all(r["open_trusted"] == 0 for r in o1),
        "O1 regains on (a)": all(r["regained"] > 0.99 for r in o1 if r["world"] == "a"),
        "O3 trusts and regains nothing": all(r["open_trusted"] == 0 and r["regained"] == 0
                                             for r in get(arm="O3")),
        "PLANT O4 alarms on (b)": any(r["open_trusted"] > 0
                                      for r in get(venue="KRX", arm="O4", world="b", csat=False)),
        "TWIN O1 quiet on (b)": all(r["open_trusted"] == 0
                                    for r in get(venue="KRX", arm="O1", world="b", csat=False)),
        "O2 M15 trusts open bars on (b) at tails 10 and 30": all(
            r["open_trusted"] > 0 for r in get(venue="EU", arm="O2_M15", world="b")
            if r["tail_min"] in (10.0, 30.0)),
    }
    return checks


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"]) + [int(a.run_on.replace("-", ""))]
    report = {"run_on": a.run_on, "seeds": seeds, "per_seed": {}}
    ok = True
    for s in seeds:
        rows = run(s)
        checks = verdict(rows)
        ok &= all(checks.values())
        report["per_seed"][str(s)] = {"checks": checks, "rows": rows}
        print(f"seed {s}: " + "; ".join(f"{k}: {'PASS' if v else 'FAIL'}" for k, v in checks.items()))
        for r in rows:
            if r["venue"] == "KRX" and r["arm"] == "O1" and r["csat"]:
                print(f"   O1 on the CSAT day, world {r['world']}: OPEN-TRUSTED {r['open_trusted']:.4f}")
    report["verdict"] = "GREEN" if ok else "RED"
    print(report["verdict"])
    if a.out:
        sys.path.insert(0, REPO)
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=1), a.out)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
