"""R-CL1091-1 gate (F140 / CL-1091, session A12, 2026-12-05): does the focused set's store-write census trigger
select the append census for EVERY file that census walks, and for nothing it does not walk?

Pre-registered in research/R-CL1091-focused-store-census.md section 8 (commit 54138a86), before this gate.

    py -3.14 scripts/mc_r_cl1091_1_census_trigger.py [--out FILE] [--fresh YYYYMMDD]

Worlds: each file `append_census.files` walks, as a planted slip (a bare append writer added to its source).
RED is the pre-build verb (`STORE_CENSUS = {}`), GREEN the build, on the same `focused` call; the twin is the
build on paths the census does not walk. Criteria P1-P5 are the pre-registration's.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["the pre-build verb (STORE_CENSUS = {}): focused for a planted bare append in a census-walked file "
            "selects no test_f200 (P4: at least half of each seed's sample)"],
    "green": ["the build: focused selects test_f200 for every census-walked file and both recorded slips (P2), "
              "and adds it for no path the census does not walk (P3, the twin)"],
    "same_path": "one focused() call per world; the arms differ only by STORE_CENSUS emptied or as built",
    "seeds": {"fixed": [1091, 20261205], "fresh": "the run day as YYYYMMDD"},
    "PREREG": "54138a86", "SAMPLE": 100, "P4_MISS_SHARE": 0.5,
}

F200 = "tests/test_f200_append_census.py"
SLIPS = {
    "867cf91e": ["adaptive_apex/governance/batch_close.py", "scripts/run_health_checker.py",
                 "tests/test_cl946_batched_close.py", "tools/batch_close.py"],
    "245af6d6": ["adaptive_apex/governance/declared_plants.py", "adaptive_apex/governance/gate_report.py",
                 "adaptive_apex/governance/live_stores.py", "adaptive_apex/health/ruled_behaviour.py",
                 "research/R-F256-ruled-behaviour-residue.md", "scripts/run_health_checker.py",
                 "scripts/run_ruled_behaviour.py", "tests/test_f256_ruled_behaviour_rerun.py",
                 "tests/test_forward_feedback.py"],
}
PLANT = '\n\ndef _planted_cl1091(p):\n    with open(p, "a", encoding="utf-8") as fh:\n        fh.write("x\\n")\n'


def _st():
    spec = importlib.util.spec_from_file_location("_st_gate_cl1091", REPO / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(fresh: int) -> dict:
    from adaptive_apex.governance import append_census as ac
    st = _st()
    walked = sorted(ac.files(REPO))
    # P1: the census reads the plant in every walked file
    p1_miss = []
    for f in walked:
        src = (REPO / f).read_text(encoding="utf-8", errors="replace") + PLANT
        try:
            got = ac.sites(src, f)
        except SyntaxError:
            p1_miss.append((f, "syntax"))
            continue
        if not any(s["kind"] == ac.FINDING and s["fn"] == "_planted_cl1091" for s in got):
            p1_miss.append((f, "not a finding"))
    # P2: GREEN over all walked files (the selector's census part), and the recorded slips through focused itself
    hits = st.store_census_hits(walked, REPO)
    p2_walked_miss = sorted(set(walked) - set(hits.get(F200, [])))
    slips = {c: F200 in st.focused(ps, reach=set())["tests"] for c, ps in SLIPS.items()}
    # P3: the twin, paths the census does not walk
    twin = sorted({p.relative_to(REPO).as_posix() for p in (REPO / "tests").glob("*.py")}
                  | {p.relative_to(REPO).as_posix() for p in (REPO / "scripts").glob("mc_*.py")}
                  | {p.relative_to(REPO).as_posix() for p in (REPO / "research").rglob("*") if p.is_file()})
    twin_hits = st.store_census_hits(twin, REPO).get(F200, [])
    # P4 / P5: RED vs GREEN on the same focused call, per seed
    seeds = {}
    built = dict(st.STORE_CENSUS)
    for seed in (*R24["seeds"]["fixed"], fresh):
        sample = random.Random(seed).sample(walked, min(R24["SAMPLE"], len(walked)))
        red_miss = green_miss = 0
        shape_ok = True
        for f in sample:
            st.STORE_CENSUS = {}
            r_red = st.focused([f], reach=set())
            st.STORE_CENSUS = built
            r_green = st.focused([f], reach=set())
            red_miss += F200 not in r_red["tests"]
            green_miss += F200 not in r_green["tests"]
            shape_ok &= (r_green["scanners"] == [] and r_green["loop_census"] == []
                         and set(r_green["tests"]) - set(r_red["tests"]) <= {F200})
        seeds[str(seed)] = {"n": len(sample), "red_miss": red_miss, "green_miss": green_miss,
                            "red_miss_share": red_miss / len(sample), "shape_ok": shape_ok}
    crit = {
        "P1": not p1_miss,
        "P2": not p2_walked_miss and all(slips.values()) and all(v["green_miss"] == 0 for v in seeds.values()),
        "P3": not twin_hits,
        "P4": all(v["red_miss_share"] >= R24["P4_MISS_SHARE"] for v in seeds.values()),
        "P5": all(v["shape_ok"] for v in seeds.values()),
    }
    return {"gate": "mc_r_cl1091_1_census_trigger", "prereg": R24["PREREG"], "walked": len(walked),
            "p1_miss": p1_miss, "p2_walked_miss": p2_walked_miss, "slips": slips, "twin_n": len(twin),
            "twin_hits": twin_hits, "seeds": seeds, "criteria": crit,
            "verdict": "GREEN" if all(crit.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out")
    ap.add_argument("--fresh", type=int, default=int(_dt.date.today().strftime("%Y%m%d")))
    a = ap.parse_args(argv)
    r = run(a.fresh)
    text = json.dumps(r, indent=1)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    return 0 if r["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
